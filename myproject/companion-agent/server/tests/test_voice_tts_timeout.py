"""C3 第三刀：按句合成的 per-task 超时 + 降级 + 队列 drain。

方案：Android 仓库 `docs/design/2026-11-28-latency-blade-c3-plan.md` §2.3。
钉住四条纪律：

1. 超时切的是**等待**（首块迟迟不来、出块之后停住），不是合成总时长：流式合成
   本来就要按音频长度吐块，给 200 字的句子设 4s 总闸会误杀正常合成；
2. 单句超时 → 同句重试一次；重试用尽 → **该句没有音频，后续句照常合成照常播**
   （队列 drain，绝不卡在一句上），且不抛错——§2.3 要的是「文本直发 +
   `tts task timeout` 日志」，字幕早在 `speech.seg` 发过。缺口记在
   `sentences_dropped` 里可查；
3. 回合兜底 `turn_timeout_s` 只管「还没开始的合成」：在途句不打断（已吐音频不
   撤回的不变式），预算耗尽后不再起新合成，剩余句 drain 并计入降级；
4. 「已经开始出音频」的尝试永不重试（重来一遍就是重复音频），与供应商故障切换的
   `emitted` 判据同一条线；非超时错误走既有切换/报错路径，不占降级预算。

纯决策层（`TtsDeliveryLedger`）不碰 asyncio、不用假时钟——时间由调用方传 `now`。
"""

import asyncio
from collections import Counter
from collections.abc import Mapping

import pytest

from companion.service.voice.fake import FakeVoiceProvider
from companion.service.voice.gateway import VoiceGateway
from companion.service.voice.port import VoiceProviderError, VoiceRef
from companion.service.voice.tts_timeout import TtsDeliveryLedger


def ref(provider: str = "fake", voice_id: str = "v1") -> VoiceRef:
    return VoiceRef(provider=provider, voice_id=voice_id)


async def aiter_of(*items):
    for item in items:
        yield item


async def collect(agen):
    return [chunk async for chunk in agen]


# ---- 纯决策层：按序交付 + 超时降级的状态机 ----

def test_ledger_timeout_retry_once_then_give_up():
    ledger = TtsDeliveryLedger(task_timeout_s=1.0, max_retries=1)
    assert ledger.retry_on_timeout(attempt=1, exc=TimeoutError(), remaining_budget_s=9.0) is True
    assert ledger.retry_on_timeout(attempt=2, exc=TimeoutError(), remaining_budget_s=9.0) is False


def test_ledger_retry_needs_a_full_task_window():
    """重试要还剩一整段超时窗口才值得起：只剩 3.9s 时再排一个 4s 的等待只会更晚响。
    首次尝试不受此限——它就用剩余预算当自己的窗口。"""
    ledger = TtsDeliveryLedger(task_timeout_s=4.0)
    assert ledger.allow_attempt(attempt=1, remaining_budget_s=3.9) is True
    assert ledger.retry_on_timeout(attempt=1, exc=TimeoutError(), remaining_budget_s=3.9) is False
    assert ledger.retry_on_timeout(attempt=1, exc=TimeoutError(), remaining_budget_s=4.0) is True


def test_ledger_retry_is_only_for_timeouts():
    """供应商故障走既有故障切换，不走超时重试；重试只认超时。"""
    ledger = TtsDeliveryLedger()
    assert ledger.retry_on_timeout(attempt=1, exc=VoiceProviderError("boom"), remaining_budget_s=None) is False
    assert ledger.retry_on_timeout(attempt=1, exc=TimeoutError(), remaining_budget_s=None) is True


def test_ledger_no_retry_once_audio_started():
    """已经吐过音频的尝试不许重来：重复音频比缺音频更难听出来。"""
    ledger = TtsDeliveryLedger()
    assert ledger.retry_on_timeout(attempt=1, exc=TimeoutError(), remaining_budget_s=None,
                                   emitted=True) is False


