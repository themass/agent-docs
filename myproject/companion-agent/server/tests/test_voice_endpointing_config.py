"""端点判定参数可配置（D6 处置 §7-2）：min_delay 从写死常量改为 Settings，支持灰度与一键回滚。

背景（interruption-forensics-20261130 §2）：现网 min_delay=0.75 对当前火山 ASR 链过激，
框架 WARNING「consider raising min_delay」出现 3 次；ooOB 会话第一个 ≥0.75s 停顿即提交回合，
llm_node 刚起（未出话）就被紧随的 ASR final 掐掉，三回合 said=''。

这一刀要守住的契约：
1. 默认值 = 1.0s（灰度起点；生产旧值 0.75，f29af98f 曾一步提到 1.2——按批准口径从 1.0 起灰，
   第二档用环境变量设 1.2，不必再改代码）。
2. 环境变量 `COMPANION_VOICE_ENDPOINTING_MIN_DELAY` / `..._MAX_DELAY` 能改，且改的是
   **房间装配时读到的值**（`build_session_options` 每房间调一次，不是模块级快照）。
   注意上线语义：job 进程的环境继承自 worker，改 .env 必须重启 worker 才吃到——见
   docs/d6-endpointing-first-audio-20261201.md 的灰度与回滚一节。
3. 配错（min ≥ max）不许静默：夹回 max 之下并留 WARNING——min≥max 的 endpointing 行为
   在框架侧未定义，比拒绝启动更难查。
"""

from __future__ import annotations

import logging

from companion.api.livekit.entrypoint import build_session_options


def _endpointing() -> dict:
    return build_session_options(mode="voice", voice_factory=None)["turn_handling"]["endpointing"]


def test_default_min_delay_is_the_gray_rung():
    """仓库默认 1.0s：高于生产旧值 0.75，低于 max_delay=4.0。"""
    ep = _endpointing()
    assert ep["min_delay"] == 1.0
    assert ep["max_delay"] == 4.0


def test_env_var_moves_min_delay(monkeypatch):
    """灰度调档不改代码：env 设 1.2（第二档）装配出的就是 1.2。"""
    from companion import config

    monkeypatch.setattr(config.settings, "companion_voice_endpointing_min_delay", 1.2, raising=False)
    ep = _endpointing()
    assert ep["min_delay"] == 1.2
    assert ep["max_delay"] == 4.0


def test_env_var_rolls_back_to_the_old_value(monkeypatch):
    """一键回滚：env 回 0.75，装配立即回到旧行为，无需回滚代码。"""
    from companion import config

    monkeypatch.setattr(config.settings, "companion_voice_endpointing_min_delay", 0.75, raising=False)
    assert _endpointing()["min_delay"] == 0.75


def test_min_not_below_max_is_clamped_and_logged(monkeypatch, caplog):
    """min ≥ max 不能静默进框架：夹到 max 之下并留一行 WARNING。"""
    from companion import config

    monkeypatch.setattr(config.settings, "companion_voice_endpointing_min_delay", 5.0, raising=False)
    monkeypatch.setattr(config.settings, "companion_voice_endpointing_max_delay", 4.0, raising=False)
    with caplog.at_level(logging.WARNING, logger="companion.api.livekit.entrypoint"):
        ep = _endpointing()
    assert ep["min_delay"] < ep["max_delay"]
    assert any("endpointing" in r.message for r in caplog.records)
