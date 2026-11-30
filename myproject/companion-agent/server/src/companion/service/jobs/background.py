"""后台循环：任务队列、提醒调度、主动开口、每日整理。

原来这三件事只存在于独立的 ``worker_jobs`` 进程里。拆出去的理由是多 API 副本时不能每个都扫
（同一条提醒会发 N 次），代价是多一个必须记得部署的进程——不部署它，聊天照常，但记忆、提醒、
主动消息全部静默失效，任务堆在表里没有任何报错。

现在默认跟着 API 进程一起跑，只在**一个**进程上开启（``COMPANION_JOBS_IN_API=true``）。
多副本时只给一个副本打开，其余关掉；也可以继续用 ``python -m companion.worker_jobs`` 单独跑。

无论哪种方式，多进程并存都不会重复发：任务队列用 ``FOR UPDATE SKIP LOCKED`` 认领，主动开口用
Redis ``SET NX`` 抢占，每日整理按日期去重。
"""

from __future__ import annotations

import asyncio
import logging
import os
import socket
from datetime import UTC, datetime

from companion.service.history.summary import RESUMMARIZE_JOB, TIMELINE_RECORD_JOB

log = logging.getLogger("companion.background")

REMINDER_POLL_SEC = 5.0
INITIATIVE_POLL_SEC = 60.0
DAILY_CHECK_SEC = 3600.0
# 孤儿回合清扫。间隔不必短：判活看 Redis 锁，间隔只决定「用户最多白等多久」。
# 2 分钟是「重启打断的回合大约 2 分钟内被重新驱动」与扫描成本之间的折中。
TURN_RECOVERY_SEC = 120.0
CLAIM_TTL_SEC = 24 * 3600
# 每轮主循环写一次心跳文件的时间间隔。status 据此判断“进程活着但在空转”。
HEARTBEAT_SEC = 30.0


def build_handlers(platform) -> dict:
    """任务队列的处理函数表。缺哪块能力就不注册对应的 kind（未知 kind 会被置 dead）。"""
    from companion.db.sql import SqlConfirmationStore, SqlToolCallStore
    from companion.service.account.purge import PURGE_JOB
    from companion.service.jobs.handlers import (
        AVATAR_SWEEP_JOB, QA_PURGE_JOB, account_purge, audit_trim, avatar_source_sweep, confirmation_expire,
        memory_record, persona_update, profile_doc_update, qa_purge, session_resummarize, timeline_record,
        timeline_sweep)
    from companion.service.persona.updater import PERSONA_JOB
    from companion.service.profile_doc.updater import PROFILE_DOC_JOB
    from companion.service.timeline.sweep import TIMELINE_SWEEP_JOB
    from companion.agent.memory.pipeline import MEMORY_RECORD_JOB

    handlers = {
        "confirmation.expire": confirmation_expire(SqlConfirmationStore(platform.engine)),
        "audit.trim": audit_trim(SqlToolCallStore(platform.engine)),
    }
    if platform.pipeline is not None:
        handlers[MEMORY_RECORD_JOB] = memory_record(platform.pipeline, sessions=platform.sessions)
    if platform.resummarize is not None:
        handlers[RESUMMARIZE_JOB] = session_resummarize(platform.resummarize)
    if platform.timeline_recorder is not None:
        handlers[TIMELINE_RECORD_JOB] = timeline_record(platform.timeline_recorder, sessions=platform.sessions)
    if platform.timeline is not None:
        handlers[TIMELINE_SWEEP_JOB] = timeline_sweep(platform.timeline)
    if platform.persona_updater is not None:
        handlers[PERSONA_JOB] = persona_update(platform.persona_updater, sessions=platform.sessions)
    if platform.profile_doc_updater is not None:
        handlers[PROFILE_DOC_JOB] = profile_doc_update(platform.profile_doc_updater, sessions=platform.sessions)
    if platform.account is not None:
        handlers[PURGE_JOB] = account_purge(platform.account)
    if platform.qa is not None:
        handlers[QA_PURGE_JOB] = qa_purge(platform.qa, retention_days=platform.qa_retention_days,
                                          objects=platform.objects)
    # getattr 而不是直接读：字段是后加的，测试里的最小 Platform 桩没有它也应能起循环
    if getattr(platform, "avatar_gen", None) is not None:
        handlers[AVATAR_SWEEP_JOB] = avatar_source_sweep(platform.avatar_gen)
    return handlers