def test_ledger_turn_budget_only_gates_fresh_attempts():
    """回合预算耗尽后不再起新合成；在途句不会被它掐（已吐音频不撤回）。"""
    ledger = TtsDeliveryLedger(task_timeout_s=4.0)
    assert ledger.allow_attempt(attempt=1, remaining_budget_s=1.0) is True
    assert ledger.allow_attempt(attempt=1, remaining_budget_s=0.0) is False
    assert ledger.allow_attempt(attempt=2, remaining_budget_s=-0.5) is False


def test_ledger_without_timeouts_never_blocks():
    """两个超时都关掉时（None）决策层完全放行，行为回退到加刀之前。"""
    ledger = TtsDeliveryLedger(task_timeout_s=None, turn_timeout_s=None)
    assert ledger.allow_attempt(attempt=1, remaining_budget_s=None) is True
    assert ledger.retry_on_timeout(attempt=1, exc=TimeoutError(), remaining_budget_s=None) is True
    assert ledger.retry_on_timeout(attempt=2, exc=TimeoutError(), remaining_budget_s=None) is False


def test_ledger_deadlines_none_when_disabled():
    ledger = TtsDeliveryLedger(task_timeout_s=None, turn_timeout_s=None)
    assert ledger.attempt_deadline(now=100.0) is None
    assert ledger.turn_deadline(now=100.0) is None
    assert ledger.stall_s is None
    on = TtsDeliveryLedger(task_timeout_s=4.0, turn_timeout_s=8.0)
    assert on.attempt_deadline(now=100.0) == 104.0
    assert on.turn_deadline(now=100.0) == 108.0
    assert on.stall_s == 4.0


def test_ledger_rejects_non_positive_timeouts():
    with pytest.raises(ValueError):
        TtsDeliveryLedger(task_timeout_s=0)
    with pytest.raises(ValueError):
        TtsDeliveryLedger(turn_timeout_s=-1)


def test_gateway_rejects_non_positive_timeouts():
    """配错要在这里炸，不要到第一次合成才炸。"""
    with pytest.raises(ValueError):
        VoiceGateway({"fake": FakeVoiceProvider()}, task_timeout_s=0)
    with pytest.raises(ValueError):
        VoiceGateway({"fake": FakeVoiceProvider()}, turn_timeout_s=-1)


# ---- 网关接线：超时、重试、降级、drain ----

class _HangingProvider(FakeVoiceProvider):
    """按**文本**配门：``hang={"某句。": 2}`` 让这句话的前 2 次调用吊死在门上。

    不按调用次序配门——预取路径下句与句、句与重试会交错，按次序配门测的是调度
    细节而不是降级语义。``hang_all=True`` 是所有调用都吊死（测回合兜底）。
    """

    def __init__(self, name: str = "fake", *, hang: Mapping[str, int] | None = None,
                 hang_all: bool = False) -> None:
        super().__init__(name=name, chunk_bytes=8)
        self._hang = dict(hang or {})
        self._hang_all = hang_all
        self._seen: Counter[str] = Counter()

    async def tts(self, text_stream, voice_ref):
        text = "".join([t async for t in text_stream])
        self.tts_calls.append((voice_ref.voice_id, text))
        self._seen[text] += 1
        budget = 10_000 if self._hang_all else self._hang.get(text, 0)
        if self._seen[text] <= budget:
            await asyncio.Event().wait()  # 永不打开：这一句的合成吊死
        for chunk in self._chunks(text, voice_ref):
            yield chunk


async def test_task_timeout_retries_once_then_skips_without_blocking_queue():
    """一句吊死：超时 → 重试一次 → 仍超时 → 丢这一句，后面的句照常出声。

    这就是本刀的核心：串行合成时这一句能把整回合拖到供应商自己的超时（实测
    first_frame_ms 最大 12.6s），现在它只牺牲自己。
    """
    gate = _HangingProvider(hang={"卡住的句子。": 2})  # 两次尝试都吊死；其余句正常
    gw = VoiceGateway({"fake": gate}, task_timeout_s=0.05)

    chunks = await collect(gw.tts(aiter_of("卡住的句子。后面的句。再后的句。"), ref()))

    texts = [t for _, t in gate.tts_calls]
    # 不断言调用次序：预取下句 2 的合成与句 1 的重试本来就交错（那正是要的效果）。
    assert texts.count("卡住的句子。") == 2, "超时要重试一次（同一句），且只许一次"
    assert "后面的句。" in texts and "再后的句。" in texts, "后续句必须照常合成——队列不能被一句卡死"
    assert gw.sentences_dropped == 1
    assert chunks, "后面的句的音频要能到达调用方"


