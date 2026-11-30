"""回合控制面（D §6.2）。所有跨进程的协调都经过这里。

键：
- sess:{sid}:turn   hash：turn_id、phase、restarts、steer_used
- sess:{sid}:lock   string：持有者 "{process}:{turn_id}"，SET NX PX，每 10 秒续租
- turn:{tid}:ctl    stream：merge / steer / cancel 控制消息（回合所在进程读取）
- turn:{tid}:text   string：已产出正文，APPEND
- sess:{sid}:events stream：对外事件（SSE 的数据源）

判定与投递在同一个 Lua 脚本里原子完成（D §6.2）：读 phase，决定处置，写控制流。
这样不会出现「判定时还是 pre_output，投递时已经开始吐字」的竞态。

注意：Lua 脚本内动态拼接键名（turn:{tid}:ctl）只在单节点 Redis 上安全；
多节点/集群部署前需要改为同一哈希槽（{sid} 标签）。这是已知约束，写进 T13。
"""

from __future__ import annotations

import json
import logging
from collections.abc import Sequence
from typing import Any

from companion.service.chat.heard import SOURCE_EST, HeardRecord
from companion.service.turn.queue import DEFAULT_STEER_ENABLED, Disposition, TurnPhase

logger = logging.getLogger(__name__)

# 共用的 Redis：所有键带 ca: 前缀，与 job-come 的 jc:… 区分（不清库、不占用别的 db）。
KEY_PREFIX = "ca:"
LOCK_TTL_MS = 30_000
EVENTS_MAXLEN = 5_000

_SUBMIT_LUA = """
local turn, lock = KEYS[1], KEYS[2]
local mid, steerable, text = ARGV[1], ARGV[2], ARGV[5]
local steer_budget, max_restarts = tonumber(ARGV[3]), tonumber(ARGV[4])
local steer_default = ARGV[6]
if redis.call('EXISTS', lock) == 0 then
  return {'started', ''}
end
local phase = redis.call('HGET', turn, 'phase') or 'none'
local tid = redis.call('HGET', turn, 'turn_id') or ''
local restarts = tonumber(redis.call('HGET', turn, 'restarts') or '0')
local used = tonumber(redis.call('HGET', turn, 'steer_used') or '0')
local ctl = 'ca:turn:' .. tid .. ':ctl'
if phase == 'pre_output' and restarts < max_restarts then
  redis.call('HINCRBY', turn, 'restarts', 1)
  redis.call('XADD', ctl, '*', 'kind', 'merge', 'message_id', mid, 'text', text)
  return {'merged', tid}
end
if phase == 'output' and steer_default == '1' and steerable == '1' and used < steer_budget then
  redis.call('HINCRBY', turn, 'steer_used', 1)
  redis.call('XADD', ctl, '*', 'kind', 'steer', 'message_id', mid, 'text', text)
  return {'steered', tid}
end
return {'queued', tid}
"""

# 阶段只能前进：none -> pre_output -> output|tool；output -> tool。绝不回退（否则会允许已产出内容后的合并）。
_PHASE_LUA = """
local turn, new = KEYS[1], ARGV[1]
local rank = {none=0, pre_output=1, output=2, tool=3}
local cur = redis.call('HGET', turn, 'phase') or 'none'
if rank[new] > rank[cur] then
  redis.call('HSET', turn, 'phase', new)
  return 1
end
return 0
"""

_RELEASE_LUA = """
if redis.call('GET', KEYS[1]) == ARGV[1] then
  return redis.call('DEL', KEYS[1])
end
return 0
"""

_RENEW_LUA = """
if redis.call('GET', KEYS[1]) == ARGV[1] then
  return redis.call('PEXPIRE', KEYS[1], ARGV[2])
end
return 0
"""

# 只删属于指定 turn 的回合状态（判定与删除必须原子，否则清掉的是刚接手的那个回合）。
_CLEAR_IF_LUA = """
if redis.call('HGET', KEYS[1], 'turn_id') == ARGV[1] then
  return redis.call('DEL', KEYS[1])
end
return 0
"""


def turn_key(sid: int) -> str:
    return f"{KEY_PREFIX}sess:{sid}:turn"


def lock_key(sid: int) -> str:
    return f"{KEY_PREFIX}sess:{sid}:lock"


def fence_key(sid: int) -> str:
    return f"{KEY_PREFIX}sess:{sid}:fence"


def ctl_key(tid: str) -> str:
    return f"{KEY_PREFIX}turn:{tid}:ctl"