def build_initiative_loop(platform):
    """主动开口：扫时间线里快到的事 → 让她说一句 → 投递到收件箱。"""
    from companion.service.turns.platform_brain import PlatformBrain
    from companion.service.proactive.loop import InitiativeLoop
    from companion.service.proactive.router import ChannelRouter
    from companion.service.proactive.scheduler import InitiativeScheduler
    from companion.service.proactive.speaker import PlatformSpeaker
    from companion.service.proactive.models import Channel

    async def claim(key: str) -> bool:
        return bool(await platform.redis.set(f"ca:initiative:{key}", b"1", nx=True, ex=CLAIM_TTL_SEC))

    brain = PlatformBrain(submit=platform.chat.submit, control=platform.chat.control,
                          role="system", kind="proactive", wait_for_busy=False)

    async def relationship_warmth(user_id: str, role_id: str) -> float | None:
        """关系闸门用：None = 还没聊过（不抬门槛），数字 = 衰减后的有效温度。"""
        from companion.service.relationship.model import effective_warmth

        row = await platform.relationship.get(owner_id=int(user_id), role_id=role_id)
        if row is None:
            return None
        return effective_warmth(row, now=datetime.now(UTC))

    return InitiativeLoop(
        scheduler=InitiativeScheduler(timeline=platform.timeline, preferences_loader=platform.preferences.load,
                                      state_loader=platform.ledger.state_for,
                                      relationship_loader=relationship_warmth),
        speak=PlatformSpeaker(sessions=platform.sessions, brain=brain, compliance=platform.compliance),
        router=ChannelRouter({Channel.IN_APP: platform.delivery}, recorder=platform.ledger),
        preferences_loader=platform.preferences.load,
        state_loader=platform.ledger.state_for,
        claim=claim,
    )


async def _every(stop: asyncio.Event, interval: float, work, name: str, heartbeat=None) -> None:
    """按间隔重复执行；单轮失败只记日志，不让循环退出。"""
    while not stop.is_set():
        try:
            await work()
            if heartbeat is not None:
                heartbeat()
        except Exception:  # noqa: BLE001
            log.exception("%s round failed", name)
        try:
            await asyncio.wait_for(stop.wait(), timeout=interval)
        except asyncio.TimeoutError:
            pass


