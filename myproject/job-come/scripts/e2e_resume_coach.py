#!/usr/bin/env python3
"""Simulate a real user through the resume coach: paste → confirm → chat edit → assert.

The last step is the whole reason this script exists. A chat with the resume coach is
only worth anything if an approved patch lands in the stored profile: a new ``version``
and different text. Everything before it — pasted resume text, the background parse,
the profile confirm — exists so that assertion measures a real flow instead of a
fixture.

Safety on production
--------------------
The script registers its **own** throwaway account
(``jc-e2e-<tag>-resume@sspacee.com``, random password that is never printed) and only
ever touches that account's profile. It never uses, reads or writes anyone else's: the
profile it edits is the one it just created. A taken address steps to the next suffix
rather than logging into an existing account.

Real model calls are part of the flow (parsing, and the coach's own turn), so nothing
here assumes a synchronous answer: the parse is polled and the SSE turn is read event
by event.

``--dry-run`` walks the whole script against canned payloads and prints every request
it would send. That checks the script's shape and its assertions; it says nothing about
the server. A real run needs the backend deployed and leaves an account behind — clean
up with ``./scripts/jc-purge.py --i-know-which-db <db> 'jc-e2e-%'``.

Usage
-----
    cd docs/myproject/job-come
    ../../../venv/bin/python scripts/e2e_resume_coach.py --dry-run
    ../../../venv/bin/python scripts/e2e_resume_coach.py --base-url http://127.0.0.1:8000/api/v1
    ../../../venv/bin/python scripts/e2e_resume_coach.py
"""

from __future__ import annotations

import argparse
import json
import secrets
import sys
import time
from collections.abc import Callable
from datetime import datetime
from typing import Any

import httpx

DEFAULT_BASE_URL = "https://jc.sspacee.com/api/v1"
TEST_EMAIL_DOMAIN = "sspacee.com"

#: A bullet containing one of these is the kind the coach is meant to make concrete.
VAGUE_WORDS = ("参与", "协助", "优化", "推动")

#: A paste a real candidate would send: companies, titles, month ranges, quantified
#: bullets — plus one deliberately vague bullet for the coach to rewrite. Every fact
#: here is fictional, so the script never ships a real person's history to a model.
RESUME_TEXT = """姓名：陈书白
邮箱：chenshubai@example.com
电话：138-0000-0000
城市：杭州

个人概述
6 年后端与数据平台经验，近两年专注实时计算与风控方向。习惯把一个慢系统拆开看清楚瓶颈在哪，
再用工程手段把它压下去；带过 4 人小组，负责架构评审和招人。

工作经历

蓝鲸支付（杭州）｜高级后端工程师｜2021.06 - 至今
- 主导交易风控规则引擎重构，策略上线周期从 2 周缩短到 2 天
- 把实时决策服务从离线批处理迁到 Flink，日均处理 1.2 亿条事件，P99 延迟从 800ms 降到 120ms
- 带 4 人小组，负责反欺诈方向的架构评审与招聘面试
- 参与风控模型优化

星澜科技（杭州）｜后端工程师｜2018.07 - 2021.05
- 负责订单中心的服务拆分，把单体应用拆成 6 个微服务
- 建设统一灰度发布平台，覆盖 40 多个服务，发布回滚时间从 30 分钟降到 3 分钟
- 支撑大促峰值 3.5 万 QPS，全链路无故障

教育经历
杭州电子科技大学 软件工程 本科 2014.09 - 2018.06
"""


class StepError(RuntimeError):
    """A step failed. The message carries the HTTP status and the response body."""


