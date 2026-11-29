"""按句合成的超时与降级决策（延迟刀 C3 §2.3）。

纯决策层：没有 asyncio、没有自己的时钟——所有时间点由调用方以 ``now`` 传进来，
所以这套判断在任何测试里都能直接调用，不需要假计时器。

超时切的是**等待**，不是合成总时长：TTS 是流式的，一个 200 字的句子吐块吐 20 秒
是正常的（音频本来就那么长）。要砍的是冷连接那一段——``n=14`` 的
``first_frame_ms`` min 1.2 / max 12.6 差异就是「首块迟迟不来」的签名。所以：

* **首块超时**（``task_timeout_s``）：一次尝试在 ``now + task_timeout_s`` 内必须
  吐出第一个音频块，否则这次尝试作废；
* **块间停滞**（同一个 ``task_timeout_s``）：出过块之后，相邻两块之间也不许停这么久
  ——那是合成中途吊死，不是句子长。

判据三条：

* ``allow_attempt`` —— 还许不许起一次新的合成。回合兜底超时（``turn_timeout_s``）
  只卡「还没开始」的合成，**绝不掐已经在途的那句**：已经吐出去的音频不撤回是
  语音层的硬不变式（见 ``gateway`` 模块开头），掐在途句等于在音频链上打洞。
* ``retry_on_timeout`` —— 超时之后要不要为同一句再起一次。只有超时算数
  （供应商故障走既有的故障切换，不占这里的预算）；重试必须还剩一整段任务窗口，
  否则排上去只会比直接降级更晚出声；**已经开始出音频的尝试不重试**——重来一遍是
  同一段话播两次，比缺音频更难听出来。
* 降级（drop）—— 重试用尽后这一句没有音频，但**流不中止**：后续句照常合成照常播
  （队列 drain）。这正是 §2.3 要的「绝不阻塞后续句」；字幕早在 ``llm_node`` 发过，
  不受影响。音频链上的洞需要端侧按句流标记才能根治（方案 §2.4，要改协议，另刀），
  这里先把「一句吊死拖垮整回合」这条最差的路堵掉。
"""

from __future__ import annotations

from dataclasses import dataclass

from companion.service.voice.port import VoiceError

#: 单句合成的等待上限（方案 §2.3 的 TTS_TASK_TIMEOUT_MS）：兼作首块超时与块间停滞。
#: 热连接首帧下限 1.2–1.5s，留 4s 是给抖动留的余量，不是给慢合成开的绿灯。
DEFAULT_TTS_TASK_TIMEOUT_S = 4.0
#: 整回合兜底（TTS_TURN_TIMEOUT_MS）：只决定「还起不起新的合成」，不管在途句。
DEFAULT_TTS_TURN_TIMEOUT_S = 8.0
#: 超时后的重试次数。一次，与供应商故障切换的「换一家重说」并列而不是叠加。
DEFAULT_TTS_TASK_RETRIES = 1


@dataclass(frozen=True)
class TtsDeliveryLedger:
    """一回合的超时预算账本。每条流新建一个，不跨流复用。

    两个超时都可以关掉（``None``）：关掉的那条线完全放行，行为与加刀之前一致
    ——这就是回退开关，不需要额外的 feature flag。
    """

    task_timeout_s: float | None = DEFAULT_TTS_TASK_TIMEOUT_S
    turn_timeout_s: float | None = DEFAULT_TTS_TURN_TIMEOUT_S
    max_retries: int = DEFAULT_TTS_TASK_RETRIES

    def __post_init__(self) -> None:
        for name in ("task_timeout_s", "turn_timeout_s"):
            value = getattr(self, name)
            if value is not None and value <= 0:
                raise ValueError(f"{name} must be positive or None")
        if self.max_retries < 0:
            raise ValueError("max_retries must not be negative")

    # ---- 时间线 ----

    def attempt_deadline(self, now: float) -> float | None:
        """这次尝试的第一个音频块最迟该在什么时候到；关掉首块超时时给 None。"""
        if self.task_timeout_s is None:
            return None
        return now + self.task_timeout_s

    def turn_deadline(self, now: float) -> float | None:
        """回合兜底的截止点；关掉时给 None。"""
        if self.turn_timeout_s is None:
            return None
        return now + self.turn_timeout_s

    @staticmethod
    def remaining_budget(deadline: float | None, now: float) -> float | None:
        """回合还剩多少秒；没有回合预算时给 None（= 不限量）。"""
        if deadline is None:
            return None
        return deadline - now

    @property
    def stall_s(self) -> float | None:
        """出块之后的块间停滞容忍度。与首块超时同一个数：合成中途吊死和首块不来，
        是同一家供应商的同一个毛病，没必要配两个旋钮。"""
        return self.task_timeout_s

    # ---- 判据 ----

    def allow_attempt(self, *, attempt: int, remaining_budget_s: float | None) -> bool:
        """许不许起一次新的合成。

        只有一条否决：回合预算已经见底（``<= 0``）。首次尝试不受「窗口够不够一整段
        任务超时」的限制——它就用剩余预算当自己的窗口，反正没有更省的起法。
        """
        if remaining_budget_s is None:
            return True
        return remaining_budget_s > 0

    def retry_on_timeout(
        self,
        *,
        attempt: int,
        exc: BaseException | None = None,
        remaining_budget_s: float | None,
        emitted: bool = False,
    ) -> bool:
        """超时后要不要为同一句再起一次。

        ``exc`` 是刚发生的异常：只有超时类才走这条线。非超时（供应商报错）交给
        网关的故障切换——那里已经记数、切备用，在这里再排一次会把同一条错误路径
        走两遍，还会把切换审计打乱。

        ``emitted`` 表示这次尝试**已经开始出音频**：那样就不许重来——重来一遍是
        同一段话播两次，与故障切换里「未吐字节才重试」是同一条不变式，只是扳机
        换成了超时。
        """
        if emitted:
            return False
        if attempt > self.max_retries:
            return False
        if exc is not None and not isinstance(exc, TimeoutError):
            return False
        # 重试要一整段窗口才值得起：只剩 1s 时排一个 4s 的合成，比现在就降级更晚响。
        if self.task_timeout_s is not None and remaining_budget_s is not None:
            if remaining_budget_s < self.task_timeout_s:
                return False
        return True
