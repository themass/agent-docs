"""语音网关：把 VoiceRef 路由到已注册的供应商，并兜住供应商故障。

三件事在这里，不在适配器里：

1. **按句断句**。agent 吐的是任意切分的文本片段，TTS 要整句才自然；断句策略是
   供应商无关的，所以放在网关（设计文档第 13 节）。
2. **短句缓存**。问候语这类固定短句每回合都要合成一次，缓存能省掉首包延迟。
   只缓存短句：长句千变万化，缓存命中率低还占内存。
3. **故障切换**。连续失败 N 次后切到备用供应商，每次切换都记日志。
4. **有限预取**。上一句在播的时候，下一句已经在合成（见 ``_tts``）。这是首句之后
   各句之间的空档唯一的来源：串行时句 k+1 要等句 k 的音频全吐完才开始合成。
5. **每句超时 + 降级 + 队列 drain**（延迟刀 C3 §2.3）。单句合成超过
   ``task_timeout_s`` 就重试一次，再失败就丢掉这一句继续跑后面的句子——一句吊死
   不能把整回合的首响拖到 12s。判据与预算都在 ``tts_timeout.TtsDeliveryLedger``
   里，网关只负责执行。

不做的事：不转码、不改采样率、不重放已经吐出去的音频。半句音频已经发给客户端
再换供应商会混音色，比报错更糟，所以只在「一个音频块都还没吐」时才重试——
超时也一样：**已经开始出音频的尝试不重试**，重来一遍是同一段话播两次。
"""

from __future__ import annotations

import asyncio
import logging
import os
import time
from collections.abc import AsyncIterator, Iterable, Mapping
from dataclasses import dataclass
from typing import Any

from companion.agent.text.splitter import SentenceSplitter
from companion.service.voice.port import AudioChunk, Transcript, UnknownVoiceProvider, VoiceProvider, VoiceProviderError, VoiceRef, VoiceUnavailable
from companion.service.voice.tts_timeout import (
    DEFAULT_TTS_TASK_RETRIES,
    DEFAULT_TTS_TASK_TIMEOUT_S,
    DEFAULT_TTS_TURN_TIMEOUT_S,
    TtsDeliveryLedger,
)

log = logging.getLogger("companion.voice")

DEFAULT_FAILURE_THRESHOLD = 2
DEFAULT_MAX_PHRASE_CHARS = 32
DEFAULT_CACHE_CAPACITY = 64
DEFAULT_PREFETCH_SENTENCES = 1
#: 预取句子最多攒多少个音频块就开始背压。预取的是「提前合成」，不是「把整段对话
#: 装进内存」：一帧 20 ms 的话，64 帧不到 1.5 秒的音频。
MAX_BUFFERED_CHUNKS = 64


@dataclass(frozen=True)
class ProviderSwitch:
    """一次故障切换的审计记录。"""

    provider_from: str
    provider_to: str
    direction: str
    failures: int
    reason: str


@dataclass(frozen=True)
class FailureOutcome:
    """一次失败之后网关该怎么走。"""

    retry_on: str | None
    switched: bool


def cache_key(voice_ref: VoiceRef, provider_name: str, text: str) -> tuple[str, str, str]:
    """缓存键。

    带上实际出声的供应商：切到备用供应商后，同一个 ``voice_id`` 未必是同一个
    音色，把两家供应商的音频混用一个键会让耳朵听出「不是我」。
    """
    return (f"{voice_ref.provider}/{voice_ref.voice_id}@{voice_ref.stable_key()}", provider_name, text)


