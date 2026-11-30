"""排队条目「没有主人」时必须有人来排空（D §6.4/§6.5）。

线上 ooOB（interruption-forensics-20261130 §7.6 item 3）：msg 2241 判定成
`Disposition.QUEUED` 且 **turn_id 为空** —— `ca:sess:{sid}:lock` 还在、
`ca:sess:{sid}:turn` 已被上一回合的 `finish_turn` 删掉（pipeline `transaction=False`，
本次判定恰好插在「DEL 回合状态」与「释放锁」之间；非回合持锁者 history:/summary: 同理）。
这条消息排队 123 秒、0 个 delta，最后被语音侧 120 秒超时掐掉。

根因不是判定错了，而是**排空只有一个触发点**：回合收尾（`turn_runner._finish_body`）。
上一回合收尾时已经排过队（那次它列表为空），本条是在那之后才提交的 —— 它从入队那一刻起
就没有任何会来排空它的主人。这些用例钉的是：这种条目必须被兜底捞起来。
"""

import os
import random
from dataclasses import dataclass, field
from typing import Any

import pytest
from sqlalchemy import insert

from companion.db.schema import chat_session
from companion.service.turn.queue import Disposition, TurnPhase

REDIS_URL = os.environ.get("COMPANION_TEST_REDIS_URL", "")

redis_gated = pytest.mark.skipif(not REDIS_URL, reason="COMPANION_TEST_REDIS_URL not set")


def _session_id() -> int:
    return random.randint(10**9, 10**10)


@pytest.fixture
async def redis_client():
    if not REDIS_URL:
        pytest.skip("COMPANION_TEST_REDIS_URL not set")
    import redis.asyncio as redis

    client = redis.from_url(REDIS_URL, decode_responses=False)
    yield client
    await client.aclose()


@pytest.fixture
async def control(redis_client):
    from companion.service.turn.redis_control import RedisTurnControl

    return RedisTurnControl(redis_client)


class Messages:
    """够 SubmitService 用的最小消息存储（队列用真的 SqlQueueStore）。"""

    def __init__(self) -> None:
        self.rows: dict[int, Any] = {}
        self.next_id = 2000

    async def append(self, *, owner_id, session_id, role, content, kind, client_message_id, turn_id, meta,
                     fence=None, alt_of=None):
        from datetime import UTC, datetime

        m = type("M", (), {"id": self.next_id, "owner_id": owner_id, "session_id": session_id, "role": role,
                           "content": content, "kind": kind, "client_message_id": client_message_id,
                           "turn_id": turn_id, "created_at": datetime.now(UTC),
                           "interrupted": False, "meta": dict(meta or {})})()
        self.rows[m.id] = m
        self.next_id += 1
        return m

    async def find_by_client_id(self, **kw):
        return None


# ------------------------------------------------ 真 Redis + 真队列：复现 ooOB 的形态

@redis_gated
async def test_queued_without_an_owner_is_drained_by_the_sweep(control, redis_client, sqlite_engine, caplog):
    """复现 + 兜底：非回合持锁者让判定回 QUEUED/空 turn_id，它放锁时不排空。

    线上从这里开始就再没有任何一行日志、也没有回合 —— 现在清扫必须把它捞起来。
    """
    import logging

    from companion.db.sql import SqlQueueStore, SqlSessionStore
    from companion.service.chat.recovery import SqlTurnRecoveryStore, TurnRecovery
    from companion.service.chat.submit import SubmitService

    sid, owner = _session_id(), 7
    started: list[dict[str, Any]] = []

    async def start_turn(**kw):
        started.append(kw)

    try:
        # 会话被一个非回合持有者占着（HistoryService 编辑路径就是这个形态），且没有回合状态哈希。
        assert await control.acquire_lock(session_id=sid, owner="history:deadbeef")
        queue = SqlQueueStore(sqlite_engine)
        submit = SubmitService(messages=Messages(), queue=queue, control=control, start_turn=start_turn,
                               process_name="test")
        with caplog.at_level(logging.INFO, logger="companion.chat.submit"):
            res = await submit.submit(owner_id=owner, session_id=sid, character_id="linche",
                                      text="第三句话", client_message_id=None)
        assert res.disposition is Disposition.QUEUED
        assert res.turn_id == ""          # 这正是 ooOB 日志里 `turn_id=` 为空的判据
        # 锁还在：此刻排空只会白烧一次 drain_attempts，必须让给清扫（这一行也是取证线索）。
        assert "sweeper" in caplog.text
        assert started == []

        await control.release_lock(session_id=sid, owner="history:deadbeef")
        # 到这里就是线上的死局：锁没了、回合没起、条目躺在队列里。
        assert await control.active_turn(session_id=sid) is None

        async with sqlite_engine.begin() as conn:
            await conn.execute(insert(chat_session).values(id=sid, owner_id=owner, role_id="linche",
                                                           name="s", locale="zh-CN"))
        rec = TurnRecovery(store=SqlTurnRecoveryStore(sqlite_engine), control=control, submit=submit,
                           sessions=SqlSessionStore(sqlite_engine), queue=queue)
        with caplog.at_level(logging.INFO, logger="companion.recovery"):
            drained = await rec.sweep_stranded_queue()
        assert drained == 1
        assert len(started) == 1 and started[0]["message_ids"] == [res.message_id]
        # 条目真的离队了，回合真的在会话控制面上
        assert await queue.list_status(owner_id=owner, session_id=sid, status="queued") == []
        active = await control.active_turn(session_id=sid)
        assert active and active.get("turn_id") == started[0]["turn_id"]
        assert "stranded queue" in caplog.text
    finally:
        await _cleanup(redis_client, sid)