def text_key(tid: str) -> str:
    return f"{KEY_PREFIX}turn:{tid}:text"


def prefix_key(tid: str) -> str:
    """打断时「已说话前缀」的字符数（契约 v2 §2.2）。房间 worker 写、TurnRunner 收尾读。"""
    return f"{KEY_PREFIX}turn:{tid}:prefix"


def events_key(sid: int) -> str:
    return f"{KEY_PREFIX}sess:{sid}:events"


class RedisTurnControl:
    def __init__(self, redis: Any) -> None:
        self._r = redis
        self._submit = redis.register_script(_SUBMIT_LUA)
        self._phase = redis.register_script(_PHASE_LUA)
        self._release = redis.register_script(_RELEASE_LUA)
        self._renew = redis.register_script(_RENEW_LUA)
        self._clear_if = redis.register_script(_CLEAR_IF_LUA)

    # ---- 判定（submit 用）----

    async def decide(self, *, session_id: int, message_id: str, text: str, steerable: bool,
                     steer_budget: int, max_restarts: int) -> tuple[Disposition, str]:
        status, tid = await self._submit(
            keys=[turn_key(session_id), lock_key(session_id)],
            args=[message_id, "1" if steerable else "0", steer_budget, max_restarts, text,
                  "1" if DEFAULT_STEER_ENABLED else "0"],
        )
        status = status.decode() if isinstance(status, bytes) else status
        tid = tid.decode() if isinstance(tid, bytes) else tid
        return Disposition(status), tid

    # ---- 锁（每 10 秒续租，D §6.2）----

    async def acquire_lock(self, *, session_id: int, owner: str) -> bool:
        return bool(await self._r.set(lock_key(session_id), owner, nx=True, px=LOCK_TTL_MS))

    async def renew_lock(self, *, session_id: int, owner: str) -> bool:
        return bool(await self._renew(keys=[lock_key(session_id)], args=[owner, LOCK_TTL_MS]))

    async def release_lock(self, *, session_id: int, owner: str) -> None:
        await self._release(keys=[lock_key(session_id)], args=[owner])

    async def next_fence(self, *, session_id: int) -> int:
        """单调递增的围栏号。拿到锁之后取一次，随回合传递；写回复时按它做条件写。"""
        return int(await self._r.incr(fence_key(session_id)))

    # ---- 回合状态 ----

    async def init_turn(self, *, session_id: int, turn_id: str, message_ids: list[int] | None = None) -> None:
        await self._r.hset(turn_key(session_id), mapping={
            "turn_id": turn_id, "phase": TurnPhase.PRE_OUTPUT.value,
            "restarts": 0, "steer_used": 0,
            "message_ids": ",".join(str(i) for i in (message_ids or [])),
        })

    async def advance_phase(self, *, session_id: int, phase: TurnPhase) -> bool:
        return bool(await self._phase(keys=[turn_key(session_id)], args=[phase.value]))

    async def set_phase(self, *, session_id: int, phase: TurnPhase) -> None:
        """只允许回合进程自己撤销（首 token 前的合并被发现后，阶段要退回 pre_output）。"""
        await self._r.hset(turn_key(session_id), "phase", phase.value)

    async def clear_turn(self, *, session_id: int) -> None:
        await self._r.delete(turn_key(session_id))

    async def finish_turn(self, *, session_id: int, owner: str, turn_id: str, event: str,
                          data: dict[str, Any]) -> None:
        """回合收尾：发布最后一个事件、删回合状态、释放锁，**一次往返**。

        这三件事原本是三次串行 Redis 往返（各 180 ms 量级）。顺序是硬约束：
        1. 事件要先发出去——客户端靠它知道回合结束；
        2. 回合状态必须在放锁之前删——否则锁一放开，下一个回合就可能已经写好了
           turn hash，而那之后才执行的 DEL 会把新回合的状态删掉；
        3. 最后才释放锁。
        pipeline 按注册顺序执行，三条命令之间没有其它连接能插进来，所以顺序不变；
        而释放锁的判定仍在 Lua 里做（只删属于自己的那把），不会误删别人的锁。

        **``await`` 不能省。** ``AsyncScript.__call__`` 是 ``async def``；不 await 时它
        只造出一个协程对象，pipeline 里一条命令都没排上，锁也从来没被释放过——
        线上日志里那句 ``coroutine 'AsyncScript.__call__' was never awaited`` 就是这个。
        await 它并不会立即执行：传 ``client=pipe`` 时它把 ``EVALSHA`` 排进 pipeline
        并登记到 ``pipe.scripts``，真正的执行仍然只在下面这一次 ``execute()``。
        """
        pipe = self._r.pipeline(transaction=False)
        pipe.xadd(events_key(session_id),
                  {"event": event, "data": json.dumps(data, ensure_ascii=False)},
                  maxlen=EVENTS_MAXLEN, approximate=True)
        pipe.expire(events_key(session_id), 30 * 60)
        pipe.delete(turn_key(session_id))
        await self._release(client=pipe, keys=[lock_key(session_id)], args=[owner])
        await pipe.execute()

    # ---- 控制流（回合所在进程读取）----

    async def read_ctl(self, *, turn_id: str, last_id: str, block_ms: int = 1000) -> list[tuple[str, dict[str, str]]]:
        res = await self._r.xread({ctl_key(turn_id): last_id}, count=50, block=block_ms)
        out: list[tuple[str, dict[str, str]]] = []
        for _stream, entries in res or []:
            for entry_id, fields in entries:
                out.append((_s(entry_id), {_s(k): _s(v) for k, v in fields.items()}))
        return out

    async def read_ctl_after(self, *, turn_id: str, last_id: str) -> list[tuple[str, dict[str, str]]]:
        """非阻塞读取 last_id 之后的控制消息（首 token 前的同步检查用）。"""
        start = "-" if last_id in ("0", "0-0") else f"({last_id}"
        res = await self._r.xrange(ctl_key(turn_id), min=start, count=100)
        return [(_s(entry_id), {_s(k): _s(v) for k, v in fields.items()}) for entry_id, fields in res]

    async def send_cancel(self, *, turn_id: str) -> None:
        await self._r.xadd(ctl_key(turn_id), {"kind": "cancel"}, maxlen=100, approximate=True)

    async def note_spoken_prefix(self, *, turn_id: str, chars: int, text: str | None = None,
                                 source: str = SOURCE_EST, truncated: bool = False) -> None:
        """barge 时房间 worker 写入的已播前缀（heard 契约 §2 规则 3：**首次胜出**）。

        ``SET NX``：同一 speech 的重复回传（网络重发、VAD 连发漏进冷却外）带更晚的
        快照也不覆盖第一次入库的——幂等由 Redis 兜住跨进程那一层，进程内的裁决在
        :func:`companion.service.chat.heard.decide_heard`。回合结束后过期即可。
        """
        payload = json.dumps({"chars": max(0, int(chars)), "text": text, "source": source,
                              "truncated": bool(truncated)}, ensure_ascii=False)
        await self._r.set(prefix_key(turn_id), payload, nx=True, ex=3600)

    async def read_spoken_prefix(self, *, turn_id: str) -> HeardRecord | None:
        """回合收尾读一次前缀记录。读不到 / 读不懂返回 ``None``——上层退回全量。

        读不懂（旧格式残留、半写坏值）也要能分得开：那是**降级**，记日志。
        est 记录只有 chars（文本由收尾在全量正文上截），client 记录带端侧原文。
        """
        raw = await self._r.get(prefix_key(turn_id))
        if not raw:
            return None
        text_s = _s(raw)
        try:
            data = json.loads(text_s)
        except ValueError:
            data = None
        if isinstance(data, dict):
            chars = max(0, int(data.get("chars", 0)))
            text = data.get("text")
            if text is not None and not isinstance(text, str):
                text = None
            source = data.get("source") or SOURCE_EST
            truncated = bool(data.get("truncated", False))
        else:
            # 旧格式（本刀之前写的裸字符数）：升级窗口里在途回合的键 TTL 还有 1 小时，
            # 读不懂会白白退化成「退回全量」。按 est_ms 口径收下，不记降级。
            try:
                chars, text, source, truncated = max(0, int(text_s)), None, SOURCE_EST, False
            except (TypeError, ValueError) as exc:
                logger.warning("spoken prefix unreadable turn=%s: %s", turn_id, exc)
                return None
        return HeardRecord(text=text, chars=chars, source=source, truncated=truncated,
                           speech_id="", played_ms=None, problems=())

    # ---- 正文缓冲（首连快照与崩溃回收用）----

    async def append_text(self, *, turn_id: str, delta: str) -> None:
        # pipeline 而不是两条独立命令：托管 Redis 的单命令往返实测 193 ms
        # （应用机与库不在同一机房），两条串行就是 386 ms，而每一次 flush 都要走这里。
        # APPEND + EXPIRE 合并成一次往返，语义完全一样。
        pipe = self._r.pipeline(transaction=False)
        pipe.append(text_key(turn_id), delta)
        pipe.expire(text_key(turn_id), 3600)
        await pipe.execute()

    async def read_text(self, *, turn_id: str) -> str:
        raw = await self._r.get(text_key(turn_id))
        return _s(raw) if raw else ""

    # ---- 对外事件流（SSE 数据源）----

    async def publish(self, *, session_id: int, event: str, data: dict[str, Any]) -> str:
        # XADD + EXPIRE 合并为一次往返（理由同 append_text）。
        pipe = self._r.pipeline(transaction=False)
        pipe.xadd(events_key(session_id),
                  {"event": event, "data": json.dumps(data, ensure_ascii=False)},
                  maxlen=EVENTS_MAXLEN, approximate=True)
        pipe.expire(events_key(session_id), 30 * 60)
        entry_id, _ = await pipe.execute()
        return _s(entry_id)

    async def publish_many(self, *, session_id: int, events: Sequence[tuple[str, dict[str, Any]]]) -> list[str]:
        """一次往返发多条事件。

        每条仍是**独立的 stream entry、各自递增的 id**——不能折成一条：客户端的去重用
        ``<=`` 丢弃（`AgentChatState.kt` 的 ``isDuplicate``），合并成一条之后第二条会被
        永久吞掉，断线续传也找不回来（续传从 ``Last-Event-ID`` 严格之后开始）。

        pipeline 里按顺序 XADD，所以顺序与逐条调用等价；只把往返次数从 N 降到 1。
        """
        if not events:
            return []
        pipe = self._r.pipeline(transaction=False)
        for event, data in events:
            pipe.xadd(events_key(session_id),
                      {"event": event, "data": json.dumps(data, ensure_ascii=False)},
                      maxlen=EVENTS_MAXLEN, approximate=True)
        pipe.expire(events_key(session_id), 30 * 60)
        results = await pipe.execute()
        # 最后一条结果是 expire() 的，前面都是各 XADD 的 id。
        return [_s(entry_id) for entry_id in results[:-1]]

    async def publish_and_append(self, *, session_id: int, turn_id: str, event: str,
                                 data: dict[str, Any], delta: str) -> str:
        """``message.delta`` 的专用路径：正文追加与事件发布合并成**一次**往返。

        流式输出时每帧都要做这两件事。以前是 4 条串行命令（APPEND、EXPIRE、XADD、EXPIRE），
        在这台托管 Redis 上实测一次 flush 1385 ms；合并后 168 ms。
        一回合 27 帧的话，差别是 37 秒和 4.5 秒——用户等的是前者。
        """
        pipe = self._r.pipeline(transaction=False)
        pipe.append(text_key(turn_id), delta)
        pipe.expire(text_key(turn_id), 3600)
        pipe.xadd(events_key(session_id),
                  {"event": event, "data": json.dumps(data, ensure_ascii=False)},
                  maxlen=EVENTS_MAXLEN, approximate=True)
        pipe.expire(events_key(session_id), 30 * 60)
        _, _, entry_id, _ = await pipe.execute()
        return _s(entry_id)

    async def read_events_after(self, *, session_id: int, after_id: str, count: int = 100) -> list[tuple[str, str, dict]]:
        start = "-" if after_id in ("0", "0-0") else f"({after_id}"
        res = await self._r.xrange(events_key(session_id), min=start, count=count)
        return _parse_events(res)

    async def wait_events(self, *, session_id: int, after_id: str, block_ms: int) -> list[tuple[str, str, dict]]:
        res = await self._r.xread({events_key(session_id): after_id}, count=100, block=block_ms)
        out: list[tuple[str, str, dict]] = []
        for _stream, entries in res or []:
            out.extend(_parse_events(entries))
        return out

    async def lock_held(self, *, session_id: int) -> bool:
        """会话锁此刻是否存在——**任何人**（回合进程、history:、summary:）都算。

        排空的兜底（recovery 的搁浅队列清扫）要区分「有人占场、他收尾/放锁后会排空」
        和「谁都不欠这条队列一个回合」。只看 `active_turn` 不够：非回合持锁者没有
        回合状态哈希，`active_turn` 返回 None，但此刻抢排空只会撞锁、白烧一次
        drain_attempts。
        """
        return bool(await self._r.exists(lock_key(session_id)))

    async def active_turn(self, *, session_id: int) -> dict[str, str] | None:
        if not await self._r.exists(lock_key(session_id)):
            return None
        raw = await self._r.hgetall(turn_key(session_id))
        parsed = {_s(k): _s(v) for k, v in raw.items()} if raw else {}
        return parsed if parsed.get("turn_id") else None

    async def orphan_turns(self, *, limit: int = 50) -> list[dict[str, Any]]:
        """崩溃/重启留下的回合：状态哈希还在，但锁已经没了。

        为什么这个判据是确定的而不是超时猜测：
        - 正常收尾走 ``finish_turn``，DEL 哈希在释放锁之前、同一个 pipeline 里，
          所以收尾后不可能出现「哈希在、锁没了」；
        - 新回合接手必先 ``acquire_lock``（然后才 ``init_turn``），锁就在；
        - 只有进程死掉、锁自己过期（``LOCK_TTL_MS``）才会留下这个组合——而状态哈希
          **没有 TTL**，除了 ``finish_turn`` 没人删它，所以这个残留是永久的。

        候选来自这里而不是 ``ca_chat_turn``：那张表要等第一次 LLM 调用之后才建行
        （``note_turn_models``），而被打断的回合往往一次调用都没跑完
        （线上 session 39：起步 6 秒后被重启打断）。

        ``scan_iter`` 用 SCAN 不用 KEYS：这是每两分钟跑一轮的常驻任务，KEYS 会阻塞 Redis。
        回合数与在线会话数同量级，所以扫描成本可控；``limit`` 只是单轮上限，
        没处理完的下一轮继续（判据不变，不会漏）。
        """
        out: list[dict[str, Any]] = []
        async for key in self._r.scan_iter(match=f"{KEY_PREFIX}sess:*:turn", count=200):
            # 键形如 ca:sess:39:turn。去掉前缀再取，别按整键的下标数——
            # 前缀本身含冒号，数错一位就永远匹配不上数字（写的时候犯过一次）。
            sid = _s(key)[len(KEY_PREFIX):].split(":")[1]
            if not sid.isdigit():
                continue
            raw = await self._r.hgetall(key)
            parsed = {_s(k): _s(v) for k, v in raw.items()} if raw else {}
            turn_id = parsed.get("turn_id")
            if not turn_id:
                continue
            if await self._r.exists(lock_key(int(sid))):
                continue      # 有活锁：这个回合正有人在跑
            out.append({"session_id": int(sid), "turn_id": turn_id,
                        "message_ids": [i for i in parsed.get("message_ids", "").split(",") if i],
                        "phase": parsed.get("phase", "")})
            if len(out) >= limit:
                break
        return out

    async def clear_turn_if(self, *, session_id: int, turn_id: str) -> bool:
        """只删属于 ``turn_id`` 的回合状态。

        无条件 ``clear_turn`` 在这里是错的：扫到孤儿与真正动手之间，会话可能已经起了新回合，
        那时哈希里是**新**回合的 turn_id，删掉它就会让一个健康回合的控制状态消失（merge/steer
        全断）。和 ``release_lock`` 同一个道理——只清属于自己的那一份。
        """
        return bool(await self._clear_if(keys=[turn_key(session_id)], args=[turn_id]))

    async def purge_session(self, *, session_id: int) -> None:
        """注销用：取消进行中的回合，删掉会话的锁、回合状态、围栏与事件流。

        锁被删后，进行中的回合下一次续租失败就会停止；它的回复写入也会因为会话围栏已推进而被拒。
        """
        raw = await self._r.hgetall(turn_key(session_id))
        tid = _s(raw.get(b"turn_id") or raw.get("turn_id") or "") if raw else ""
        if tid:
            await self.send_cancel(turn_id=tid)
        keys = [turn_key(session_id), lock_key(session_id), fence_key(session_id), events_key(session_id)]
        if tid:
            keys += [ctl_key(tid), text_key(tid), prefix_key(tid)]
        await self._r.delete(*keys)

    async def tail_event_id(self, *, session_id: int) -> str:
        res = await self._r.xrevrange(events_key(session_id), count=1)
        return _s(res[0][0]) if res else "0-0"

    async def oldest_event_id(self, *, session_id: int) -> str:
        res = await self._r.xrange(events_key(session_id), count=1)
        return _s(res[0][0]) if res else "0-0"


def _parse_events(entries: list) -> list[tuple[str, str, dict]]:
    out = []
    for entry_id, fields in entries:
        f = {_s(k): _s(v) for k, v in fields.items()}
        out.append((_s(entry_id), f["event"], json.loads(f["data"])))
    return out


def _s(v: Any) -> str:
    return v.decode() if isinstance(v, bytes) else str(v)