async def test_timeout_retry_success_delivers_normally():
    gate = _HangingProvider(hang={"会重好的句。": 1})  # 只有第一次尝试吊死
    gw = VoiceGateway({"fake": gate}, task_timeout_s=0.05)

    chunks = await collect(gw.tts(aiter_of("会重好的句。"), ref()))
    assert chunks, "重试成功就该正常交付"
    assert [t for _, t in gate.tts_calls] == ["会重好的句。", "会重好的句。"]
    assert gw.sentences_dropped == 0


async def test_timeout_after_first_chunk_does_not_retry():
    """已经吐过音频的尝试不许重来——与故障切换的「未吐字节才重试」同一条不变式，
    只是扳机换成超时。已吐的块照常到达调用方。"""

    class _HalfThenHangs(FakeVoiceProvider):
        def __init__(self, name: str = "fake") -> None:
            super().__init__(name=name)
            self.calls = 0

        async def tts(self, text_stream, voice_ref):
            text = "".join([t async for t in text_stream])
            self.calls += 1
            yield self._chunks(text, voice_ref)[0]  # 先出一块
            await asyncio.Event().wait()  # 然后永远吊着 → 块间停滞超时

    provider = _HalfThenHangs()
    gw = VoiceGateway({"fake": provider}, task_timeout_s=0.05)

    received = await collect(gw.tts(aiter_of("出半句就吊住。"), ref()))
    assert provider.calls == 1, "已出声后超时只降级，不重试"
    assert gw.sentences_dropped == 1
    assert received, "已经吐出的音频不撤回"


async def test_slow_but_steady_synthesis_is_not_dropped():
    """超时切的是等待，不是合成时长：稳步吐块的慢合成必须完整交付。

    没有这条断言，「4s 超时」会被实现成一个总闸，把 200 字的正常长句全部误杀。
    """

    class _Drip(FakeVoiceProvider):
        async def tts(self, text_stream, voice_ref):
            text = "".join([t async for t in text_stream])
            self.tts_calls.append((voice_ref.voice_id, text))
            for chunk in self._chunks(text, voice_ref):
                await asyncio.sleep(0.02)  # 每块间隔远小于超时，总时长远大于超时
                yield chunk

    provider = _Drip(chunk_bytes=2)  # 种子字节多 → 块多 → 总时长拉长
    gw = VoiceGateway({"fake": provider}, task_timeout_s=0.05)

    chunks = await collect(gw.tts(aiter_of("这是一句会慢慢吐完的长句子。"), ref()))
    assert len(chunks) > 2, "长句应当被拆成多块、完整交付"
    assert gw.sentences_dropped == 0


async def test_turn_budget_stops_fresh_synthesis_and_drains():
    """所有调用都吊死：窗口内先起两句（正在播 1 + 预取 1），它们按自己的超时降级；
    回合预算耗尽后句 3、4 不再起合成——回合的等待被 turn_timeout 钉住，
    不随句数线性增长。"""
    gate = _HangingProvider(hang_all=True)
    gw = VoiceGateway({"fake": gate}, prefetch_sentences=1, task_timeout_s=0.4, turn_timeout_s=0.12)

    chunks = await collect(gw.tts(aiter_of("第一句。第二句。第三句。第四句。"), ref()))

    assert chunks == [], "所有句都吊死，没有音频可交付"
    texts = [t for _, t in gate.tts_calls]
    assert texts == ["第一句。", "第二句。"], (
        "回合预算内先起的两句（在途，不掐）各一次；预算耗尽后第三、四句不再惊动供应商，也不重试"
    )
    assert gw.sentences_dropped == 4, "四句都降级（在途两句超时，后两句回合预算耗尽）"