@redis_gated
async def test_sweep_leaves_a_session_its_running_turn_owns(control, redis_client, sqlite_engine):
    """会话有活回合时清扫绝不能插手：那条回合收尾时会自己排空（D §6.4）。

    抢过来不只是多余：`_start` 撞锁失败会把条目退回 queued 并白烧一次 drain_attempts，
    三次之后条目被置 failed，用户看到的是「重试」按钮。
    """
    from companion.db.sql import SqlQueueStore, SqlSessionStore
    from companion.service.chat.recovery import SqlTurnRecoveryStore, TurnRecovery
    from companion.service.chat.submit import SubmitService

    sid, owner = _session_id(), 7
    started: list[dict[str, Any]] = []

    async def start_turn(**kw):
        started.append(kw)

    try:
        assert await control.acquire_lock(session_id=sid, owner="pid:T-LIVE")
        await control.init_turn(session_id=sid, turn_id="T-LIVE", message_ids=[11])
        # 回合已经开始产出：pre_output 会被合并，不会排队（D §6.3）。
        await control.set_phase(session_id=sid, phase=TurnPhase.OUTPUT)
        queue = SqlQueueStore(sqlite_engine)
        submit = SubmitService(messages=Messages(), queue=queue, control=control, start_turn=start_turn,
                               process_name="test")
        res = await submit.submit(owner_id=owner, session_id=sid, character_id="linche",
                                  text="等一等", client_message_id=None)
        assert res.disposition is Disposition.QUEUED and res.turn_id == "T-LIVE"

        rec = TurnRecovery(store=SqlTurnRecoveryStore(sqlite_engine), control=control, submit=submit,
                           sessions=SqlSessionStore(sqlite_engine), queue=queue)
        assert await rec.sweep_stranded_queue() == 0
        assert started == []
        items = await queue.list_status(owner_id=owner, session_id=sid, status="queued")
        assert [i.message_id for i in items] == [res.message_id]
        assert items[0].drain_attempts == 0   # 没被白烧
    finally:
        await _cleanup(redis_client, sid)


async def _cleanup(redis_client, sid):
    from companion.service.turn.redis_control import events_key, lock_key, turn_key

    await redis_client.delete(events_key(sid), turn_key(sid), lock_key(sid))


# ------------------------------------------------ submit 侧：交错窗口立刻排空

@dataclass
class RaceControl:
    """判定撞上交错窗口的控制面：锁在、回合状态没了 ⇒ QUEUED + 空 turn_id；
    提交回来时锁已经释放（线上 ooOB 的时序就是这样）。"""

    held_after: bool = False
    published: list[tuple[str, dict[str, Any]]] = field(default_factory=list)

    async def decide(self, **kw):
        return Disposition.QUEUED, ""

    async def lock_held(self, *, session_id: int) -> bool:
        return self.held_after

    async def publish_many(self, *, session_id: int, events):
        self.published.extend(events)
        return ""

    async def publish(self, *, session_id: int, event: str, data: dict[str, Any]) -> str:
        self.published.append((event, data))
        return ""


@dataclass
class FakeQueueStore:
    items: list[dict[str, Any]] = field(default_factory=list)

    async def enqueue(self, **kw):
        item = type("I", (), {"id": len(self.items) + 1})()
        self.items.append(kw)
        return item


async def test_submit_drains_immediately_when_the_queued_item_has_no_owner():
    """ooOB 的时序：判定撞上「锁在、回合状态已删」，回来时锁已放 → 当场排空，不等 10 秒。"""
    from companion.service.chat.submit import SubmitService

    control = RaceControl()
    queue = FakeQueueStore()
    drained: list[dict[str, Any]] = []

    async def drain_after(**kw):
        drained.append(kw)

    submit = SubmitService(messages=Messages(), queue=queue, control=control,
                           start_turn=lambda **kw: None, drain=drain_after)
    res = await submit.submit(owner_id=7, session_id=99, character_id="linche", text="话",
                              client_message_id=None)
    assert res.disposition is Disposition.QUEUED
    assert drained == [{"owner_id": 7, "session_id": 99, "character_id": "linche"}]


async def test_submit_defers_to_the_sweeper_while_the_lock_is_still_held():
    """锁还在（非回合持锁者没放）：当场排空只会撞锁、白烧 drain_attempts，让给清扫。"""
    from companion.service.chat.submit import SubmitService

    control = RaceControl(held_after=True)
    queue = FakeQueueStore()
    drained: list[dict[str, Any]] = []

    async def drain_after(**kw):
        drained.append(kw)

    submit = SubmitService(messages=Messages(), queue=queue, control=control,
                           start_turn=lambda **kw: None, drain=drain_after)
    res = await submit.submit(owner_id=7, session_id=99, character_id="linche", text="话",
                              client_message_id=None)
    assert res.disposition is Disposition.QUEUED
    assert len(queue.items) == 1          # 条目照常入队，不丢
    assert drained == []


async def test_submit_never_drains_a_queue_a_live_turn_owns():
    """判定带回了 turn_id：那条回合收尾时会排空（D §6.4），提交侧不能抢。"""
    from companion.service.chat.submit import SubmitService

    class LiveControl(RaceControl):
        async def decide(self, **kw):
            return Disposition.QUEUED, "T-LIVE"

    drained: list[dict[str, Any]] = []

    async def drain_after(**kw):
        drained.append(kw)

    submit = SubmitService(messages=Messages(), queue=FakeQueueStore(), control=LiveControl(),
                           start_turn=lambda **kw: None, drain=drain_after)
    res = await submit.submit(owner_id=7, session_id=99, character_id="linche", text="话",
                              client_message_id=None)
    assert res.disposition is Disposition.QUEUED and res.turn_id == "T-LIVE"
    assert drained == []