class JcClient:
    """The cookie session the web app uses — JC has no bearer token.

    ``httpx.Client`` keeps the ``jc_session`` HttpOnly cookie in its jar and replays it
    on every later request, which is what a browser does.
    """

    def __init__(self, base_url: str, *, dry_run: bool) -> None:
        self.dry_run = dry_run
        self._http = httpx.Client(
            base_url=base_url,
            timeout=httpx.Timeout(20.0, read=90.0),
            headers={"Accept": "application/json"},
        )

    def close(self) -> None:
        self._http.close()

    def call(
        self,
        method: str,
        path: str,
        *,
        note: str,
        body: dict[str, Any] | None = None,
        dry: Any = None,
    ) -> Any:
        if self.dry_run:
            print(f"[dry-run] {method} {path}{_brief(body)}")
            return dry() if callable(dry) else dry
        response = self._http.request(method, path, json=body)
        if response.status_code >= 400:
            raise StepError(
                f"{note}：{method} {path} → HTTP {response.status_code}\n"
                f"    response body: {response.text[:2000]}"
            )
        return response.json() if response.content else {}

    def stream(
        self,
        path: str,
        body: dict[str, Any],
        *,
        note: str,
        dry: Callable[[], list[dict[str, Any]]] | list[dict[str, Any]] | None = None,
    ) -> list[dict[str, Any]]:
        """POST one agent message and read the SSE reply as a list of events.

        Frames are parsed by hand: ``data:`` lines grouped by a blank line, the same
        reading ``streamAgentMessage`` (web) and ``streamElevatePreview`` (mobile) use.
        Neither the stdlib nor httpx ships an SSE client, and the keep-alive arrives as
        a ``{"type": "ping"}`` event rather than as a separate protocol feature.
        """
        if self.dry_run:
            print(f"[dry-run] POST {path}{_brief(body)}")
            events = dry() if callable(dry) else list(dry or [])
            for event in events:
                print(f"[dry-run]     ← event {event.get('type')}")
            return events
        with self._http.stream(
            "POST", path, json=body, headers={"Accept": "text/event-stream"}
        ) as response:
            if response.status_code >= 400:
                response.read()
                raise StepError(
                    f"{note}：POST {path} → HTTP {response.status_code}\n"
                    f"    response body: {response.text[:2000]}"
                )
            events = _read_sse(response)
        for event in events:
            if event.get("type") == "error":
                raise StepError(f"{note}：agent 回合以 error 事件结束：{event}")
        return events


def _brief(body: dict[str, Any] | None) -> str:
    if not body:
        return ""
    # The register call's password must not land in the transcript: this output is what
    # gets pasted into a bug report, and `jc-purge.py` keeps the same rule for hashes.
    printable = {k: ("***" if k == "password" else v) for k, v in body.items()}
    text = json.dumps(printable, ensure_ascii=False)
    return f" {text}" if len(text) <= 240 else f" {text[:240]} …"


def _read_sse(response: httpx.Response) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    buffer = ""
    for chunk in response.iter_raw():
        buffer += chunk.decode("utf-8", errors="replace").replace("\r\n", "\n")
        while True:
            split = buffer.find("\n\n")
            if split < 0:
                break
            events.extend(_parse_frame(buffer[:split]))
            buffer = buffer[split + 2 :]
    events.extend(_parse_frame(buffer))
    if not any(event.get("type") == "done" for event in events):
        print(f"  warning: 流里没有 done 事件（共收到 {len(events)} 个事件）")
    return events


def _parse_frame(frame: str) -> list[dict[str, Any]]:
    data = "\n".join(
        line[5:].lstrip() for line in frame.split("\n") if line.startswith("data:")
    )
    if not data:
        return []
    try:
        parsed = json.loads(data)
    except json.JSONDecodeError:
        return [{"type": "unparsable", "raw": data[:400]}]
    return [parsed] if isinstance(parsed, dict) else []


def reply_text(events: list[dict[str, Any]]) -> str:
    return "".join(
        str(event.get("content") or "") for event in events if event.get("type") == "token"
    )


def confirm_ids(events: list[dict[str, Any]]) -> list[str]:
    return [
        str(event["confirm_id"])
        for event in events
        if event.get("type") == "confirm" and event.get("confirm_id")
    ]


def signature_of(payload: dict[str, Any]) -> str:
    """The profile text a patch is supposed to change. Comparing this is the assertion."""
    parts = [str(payload.get("summary") or "")]
    for experience in payload.get("experiences") or []:
        parts.append(str(experience.get("scope") or ""))
        parts.extend(str(item) for item in experience.get("highlights") or [])
    return "\n".join(parts)


def pick_vague_highlight(payload: dict[str, Any]) -> tuple[str, str] | None:
    """The bullet most in need of specifics: ``(company, bullet)``; shortest wins."""
    best: tuple[str, str] | None = None
    for experience in payload.get("experiences") or []:
        for bullet in experience.get("highlights") or []:
            text = str(bullet).strip()
            if not text or not any(word in text for word in VAGUE_WORDS):
                continue
            if best is None or len(text) < len(best[1]):
                best = (str(experience.get("company") or "这段经历"), text)
    return best