class BackgroundJobs:
    """后台循环的句柄。``start()`` 起协程，``stop()`` 收干净。"""

    def __init__(self, platform, *, heartbeat_path: str = "") -> None:
        self._platform = platform
        self._heartbeat_path = heartbeat_path
        self._stop = asyncio.Event()
        self._tasks: list[asyncio.Task] = []
        self._worker = None

    @property
    def running(self) -> bool:
        return any(not t.done() for t in self._tasks)

    def heartbeat(self) -> None:
        """写一次心跳时间戳。jobs 进程不监听端口，PID 活着不代表在干活，靠这个判断。"""
        if not self._heartbeat_path:
            return
        try:
            with open(self._heartbeat_path, "w") as f:      # noqa: PTH123 —— 一行写完，不需要原子替换
                f.write(datetime.now(UTC).isoformat())
        except OSError:
            log.warning("heartbeat write failed", extra={"path": self._heartbeat_path})

    async def start(self) -> None:
        from companion.service.jobs.worker import JobWorker

        platform = self._platform
        owner = f"{socket.gethostname()}:{os.getpid()}"
        self._worker = JobWorker(store=platform.jobs, handlers=build_handlers(platform), owner=owner)
        self.heartbeat()
        # 队列循环单独留在 self._queue 上：它是无限循环，只在独立进程模式下 await 它
        self._queue = asyncio.create_task(self._worker.run_forever(), name="job-queue")
        self._tasks = [self._queue]
        if platform.dispatcher is not None:
            self._tasks.append(asyncio.create_task(_every(
                self._stop, REMINDER_POLL_SEC,
                lambda: platform.dispatcher.run_once(datetime.now(UTC)), "reminder", self.heartbeat), name="reminders"))
        self._tasks.append(asyncio.create_task(
            _every(self._stop, DAILY_CHECK_SEC, lambda: self._schedule_daily(), "daily", self.heartbeat), name="daily"))
        self._tasks.append(asyncio.create_task(
            _every(self._stop, INITIATIVE_POLL_SEC, self._initiative_once, "initiative", self.heartbeat),
            name="initiative"))
        # 孤儿回合清扫。两个入口都覆盖：api 内嵌 jobs（COMPANION_JOBS_IN_API）与
        # worker_jobs 独立进程都带 platform，所以都挂得上这一条。
        # 同一轮里再扫一遍搁浅队列（`Disposition.QUEUED` 且 turn_id 为空的条目原本
        # 没有任何人会来排空 —— ooOB，interruption-forensics-20261130 §7.6 item 3）。
        # 先孤儿后搁浅：孤儿被重驱动或 busy 转排队后，条目由下一轮的搁浅清扫接手。
        recovery = getattr(platform, "turn_recovery", None)
        if recovery is not None:
            async def _recovery_round() -> None:
                await recovery.sweep()
                await recovery.sweep_stranded_queue()

            self._tasks.append(asyncio.create_task(
                _every(self._stop, TURN_RECOVERY_SEC, _recovery_round, "turn-recovery", self.heartbeat),
                name="turn-recovery"))
        log.info("background jobs started (owner=%s, tasks=%d)", owner, len(self._tasks))

    async def _initiative_once(self) -> None:
        loop = getattr(self, "_initiative", None)
        if loop is None:
            loop = self._initiative = build_initiative_loop(self._platform)
        await loop.run_once()

    async def _schedule_daily(self) -> None:
        """入队今天的整理任务。按日期去重，多个进程同时入队也只有一条。"""
        from companion.service.jobs.handlers import AVATAR_SWEEP_JOB, QA_PURGE_JOB
        from companion.service.timeline.sweep import TIMELINE_SWEEP_JOB

        today = datetime.now(UTC).date().isoformat()
        now = datetime.now(UTC).replace(tzinfo=None)
        # avatar.sweep：源图 TTL 清理。平台没配头像（uploads 降级）时 kind 未注册，
        # 队列会把它置 dead——无害但白排队列，所以只在有 avatar_gen 时入队。
        kinds = [TIMELINE_SWEEP_JOB, QA_PURGE_JOB]
        if getattr(self._platform, "avatar_gen", None) is not None:
            kinds.append(AVATAR_SWEEP_JOB)
        for kind in kinds:
            await self._platform.jobs.enqueue(kind=kind, payload={}, run_after=now, dedupe_key=f"{kind}:{today}")

    async def stop(self, timeout: float = 10.0) -> None:
        self._stop.set()
        for task in self._tasks:
            task.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)
        self._tasks = []


async def run_forever(platform) -> None:
    """独立进程模式（``python -m companion.worker_jobs``）：起循环，一直跑到被取消。"""
    import contextlib

    jobs = BackgroundJobs(platform)
    await jobs.start()
    try:
        with contextlib.suppress(asyncio.CancelledError):
            await asyncio.gather(*jobs._tasks)    # noqa: SLF001 —— 独立模式下由这些任务决定进程何时退出
    finally:
        await jobs.stop()