class VoiceGateway:
    """按 VoiceRef 路由，带短句缓存与备用供应商。

    ``primary`` / ``secondary`` 是供应商名（对应注册表的 key），不是 VoiceRef 里的
    provider —— 前者是「这次用谁出力」，后者是「角色要什么声音」。默认都取
    ``voice_ref.provider``，即不配置就没有备用。
    """

    def __init__(
        self,
        providers: Mapping[str, VoiceProvider],
        *,
        primary: str | None = None,
        secondary: str | None = None,
        asr_provider: str | None = None,
        failure_threshold: int = DEFAULT_FAILURE_THRESHOLD,
        max_phrase_chars: int = DEFAULT_MAX_PHRASE_CHARS,
        cache_capacity: int = DEFAULT_CACHE_CAPACITY,
        prefetch_sentences: int = DEFAULT_PREFETCH_SENTENCES,
        task_timeout_s: float | None = DEFAULT_TTS_TASK_TIMEOUT_S,
        turn_timeout_s: float | None = DEFAULT_TTS_TURN_TIMEOUT_S,
        task_retries: int = DEFAULT_TTS_TASK_RETRIES,
    ) -> None:
        if not providers:
            raise ValueError("VoiceGateway 至少需要一个供应商")
        if failure_threshold < 1:
            raise ValueError("failure_threshold must be positive")
        if max_phrase_chars < 1:
            raise ValueError("max_phrase_chars must be positive")
        if prefetch_sentences < 0:
            raise ValueError("prefetch_sentences must not be negative")
        if task_retries < 0:
            raise ValueError("task_retries must not be negative")
        # 超时值的语义在 tts_timeout.TtsDeliveryLedger 里；这里只做「配了就必须是
        # 正数」的早失败，避免到第一次合成才报错。
        for name, value in (("task_timeout_s", task_timeout_s), ("turn_timeout_s", turn_timeout_s)):
            if value is not None and value <= 0:
                raise ValueError(f"{name} must be positive or None")
        self._providers: dict[str, VoiceProvider] = dict(providers)
        self._primary = primary
        self._secondary = secondary
        self._asr_provider = asr_provider
        self._failure_threshold = failure_threshold
        self._max_phrase_chars = max_phrase_chars
        self._cache_capacity = cache_capacity
        self._prefetch_sentences = prefetch_sentences
        self._task_timeout_s = task_timeout_s
        self._turn_timeout_s = turn_timeout_s
        self._task_retries = task_retries

        self._cache: dict[tuple[str, str, str], tuple[AudioChunk, ...]] = {}
        # 每个方向记住「已经切到谁了」。按方向分开：TTS 出事不代表 ASR 也出事。
        self._active: dict[str, str] = {}
        self._consecutive: dict[str, int] = {}
        self.switches: list[ProviderSwitch] = []
        self.cache_hits = 0
        # 超时降级掉过多少句（跨回合累计）。运维口径：非零就说明有回合的音频链上有洞。
        self.sentences_dropped = 0

    # ---- 查询 ----

    @property
    def registered(self) -> list[str]:
        return sorted(self._providers)

    @property
    def cache_size(self) -> int:
        return len(self._cache)

    def active_provider(self, direction: str = "tts") -> str | None:
        return self._active.get(direction)

    def reset_fallback(self) -> None:
        """运维手段：手动恢复主供应商。

        不自动切回：供应商刚恢复就切回去，抖动时会在两家之间来回跳，每次跳都要
        重建连接、换音色，体验比稳定用备用更差。
        """
        self._active.clear()
        self._consecutive.clear()

    # ---- TTS ----

    def tts(self, text_stream: AsyncIterator[str], voice_ref: VoiceRef) -> AsyncIterator[AudioChunk]:
        """校验同步做，这样未知供应商在调用点就炸，而不是等在第一次迭代。"""
        self._resolve(voice_ref.provider)
        return self._tts(text_stream, voice_ref)

    def _new_budget(self) -> _TurnBudget:
        """一条流一本账：回合兜底从这条流的第一句开始计时，不跨流复用。"""
        return _TurnBudget.start(
            TtsDeliveryLedger(
                task_timeout_s=self._task_timeout_s,
                turn_timeout_s=self._turn_timeout_s,
                max_retries=self._task_retries,
            )
        )

    async def _tts(
        self, text_stream: AsyncIterator[str], voice_ref: VoiceRef
    ) -> AsyncIterator[AudioChunk]:
        if self._prefetch_sentences == 0:
            async for chunk in self._tts_serial(text_stream, voice_ref, self._new_budget()):
                yield chunk
            return

        # 有限预取（参考 Open-LLM-VTuber 的 SentenceOutput → 并行 TTS → 按序播放，
        # 但不引入新的队列框架）：喂句任务把断句结果挂成按序的「合成槽」，每槽一个
        # 独立合成任务 + 一条自己的音频队列——文本一到位就开始合成，不等上一句的
        # 音频吐完；主循环始终按槽的顺序逐块 yield，所以播放顺序与串行版完全一致。
        #
        # 两层上界：槽数 = 1（正在播的）+ prefetch（在途合成）——喂句任务先抢窗口
        # 名额再排槽，窗口满时背压，文本流不会被无限超前消费；每槽的队列攒到
        # MAX_BUFFERED_CHUNKS 块就停，预取的是「提前合成」，不是把整段对话装进内存。
        #
        # 每槽单独排队而不是先攒整句：供应商中途失败时，已经吐出的块仍按原顺序到达
        # 调用方、之后才报错（「不撤回已吐音频」的不变式与串行版一致）。
        budget = self._new_budget()
        pending: "asyncio.Queue[_SentenceSlot | None]" = asyncio.Queue()
        window = asyncio.Semaphore(1 + self._prefetch_sentences)
        feeder_error: list[BaseException | None] = [None]
        feeder = asyncio.create_task(
            self._feed_sentences(text_stream, voice_ref, pending, window, feeder_error, budget)
        )
        current: _SentenceSlot | None = None
        try:
            while True:
                slot = await pending.get()
                if slot is None:  # 喂句任务的结束标记
                    break
                current = slot
                try:
                    async for chunk in self._drain_slot(slot):
                        yield chunk
                finally:
                    current = None
                    # 腾出的名额给喂句任务排下一句——「正在播 1 句 + 在途合成
                    # prefetch 句」是硬上界，不是软提示。
                    window.release()
            if feeder_error[0] is not None:
                # 文本流出错也要先把已合成的句子放完，错误最后才抛（串行版同样如此：
                # 报错点在 for text in text_stream 处，之前的句子已经吐完）。
                raise feeder_error[0]
        finally:
            # 取消语义（契约 v2 §2）：生成器链一关（调用方 aclose / 上游抛异常 /
            # barge 取消整个任务），未播完的合成全部丢弃，不留后台任务。
            # 已经 yield 出去的块本来就不撤回（模块开头的不变式）。
            feeder.cancel()
            tasks = [feeder]
            if current is not None and current.task is not None:
                # 正在播的这句也要停：它的队列满了之后会永远等在 put 上。
                current.task.cancel()
                tasks.append(current.task)
            while True:
                try:
                    slot = pending.get_nowait()
                except asyncio.QueueEmpty:
                    break
                if slot is not None and slot.task is not None:
                    slot.task.cancel()
                    tasks.append(slot.task)
            await asyncio.gather(*tasks, return_exceptions=True)

    async def _tts_serial(
        self, text_stream: AsyncIterator[str], voice_ref: VoiceRef, budget: _TurnBudget
    ) -> AsyncIterator[AudioChunk]:
        """严格串行路径（``prefetch_sentences=0``）：句 k 全吐完才开始句 k+1。

        超时降级在这里同样生效——回退开关只回退「并行」，不回退「一句吊死拖垮整回合」
        的保护。
        """
        splitter = SentenceSplitter()
        async for text in text_stream:
            for sentence in splitter.feed(text):
                async for chunk in self._synthesize(sentence, voice_ref, budget):
                    yield chunk
        for sentence in splitter.flush():
            async for chunk in self._synthesize(sentence, voice_ref, budget):
                yield chunk

    async def _synthesize(
        self, sentence: str, voice_ref: VoiceRef, budget: _TurnBudget
    ) -> AsyncIterator[AudioChunk]:
        """一句的超时保护合成：正常出声照吐，超时按 ``TtsDeliveryLedger`` 的判据降级。

        降级 = 这一句一个字节都不（再）出，然后**继续**：不抛错、不卡后面的句子。
        字幕早在 ``speech.seg`` 发过，所以「文本直发」是自动成立的；缺口只由
        ``sentences_dropped`` 记账。供应商故障（非超时）不经过这里——它照旧从
        ``_one_sentence`` 抛给调用方，故障切换的审计不被降级污染。
        """
        if not budget.allow(attempt=1):
            self._drop(sentence, reason="turn budget")
            return
        attempt = 1
        while True:
            emitted = False
            try:
                async for chunk in self._guarded(self._one_sentence(sentence, voice_ref), budget):
                    emitted = True
                    yield chunk
                return
            except TimeoutError as exc:
                log.warning(
                    "tts task timeout sentence=%r attempt=%d emitted=%s after_ms=%s",
                    _clip(sentence), attempt, emitted,
                    int((time.monotonic() - budget.started) * 1000),
                )
                if not budget.retry(attempt=attempt, exc=exc, emitted=emitted):
                    self._drop(sentence, reason=f"timeout (attempt {attempt})")
                    return
                attempt += 1

    async def _guarded(
        self, chunks: AsyncIterator[AudioChunk], budget: _TurnBudget
    ) -> AsyncIterator[AudioChunk]:
        """给每一次「等下一个音频块」上表。

        表只套在**等待**上：出块之后重新计时。这样 200 字的长句（合成本来就要按音频
        长度吐块）不会被误杀，而冷连接的「首块迟迟不来」和合成中途吊死会被切掉——
        实测 ``first_frame_ms`` min 1.2 / max 12.6 的差异正是前者。

        超时是 ``asyncio.timeout_at`` 取消 ``__anext__`` 得到的 TimeoutError：它会把
        CancelledError 送进供应商生成器（它的 ``finally`` 因此能关连接），与我们自己要
        被取消时走的 CancelledError 是两条路，不会混。
        """
        agen = chunks.__aiter__()
        while True:
            deadline = budget.next_deadline()
            try:
                if deadline is None:
                    chunk = await agen.__anext__()
                else:
                    async with asyncio.timeout_at(deadline):
                        chunk = await agen.__anext__()
            except StopAsyncIteration:
                return
            except TimeoutError:
                # 半路停住的合成必须关干净：它占着供应商的连接。
                aclose = getattr(agen, "aclose", None)
                if aclose is not None:
                    await aclose()
                raise
            yield chunk

    async def _drain_slot(self, slot: _SentenceSlot) -> AsyncIterator[AudioChunk]:
        """按序吐完一个槽的全部音频；槽内错误在已吐块之后重抛（与串行版一致）。"""
        while True:
            item = await slot.queue.get()
            if isinstance(item, _SlotEnd):
                if item.error is not None:
                    raise item.error
                return
            yield item.chunk

    async def _feed_sentences(
        self,
        text_stream: AsyncIterator[str],
        voice_ref: VoiceRef,
        pending: "asyncio.Queue[_SentenceSlot | None]",
        window: asyncio.Semaphore,
        feeder_error: list[BaseException | None],
        budget: _TurnBudget,
    ) -> None:
        """断句 + 排槽。文本流出错也先让已排的槽播完，错误最后由主循环重抛。"""
        splitter = SentenceSplitter()
        try:
            async for text in text_stream:
                for sentence in splitter.feed(text):
                    await self._offer(sentence, voice_ref, pending, window, budget)
            for sentence in splitter.flush():
                await self._offer(sentence, voice_ref, pending, window, budget)
        except asyncio.CancelledError:
            # 取消必须能穿透（与 _one_sentence 同一条纪律）。
            raise
        except BaseException as exc:  # noqa: BLE001 — 上游异常收口给主循环
            feeder_error[0] = exc
        finally:
            # 结束标记。主循环被关时这条 put 无人消费，无所谓——gather 会收掉本任务。
            pending.put_nowait(None)

    async def _offer(
        self,
        sentence: str,
        voice_ref: VoiceRef,
        pending: "asyncio.Queue[_SentenceSlot | None]",
        window: asyncio.Semaphore,
        budget: _TurnBudget,
    ) -> None:
        # 先抢名额再排槽：在途（正在播 + 已排未播）的合成永远不超过 1 + prefetch 句。
        await window.acquire()
        slot = _SentenceSlot(queue=asyncio.Queue(maxsize=MAX_BUFFERED_CHUNKS))
        if not budget.allow(attempt=1):
            # 回合兜底过期：这一句干脆不起合成。槽照排（占名额、立即排空），
            # 顺序与背压都不变——降级只影响这一句有没有声音。
            self._drop(sentence, reason="turn budget")
            slot.queue.put_nowait(_SlotEnd(None))
            pending.put_nowait(slot)
            return
        slot.task = asyncio.create_task(self._produce(sentence, voice_ref, slot, budget))
        pending.put_nowait(slot)

    async def _produce(
        self, sentence: str, voice_ref: VoiceRef, slot: _SentenceSlot, budget: _TurnBudget
    ) -> None:
        """合成一句（带超时降级），把块推进槽的有界队列。故障切换、缓存与
        「未吐字节才重试」都在 ``_one_sentence`` 里——与串行版共用同一段逻辑，不分叉。"""
        try:
            async for chunk in self._synthesize(sentence, voice_ref, budget):
                # 队列满时停在这里：预取的是提前合成，不是无限攒音频。
                await slot.queue.put(_SlotChunk(chunk))
            await slot.queue.put(_SlotEnd(None))
        except asyncio.CancelledError:
            # 被丢弃的槽直接散开：不往队列里塞收尾标记——消费侧已经不在了，
            # 塞标记可能永远等在满队列上。取消必须能穿透（同 _one_sentence 纪律）。
            raise
        except BaseException as exc:  # noqa: BLE001 — 错误经队列交给消费侧再抛
            # 错误与音频块同队：已吐的块先到调用方，错误在后（与串行版一致）。
            # 消费侧在排空这个槽，所以这里不会挂死。
            await slot.queue.put(_SlotEnd(exc))

    async def _one_sentence(self, sentence: str, voice_ref: VoiceRef) -> AsyncIterator[AudioChunk]:
        text = sentence.strip()
        if not text:
            return

        cached = self._lookup(voice_ref, text)
        if cached is not None:
            self.cache_hits += 1
            for chunk in cached:
                yield chunk
            return

        provider_name = self._current_provider("tts", voice_ref.provider)
        emitted = False
        collected: list[AudioChunk] = []
        while True:
            try:
                async for chunk in self._providers[provider_name].tts(_one_text(text), voice_ref):
                    emitted = True
                    if self._cacheable(text):
                        collected.append(chunk)
                    yield chunk
                self._note_success(provider_name, "tts")
                break
            except Exception as exc:  # noqa: BLE001 — 供应商实现不可控，网关负责收口
                # CancelledError 是 BaseException，不会落到这里：取消必须能穿透。
                outcome = self._note_failure(provider_name, "tts", exc)
                if emitted or outcome.retry_on is None or provider_name == outcome.retry_on:
                    raise _as_provider_error(exc, provider_name, "tts") from exc
                # 这一句还没吐字节，换一家重说一遍是听不出来的；已经吐了的绝不重来。
                log.info(
                    "voice retrying sentence on %s after %s failed", outcome.retry_on, provider_name
                )
                provider_name = outcome.retry_on
                emitted = False
                collected.clear()

        if collected and self._cacheable(text):
            self._store(
                cache_key(voice_ref, provider_name, text),
                tuple(collected),
            )

    def _drop(self, sentence: str, *, reason: str) -> None:
        """这一句没有音频了。记账 + 一行日志，然后照常往下走——不抛错。

        日志行是给现网 grep 用的（方案 §2.3 要求 `tts task timeout`）；
        `sentences_dropped` 是给「这一回合的音频链上有洞」留的可查口径。
        """
        self.sentences_dropped += 1
        log.warning("tts sentence dropped sentence=%r reason=%s", _clip(sentence), reason)

    async def precache(self, phrases: Iterable[str], voice_ref: VoiceRef) -> int:
        """预热固定短句（问候语）。返回写入缓存条数。

        走同一个 ``_one_sentence`` 路径，故障切换与缓存键规则就不会和实时路径分叉。
        """
        self._resolve(voice_ref.provider)
        written = 0
        for phrase in phrases:
            splitter = SentenceSplitter(max_chars=self._max_phrase_chars)
            for sentence in splitter.feed(phrase) + splitter.flush():
                text = sentence.strip()
                if not text or not self._cacheable(text):
                    continue
                key = cache_key(
                    voice_ref, self._current_provider("tts", voice_ref.provider), text
                )
                if key in self._cache:
                    continue
                if [chunk async for chunk in self._one_sentence(text, voice_ref)]:
                    written += 1
        return written

    # ---- ASR ----

    def asr(self, audio_stream: AsyncIterator[bytes], *, provider: str | None = None) -> AsyncIterator[Transcript]:
        name = provider or self._asr_provider or self._default_asr()
        self._resolve(name)
        return self._asr(audio_stream, name)

    async def _asr(
        self, audio_stream: AsyncIterator[bytes], provider_name: str
    ) -> AsyncIterator[Transcript]:
        """不重试在流的 ASR。

        音频流是一次性的：供应商已经读掉的帧没法重放，换一家接着读等于让它从句子
        中间开始识别。失败只记数、切下一次的供应商，本次直接报错。
        """
        name = self._current_provider("asr", provider_name)
        try:
            async for transcript in self._providers[name].asr(audio_stream):
                yield transcript
            self._note_success(name, "asr")
        except Exception as exc:  # noqa: BLE001
            # 记失败即可：切换只对下一次生效，return 值（retry_on）在 ASR 上不用。
            self._note_failure(name, "asr", exc)
            raise _as_provider_error(exc, name, "asr") from exc

    def _default_asr(self) -> str:
        for candidate in (self._primary, self._active.get("asr")):
            if candidate:
                return candidate
        if len(self._providers) == 1:
            return next(iter(self._providers))
        raise UnknownVoiceProvider(
            "无法确定 ASR 供应商：请给 VoiceGateway(asr_provider=...) 或 asr(..., provider=...)，"
            f"已注册：{', '.join(self.registered)}"
        )

    # ---- 内部 ----

    def _resolve(self, name: str) -> VoiceProvider:
        try:
            return self._providers[name]
        except KeyError:
            raise UnknownVoiceProvider(
                f"未注册的语音供应商 {name!r}；已注册：{', '.join(self.registered)}"
            ) from None

    def _current_provider(self, direction: str, requested: str) -> str:
        return self._active.get(direction) or requested

    def _fallback_for(self, direction: str, requested: str) -> str | None:
        """备用供应商。

        TTS 只用显式配置的 ``secondary``：悄悄换到另一个 TTS 供应商就会换音色，
        这是产品决定，不能由故障隐式决定。ASR 没有音色问题，可以回落到 ``primary``。
        """
        for candidate in (
            self._secondary,
            self._primary if direction == "asr" else None,
        ):
            if candidate and candidate != requested and candidate in self._providers:
                return candidate
        return None

    def _note_success(self, provider_name: str, direction: str) -> None:
        self._consecutive.pop(f"{direction}:{provider_name}", None)

    def _note_failure(self, provider_name: str, direction: str, exc: Exception) -> FailureOutcome:
        """记一次失败，返回这次该不该换人重来。

        两件事分开：**这一句**能不能换人重说（只要有备用就行），和**以后**是否固定
        走备用（连续失败到阈值）。混在一起的话，阈值配成 2 就要让用户听两次报错。
        """
        key = f"{direction}:{provider_name}"
        count = self._consecutive.get(key, 0) + 1
        self._consecutive[key] = count
        fallback = self._fallback_for(direction, provider_name)
        retry_on = fallback if fallback != provider_name else None

        if count < self._failure_threshold:
            log.warning(
                "voice provider %s failed (%s, %d/%d): %s",
                provider_name, direction, count, self._failure_threshold, exc,
            )
            return FailureOutcome(retry_on=retry_on, switched=False)

        if fallback is None:
            log.error(
                "voice provider %s failed %d times (%s) and no fallback is configured: %s",
                provider_name, count, direction, exc,
            )
            return FailureOutcome(retry_on=None, switched=False)

        if self._active.get(direction) == fallback:
            # 已经切过去了还在这里报失败，说明是那一句自己的问题，不重复记账。
            self._consecutive.pop(key, None)
            return FailureOutcome(retry_on=None, switched=False)

        self._active[direction] = fallback
        self._consecutive.pop(key, None)
        record = ProviderSwitch(
            provider_from=provider_name,
            provider_to=fallback,
            direction=direction,
            failures=count,
            reason=f"{type(exc).__name__}: {exc}",
        )
        self.switches.append(record)
        log.error(
            "voice provider switched %s -> %s (%s) after %d consecutive failures: %s",
            provider_name, fallback, direction, count, exc,
        )
        return FailureOutcome(retry_on=fallback, switched=True)

    def _cacheable(self, text: str) -> bool:
        return 0 < len(text) <= self._max_phrase_chars

    def _lookup(self, voice_ref: VoiceRef, text: str) -> tuple[AudioChunk, ...] | None:
        if not self._cacheable(text):
            return None
        provider_name = self._current_provider("tts", voice_ref.provider)
        return self._cache.get(cache_key(voice_ref, provider_name, text))

    def _store(self, key: tuple[str, str, str], chunks: tuple[AudioChunk, ...]) -> None:
        if key not in self._cache and len(self._cache) >= self._cache_capacity:
            # 简单 FIFO：短句缓存命中集中在问候语上，LRU 的额外记账不值当。
            oldest = next(iter(self._cache))
            self._cache.pop(oldest, None)
        self._cache[key] = chunks