async def test_serial_path_also_drains_after_a_hanging_sentence():
    """`prefetch_sentences=0` 的回退路径同样受超时保护：降级纪律不能只在预取路径生效。"""
    gate = _HangingProvider(hang={"吊住的句。": 2})
    gw = VoiceGateway({"fake": gate}, prefetch_sentences=0, task_timeout_s=0.05)

    chunks = await collect(gw.tts(aiter_of("吊住的句。后面的句。"), ref()))
    assert chunks, "串行路径也要在降级后继续交付后续句"
    assert gw.sentences_dropped == 1
    assert "后面的句。" in [t for _, t in gate.tts_calls]


async def test_timeout_logs_task_and_drop_lines(caplog):
    gate = _HangingProvider(hang={"卡住的句子。": 2})
    gw = VoiceGateway({"fake": gate}, task_timeout_s=0.05)
    with caplog.at_level("WARNING", logger="companion.voice"):
        await collect(gw.tts(aiter_of("卡住的句子。后面的句。"), ref()))
    messages = [record.getMessage() for record in caplog.records]
    assert any("tts task timeout" in m for m in messages), "方案 §2.3 要求的日志行"
    assert any("tts sentence dropped" in m for m in messages)


async def test_timeouts_disabled_restore_old_behaviour():
    """回退开关：两个超时都关掉时，吊住的一句仍按旧语义卡住交付，不被降级放行。"""
    gate = _HangingProvider(hang_all=True)
    gw = VoiceGateway({"fake": gate}, task_timeout_s=None, turn_timeout_s=None)

    agen = gw.tts(aiter_of("吊住的第一句。"), ref())
    # wait_for 到点会取消这次取块（等于调用方撤手），生成器的关闭路径照常跑。
    with pytest.raises(TimeoutError):
        await asyncio.wait_for(agen.__anext__(), 0.1)

    assert [t for _, t in gate.tts_calls] == ["吊住的第一句。"]
    assert gw.sentences_dropped == 0, "关掉超时后不降级：句 1 仍占着交付顺序"


# ---- 既有语义不回退 ----

async def test_fallback_switch_unaffected_by_timeout():
    """超时降级与供应商故障切换互不干扰：非超时错误仍走既有「换一家重说」。"""
    primary = FakeVoiceProvider(name="primary", fail_times=1)
    backup = FakeVoiceProvider(name="backup")
    gw = VoiceGateway({"primary": primary, "backup": backup}, secondary="backup",
                      failure_threshold=2, task_timeout_s=1.0)
    chunks = await collect(gw.tts(aiter_of("在的。"), ref(provider="primary")))
    assert chunks
    assert gw.sentences_dropped == 0
    assert len(gw.switches) == 0  # 阈值未到，只是这一句换人重说


async def test_mid_failure_error_shape_unchanged():
    """非超时的中途失败仍是 VoiceProviderError（不是降级），已吐块不撤回。"""

    class Halfway(FakeVoiceProvider):
        async def tts(self, text_stream, voice_ref):
            text = "".join([t async for t in text_stream])
            self.tts_calls.append((voice_ref.voice_id, text))
            yield self._chunks(text, voice_ref)[0]
            raise VoiceProviderError("boom mid-stream", provider=self.name, direction="tts")

    gw = VoiceGateway({"fake": Halfway(name="fake")}, task_timeout_s=1.0)
    received = []
    with pytest.raises(VoiceProviderError):
        async for chunk in gw.tts(aiter_of("半句话。"), ref()):
            received.append(chunk)
    assert received, "已经吐出的音频不撤回"
    assert gw.sentences_dropped == 0, "供应商故障不算超时降级，别污染这个计数"


async def test_dropped_sentence_does_not_break_order_of_the_rest():
    """降级不改变其余句子的相对顺序：句 1 丢，句 2 → 句 3 仍按序。"""
    gate = _HangingProvider(hang={"丢掉的句。": 2})
    gw = VoiceGateway({"fake": gate}, task_timeout_s=0.05)
    chunks = await collect(gw.tts(aiter_of("丢掉的句。第二句。第三句。"), ref()))
    payload = b"".join(c.data for c in chunks)
    assert payload.index("v1|第二句".encode()) < payload.index("v1|第三句".encode()), \
        "按序交付：第二句在第三句之前"
    assert gw.sentences_dropped == 1
