"""首句链路的计时埋点补洞（D6 处置 §7-3）。

现网/新端三处「看不见」的时长，本文件把它们钉成契约：

1. **QUEUED 挂等**：ooOB 会话 msg 2241 排队 123s 超时、0 deltas
   （interruption-forensics-20261130 §1/§5）。`voice turn queued` 与
   `voice turn drained` 之间没有时长字段，「首 delta after_ms」把排队挂等与
   模型出字混成一个数。（排队为什么不被 drain 是 chat 侧的另一刀，不在本刀。）
2. **join key**：`voice reply first_ms/total_ms` 是全链终点，但这行没有 ``turn=``——
   按时间近似配对，多回合/被打断重来的窗口里会配错。补上后 submit→prelude→
   prepare→llm start→first delta→tts first→reply 能用同一个 turn_id 串起来。
3. **握手**：新端实锤 `hello_sent` 重试 n=3→7 才 ack（≈12s）。服务端只有
   `protocol negotiated` 的时间戳，进房（bridge 挂上）到 hello 到达没有时长字段。
   补 ``since_attach_ms``：首句的最上游第一次可直接读。
"""

from __future__ import annotations

import logging
from types import SimpleNamespace

from companion.service.turn.queue import Disposition
from test_platform_brain import TURN, FakeControl, FakeSubmit, _brain, _collect, _request


# ---------------------------------------------------------------- 1. QUEUED 挂等


async def test_queued_drain_logs_its_wait_ms(caplog):
    control = FakeControl()

    def script(ctrl: FakeControl) -> None:
        ctrl.add("turn.started", turn_id=TURN, user_message_ids=[11])
        ctrl.add("message.delta", turn_id=TURN, delta="我在。")
        # 没有终止事件的话 tokens() 会挂到 120s 超时才收——测试要的是 drain 行，不是超时。
        ctrl.add("message.done", turn_id=TURN)

    submit = FakeSubmit(control, script, disposition=Disposition.QUEUED, turn_id=None)
    brain = _brain(control, submit)

    with caplog.at_level(logging.INFO, logger="companion.service.turns.platform_brain"):
        turn = await brain.start_turn(_request())
        text = await _collect(turn)

    assert text == "我在。"
    drained = next(r.message for r in caplog.records if "voice turn drained" in r.message)
    assert "after_ms=" in drained, drained


# ---------------------------------------------------------------- 2. reply 行的 turn=


async def test_voice_reply_line_carries_the_turn_id(caplog, monkeypatch):
    from livekit.agents import Agent

    from companion.api.livekit.agent import build_agent_class
    from test_voice_record import Pipeline, _fake_default, _frames, _texts

    monkeypatch.setattr(Agent.default, "tts_node", _fake_default(_frames()), raising=True)
    agent = build_agent_class()(pipeline=Pipeline(turn_id="01TURNX"), user_id="1002",
                                character_id="linche", chat_session_id=42)
    ctx = SimpleNamespace(items=[SimpleNamespace(role="user", text_content="今天好累")])

    with caplog.at_level(logging.INFO, logger="companion.api.livekit.agent"):
        async for _ in agent.llm_node(ctx, [], None):
            pass
        node = agent.tts_node(_texts("我在。"), None)
        if hasattr(node, "__await__"):
            node = await node
        [f async for f in node]

    reply = next(r.message for r in caplog.records if "voice reply" in r.message)
    assert "turn=01TURNX" in reply, reply


# ---------------------------------------------------------------- 3. 握手时长


async def test_handshake_logs_time_to_hello(caplog):
    from companion.agent.protocol import TOPIC_CTL, encode, new_envelope
    from companion.api.livekit.protocol_bridge import ProtocolBridge

    async def _send(topic: str, payload: bytes) -> None:
        return None

    bridge = ProtocolBridge(send=_send, identity="agent-linche", local_identity="agent-linche",
                            sid="s-timing")
    hello = encode(new_envelope(
        "control.hello",
        args={"proto": {"min": 2, "max": 2}, "caps": {"presentation.emotion": 1},
              "limits": {"max_payload_bytes": 4096},
              "client": {"app": "companion", "version": "1.0", "sdk": "2.29.0"}},
        seq=0, ep="ep-a", ident="h-1"))

    with caplog.at_level(logging.INFO, logger="companion.api.livekit.protocol_bridge"):
        await bridge.on_data(hello, topic=TOPIC_CTL, publisher_identity="user-1002",
                             publisher_kind="STANDARD")

    line = next(r.message for r in caplog.records if "protocol negotiated" in r.message)
    assert "since_attach_ms=" in line, line