@dataclass
class _TurnBudget:
    """一条音频流的超时账本：`TtsDeliveryLedger` 的判据 + 这条流自己的起点。

    回合兜底从**这条流的第一句**计时，不是从网关创建计时——网关是常驻的，跨回合复用
    一本账会让第二句之后的所有回合一律「预算耗尽」。
    """

    ledger: TtsDeliveryLedger
    started: float
    turn_deadline: float | None

    @classmethod
    def start(cls, ledger: TtsDeliveryLedger) -> "_TurnBudget":
        now = time.monotonic()
        return cls(ledger=ledger, started=now, turn_deadline=ledger.turn_deadline(now))

    def remaining(self) -> float | None:
        return self.ledger.remaining_budget(self.turn_deadline, time.monotonic())

    def allow(self, *, attempt: int) -> bool:
        return self.ledger.allow_attempt(attempt=attempt, remaining_budget_s=self.remaining())

    def retry(self, *, attempt: int, exc: BaseException | None, emitted: bool) -> bool:
        return self.ledger.retry_on_timeout(
            attempt=attempt, exc=exc, remaining_budget_s=self.remaining(), emitted=emitted
        )

    def next_deadline(self) -> float | None:
        """下一个音频块最迟该到、以及这一次等待最长可以停多久。"""
        return self.ledger.attempt_deadline(time.monotonic())


def _clip(text: str, limit: int = 40) -> str:
    """日志里的句子截断：一整段转写会把日志行冲垮。"""
    text = text.strip()
    return text if len(text) <= limit else text[:limit] + "…"


def _as_provider_error(exc: Exception, provider_name: str, direction: str) -> VoiceProviderError:
    if isinstance(exc, VoiceProviderError):
        return exc
    return VoiceProviderError(
        f"{provider_name} {direction} failed: {exc}", provider=provider_name, direction=direction
    )


@dataclass(frozen=True)
class _SlotChunk:
    chunk: AudioChunk


@dataclass(frozen=True)
class _SlotEnd:
    error: BaseException | None


#: 队列里流转的东西：音频块，或者「这一句到此为止」（带错误就是带错误）。
_SlotItem = _SlotChunk | _SlotEnd


@dataclass
class _SentenceSlot:
    """一个预取槽：合成任务 + 它自己的有界音频队列。

    结束标记与音频块走同一条队列，保证「错误在已吐块之后才到达调用方」。
    """

    queue: "asyncio.Queue[_SlotItem]"
    task: "asyncio.Task[None] | None" = None


async def _one_text(text: str) -> AsyncIterator[str]:
    yield text