def coach_request(company: str, bullet: str) -> str:
    return (
        f"「{company}」这段经历里，这条要点写得太笼统：「{bullet}」。\n"
        "请基于这段已有的事实把它写具体：说清做了什么、覆盖多大范围、结果怎么衡量；"
        "不要新增我没写过的公司、日期或数字。改好之后直接提修改，我在确认卡上看。"
    )


#: When the coach refuses to rewrite without new facts it is behaving correctly: it must
#: not invent a candidate's work. A real user answers its question, so this message is
#: that answer — concrete work from the persona's own background (the 1.2 亿 volume is
#: already in the paste), which gives the coach grounded material and a confirm card.
NUDGE_REQUEST = (
    "我补充事实：这条要点背后我具体做的是特征处理与实时推理链路——把离线特征迁到在线特征服务，"
    "特征生效从 T+1 缩短到分钟级，误拒率下降约 8%，模型在日均 1.2 亿条事件上实时打分。"
    "这些就是我本人做的工作。请据此把这条要点改写具体，并直接提交修改，我要在确认卡上看 diff。"
)


def register_test_account(api: JcClient, tag: str) -> tuple[str, str]:
    """Register this run's own account and log in with it (register sets ``jc_session``)."""
    stem = f"jc-e2e-{tag}-resume"
    for attempt in range(1, 6):
        suffix = "" if attempt == 1 else f"-{attempt}"
        email = f"{stem}{suffix}@{TEST_EMAIL_DOMAIN}"
        try:
            api.call(
                "POST",
                "/auth/register",
                note="注册测试账号",
                body={
                    "email": email,
                    # RegisterRequest wants 8..128; random, and never printed.
                    "password": secrets.token_urlsafe(12),
                    "display_name": "E2E 简历教练",
                },
                dry={"user": {"id": "dry-user", "email": email, "email_verified": False}},
            )
        except StepError as exc:
            if "email_taken" in str(exc):
                print(f"  {email} 已存在（今天可能跑过一次），换下一个后缀")
                continue
            raise
        print(f"  测试账号：{email}")
        return email, f"{stem}{suffix}"
    raise StepError("注册连续 5 个邮箱都是 email_taken；先跑 ./scripts/jc-purge.py 清理")


def wait_for_parse(
    api: JcClient, profile_id: str, *, timeout: float, dry: Callable[[], dict[str, Any]]
) -> dict[str, Any]:
    """``from-text`` hands structuring to a background task, so poll instead of assuming."""
    deadline = time.monotonic() + timeout
    interval = 3.0
    while True:
        profile = api.call(
            "GET", f"/profiles/{profile_id}", note="读取档案（等解析）", dry=dry
        )
        sources = profile.get("sources") or []
        status = str(sources[0].get("parse_status")) if sources else "no-source"
        print(f"  parse_status={status} version={profile.get('version')}")
        if status == "done":
            return profile
        if status == "failed":
            raise StepError(
                "档案解析失败："
                + str((sources[0] if sources else {}).get("parse_error"))
                + f"\n    profile: {json.dumps(profile, ensure_ascii=False)[:1500]}"
            )
        if time.monotonic() + interval > deadline:
            raise StepError(f"档案解析超过 {timeout:.0f}s 仍未完成（最后状态 {status}）")
        if api.dry_run:
            return profile
        time.sleep(interval)
        interval = min(interval * 1.5, 15.0)


def run_turn(
    api: JcClient,
    agent_session_id: str,
    *,
    content: str,
    note: str,
    message_tag: str,
    dry: Callable[[], list[dict[str, Any]]] | list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    return api.stream(
        f"/agent/sessions/{agent_session_id}/messages",
        {
            "content": content,
            "attachments": [],
            "reply_locale": "zh-CN",
            # The resume studio's context: page and step decide which turn context the
            # role builds; focus stays null because the request names the bullet itself.
            "ui_context": {"page": "resume-agent", "step": "review", "focus": None},
            # The client mints this id (TECH-API §Agent 消息幂等); a resend of the same
            # message would reuse it. One id per message here, since nothing is resent.
            "client_message_id": f"e2e-resume-{message_tag}",
        },
        note=note,
        dry=dry,
    )


def approve_first_confirm(
    api: JcClient, agent_session_id: str, events: list[dict[str, Any]], ids: dict[str, Any]
) -> dict[str, Any]:
    """Approve every confirmation card the turn produced. Cards are the only way a model
    changes profile facts (ADR-003), so an unapproved card means nothing was written."""
    card_ids = confirm_ids(events)
    ids["agent_confirm_ids"] = card_ids
    if not card_ids:
        raise StepError(
            "agent 回合没有产生 confirm 事件，所以没有任何待确认的档案修改。\n"
            f"    回复原文：{reply_text(events)[:1200]}"
        )
    last: dict[str, Any] = {}
    for confirm_id in card_ids:
        last = api.call(
            "POST",
            f"/agent/sessions/{agent_session_id}/confirm",
            note="确认档案修改卡片",
            body={"confirm_id": confirm_id, "approved": True},
            dry={
                "status": "applied",
                "confirm_id": confirm_id,
                "profile_id": "dry-profile",
                "version": 99,
                "edited": False,
            },
        )
        print(f"  confirm {confirm_id} → {last.get('status')}")
        if last.get("status") != "applied":
            raise StepError(
                f"确认卡 {confirm_id} 未被应用：{json.dumps(last, ensure_ascii=False)[:800]}"
            )
    return last


def run(api: JcClient, args: argparse.Namespace, ids: dict[str, Any]) -> None:
    email, _stem = register_test_account(api, args.tag)
    ids["email"] = email

    print("\n[1] 粘贴文本建档 POST /profiles/from-text")
    created = api.call(
        "POST",
        "/profiles/from-text",
        note="粘贴文本建档",
        body={"raw_text": RESUME_TEXT, "title": "E2E 简历教练回归样本"},
        dry={
            "id": "dry-profile",
            "status": "draft",
            "version": 1,
            "payload": {"summary": "", "experiences": []},
            "sources": [
                {
                    "id": "dry-source",
                    "file_name": "E2E 简历教练回归样本",
                    "parse_status": "pending",
                    "parse_error": None,
                }
            ],
        },
    )
    profile_id = str(created["id"])
    ids["profile_id"] = profile_id

    print("\n[2] 等后台解析完成（GET /profiles/{id} 轮询 sources[].parse_status）")
    parsed = wait_for_parse(api, profile_id, timeout=args.parse_timeout, dry=_dry_parsed)
    if not (parsed.get("payload") or {}).get("experiences"):
        raise StepError(
            "解析完成但档案里没有 experiences，后面的对话改档案无从断言：\n    "
            + json.dumps(parsed.get("payload"), ensure_ascii=False)[:1500]
        )

    print("\n[3] 确认档案 POST /profiles/{id}/confirm")
    confirmed = api.call(
        "POST",
        f"/profiles/{profile_id}/confirm",
        note="确认档案",
        dry={"id": profile_id, "status": "confirmed", "version": 2, "confirmed_at": "now"},
    )
    version_before = int(confirmed["version"])
    ids["profile_version_before"] = version_before

    before = api.call("GET", f"/profiles/{profile_id}", note="读取确认后的档案", dry=_dry_after_confirm)
    text_before = signature_of(before["payload"])
    vague = pick_vague_highlight(before["payload"])
    if vague is None:
        print("  note: 解析出的要点里没有笼统措辞，仍照常请教练改写最短的那条")
        for experience in before["payload"].get("experiences") or []:
            for bullet in experience.get("highlights") or []:
                if str(bullet).strip():
                    vague = (str(experience.get("company") or "这段经历"), str(bullet).strip())
                    break
            if vague:
                break
    if vague is None:
        raise StepError("档案里没有任何可用要点，无法让教练改写")
    print(f"  要改写的要点：{vague[0]} / {vague[1]}")

    print("\n[4] 打开简历教练会话 POST /agent/sessions")
    agent = api.call(
        "POST",
        "/agent/sessions",
        note="创建 agent 会话",
        body={"profile_id": profile_id, "role_id": "resume-coach"},
        dry={
            "id": "dry-agent",
            "deerflow_thread_id": "dry-thread",
            "role_id": "resume-coach",
            "status": "active",
            "profile_id": profile_id,
            "created_at": "now",
        },
    )
    agent_id = str(agent["id"])
    ids["agent_session_id"] = agent_id

    print("\n[5] 发第一条消息（SSE）")
    events = run_turn(
        api,
        agent_id,
        content=coach_request(*vague),
        note="发送改写请求",
        message_tag="ask",
        dry=_dry_turn_first,
    )
    print(f"  教练回复：{reply_text(events)[:300]}")

    if not confirm_ids(events):
        print("  没有确认卡，补一条明确要求提修改的消息")
        events = run_turn(
            api,
            agent_id,
            content=NUDGE_REQUEST,
            note="补发提修改请求",
            message_tag="nudge",
            dry=_dry_turn_second,
        )

    print("\n[6] 同意确认卡 POST /agent/sessions/{id}/confirm")
    approve_first_confirm(api, agent_id, events, ids)

    print("\n[7] 断言档案真的变了 GET /profiles/{id}")
    after = api.call("GET", f"/profiles/{profile_id}", note="读取改后的档案", dry=_dry_after_apply)
    version_after = int(after["version"])
    text_after = signature_of(after["payload"])
    ids["profile_version_after"] = version_after
    if version_after <= version_before:
        raise StepError(
            f"档案 version 没有增加：before={version_before} after={version_after}。\n"
            "    确认卡显示已 applied，但档案没写新版本 —— 这是真缺陷。"
        )
    if text_after == text_before:
        raise StepError(
            "version 增加了但 summary / experience 文字完全没变：\n"
            f"    before: {text_before[:600]}\n    after:  {text_after[:600]}"
        )
    print(f"  version {version_before} → {version_after}")
    changed = [
        line
        for line in text_after.split("\n")
        if line.strip() and line not in text_before.split("\n")
    ]
    print(f"  新增/改写的文字：{changed[:3]}")


# --------------------------------------------------------------------------- dry-run

def _dry_parsed() -> dict[str, Any]:
    """Canned profile: parsed, still a draft, one vague bullet like the real thing."""
    return {
        "id": "dry-profile",
        "status": "draft",
        "version": 1,
        "payload": {
            "summary": "6 年后端与数据平台经验。",
            "experiences": [
                {
                    "id": "exp-dry-1",
                    "company": "蓝鲸支付",
                    "title": "高级后端工程师",
                    "scope": None,
                    "highlights": [
                        "主导交易风控规则引擎重构，策略上线周期从 2 周缩短到 2 天",
                        "参与风控模型优化",
                    ],
                }
            ],
        },
        "sources": [{"id": "dry-source", "parse_status": "done", "parse_error": None}],
    }


def _dry_after_confirm() -> dict[str, Any]:
    profile = _dry_parsed()
    profile["status"] = "confirmed"
    profile["version"] = 2
    return profile


def _dry_after_apply() -> dict[str, Any]:
    profile = _dry_after_confirm()
    profile["version"] = 3
    profile["payload"]["experiences"][0]["highlights"][1] = (
        "把风控模型的离线特征评估改成每日增量跑，模型效果从人工抽查变成按召回率盯，"
        "异常识别的复核量下降一半"
    )
    return profile


def _dry_turn_first() -> list[dict[str, Any]]:
    return [
        {"type": "token", "content": "我把这条要点写具体了，请看确认卡。"},
        {"type": "tool_start", "name": "jc_profile_patch"},
        {
            "type": "confirm",
            "confirm_id": "cfm_dryrun_0001",
            "profile_id": "dry-profile",
            "patch": {"experiences[0].highlights[1]": "把风控模型……"},
            "preview": {"version_before": 2},
        },
        {"type": "done"},
    ]


def _dry_turn_second() -> list[dict[str, Any]]:
    return _dry_turn_first()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Simulate a real user through the JC resume coach end to end."
    )
    parser.add_argument(
        "--base-url",
        default=DEFAULT_BASE_URL,
        help=f"API 根路径（默认 {DEFAULT_BASE_URL}）",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="只打印将要发送的请求，用 canned 档案走完整流程，不发任何网络请求",
    )
    parser.add_argument(
        "--tag",
        default=datetime.now().strftime("%Y%m%d"),
        help="测试账号名里的日期戳（默认今天，YYYYMMDD）",
    )
    parser.add_argument(
        "--parse-timeout",
        type=float,
        default=420.0,
        help="等档案解析完成的最长秒数（默认 420）",
    )
    args = parser.parse_args()

    ids: dict[str, Any] = {"script": "e2e_resume_coach", "base_url": args.base_url}
    api = JcClient(args.base_url, dry_run=args.dry_run)
    try:
        run(api, args, ids)
        print("\nPASS: 简历教练端到端 —— 对话改档案后档案 version 与文字都变了")
        return 0
    except StepError as exc:
        print(f"\nFAIL: {exc}", file=sys.stderr)
        return 1
    finally:
        api.close()
        print(
            "\n本次创建的 id（清理：./scripts/jc-purge.py --i-know-which-db <db> 'jc-e2e-%'）"
        )
        print(json.dumps(ids, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    raise SystemExit(main())
