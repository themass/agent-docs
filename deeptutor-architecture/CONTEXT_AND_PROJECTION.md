# DeepTutor 上下文与三层投影导读

> **定位**：讲清 **UI 看到的、模型读到的、磁盘记的** 为何是三套东西。  
> **阅读时间**：~15 分钟  
> **循序渐进**：[DESIGN_THINKING_SERIES.md §5](./DESIGN_THINKING_SERIES.md#第-5-步三层投影--ui--模型--落库)  
> **深潜**：[PART1 §6](./ARCHITECTURE_PART1.md#第6章message-与-streamevent-三层投影) · [ENTITY §2–3](./ENTITY_AND_SEQUENCES.md)
> **源码基线**：DeepTutor `1284116f9`（v1.7.4-1，核查 2026-12-03）  

---

## 1. 一句话

DeepTutor 的一次 Turn = **执行时流（StreamEvent）** + **对话终稿（messages）** + **可回放轨迹（turn_events）**；发给 LLM 的 `messages[]` 是 **ContextBuilder 另算出来的第四层**，四者 **不同构**。

---

## 2. 为什么要分裂

| 消费者 | 需要什么 | 若强行合一的后果 |
|--------|----------|------------------|
| **Web UI** | 毫秒级 delta、阶段条、工具进度 | 用 messages 表会丢中间态 |
| **下一轮模型** | 干净、短、role 正确 | 塞入全轨迹会爆 token、污染推理 |
| **regenerate / 审计** | 完整 seq 链 | 只存终稿无法重放 |
| **产品分析** | cost、stage 耗时 | 终稿里没有 |

```mermaid
flowchart TB
    subgraph 一次Turn["一次 Turn 执行中"]
        CAP["Capability / AgentLoop"]
    end

    CAP --> P1["投影① StreamEvent<br/>内存 + 推送"]
    CAP --> P2["投影② turn_events<br/>SQLite 追加"]
    CAP --> P3["投影③ messages<br/>回合结束写入"]

    P1 --> UI["前端 subscribe"]
    P2 --> REG["regenerate 输入"]
    P3 --> CB["ContextBuilder"]

    CB --> P4["投影④ LLM messages[]<br/>system + 裁剪历史"]
    P4 --> LLM["采样"]
```

---

## 3. 四种投影对照

| 投影 | 粒度 | 典型内容 | 持久化 | 进下轮 LLM？ |
|------|------|----------|--------|--------------|
| **StreamEvent** | 事件级 | `CONTENT`、`TOOL_CALL`、`TOOL_RESULT`、`STAGE_*`、`WAIT_FOR_INPUT`（`StreamEventType` 全集见 ENTITY §2.3） | 经 runtime 转存 | 否 |
| **turn_events** | 同上 + `seq` | 与 StreamEvent 同构 JSON（`append_turn_events` 批量落盘） | `turn_events` 表 | 否（重放 / 审计用） |
| **messages** | 回合级 | user 问 + assistant **完整答案**（含工具调用前的讲解文本） | `messages` 表 | **是**（经 Builder） |
| **LLM input** | 请求级 | system 块 + 裁剪后 history + 附件文本 | 一般不单独存 | 当次采样 |

---

## 4. StreamEvent 生命周期

```mermaid
sequenceDiagram
    participant CAP as Capability
    participant BUS as StreamBus
    participant LC as TurnLifecycle<br/>（TRM 门面的一部分）
    participant UI as 客户端

    CAP->>BUS: STAGE_START { responding }
    BUS->>LC: 事件出 Bus
    LC->>LC: _publish_live_event → seq = next_seq++
    LC->>UI: subscriber queue 推送

    loop 流式正文
        CAP->>BUS: CONTENT { delta }
        BUS->>LC: 事件
        LC->>UI: 渲染 Markdown
    end

    CAP->>BUS: TOOL_CALL / TOOL_RESULT
    CAP->>BUS: STAGE_END
    CAP->>BUS: RESULT + DONE
    LC->>LC: _flush_buffered_events → append_turn_events
    LC->>LC: add_message(_assemble_persisted_answer)
```

**不变量**：`seq` 单调递增，**由 runtime 赋值**（`services/session/turns/lifecycle.py:700-715`），不在 StreamBus 里；断线后 `subscribe_turn(turn_id, after_seq=N)`（`:382`）先重放 DB `get_events`（或 coordinator journal）再挂 live 队列，只补缺口；turn 已无 live execution 时用 `_synthesize_done_event`/`_synthesize_error_event` 兜底，前端不会永远等终态。

---

## 5. messages 与 narration

> **这一节在 `541b7f4f1`（2026-09-11）之后语义反转过**：AgentLoop 里「有 tool call 的那一轮」写的文本**不再被丢弃**，它就是答案的一部分。判定标准从「是不是 finish 轮」换成「这条事件的 `call_kind` 是否属于答案类」。

| 类型 | 是否进 `messages` 正文 | 是否进 turn_events |
|------|---------------------|-------------------|
| finish 轮正文（`call_kind = agent_loop_round` / `llm_final_response`） | ✅ | ✅ |
| **narration 轮正文**（有 tool call 的轮，写「我打算做什么」） | ✅ **进**，按写入顺序拼进同一条答案 | ✅ |
| 轨迹类事件（`tool_planning`、`rag_retrieval`、`llm_reasoning`、`llm_summarization`、`viz_*`…） | ❌ 不进正文 | ✅ |
| 工具原始输出 | ❌ 不进正文（作为 `TOOL_RESULT` 事件存；模型侧从 `role=tool` 消息读） | ✅ |

过滤只有一处：`core/trace.py:17` 的 `ANSWER_BEARING_CALL_KINDS = {llm_final_response, agent_loop_round}`；前端 `web/lib/stream.ts:23` 镜像同一份，`tests/core/test_answer_call_kinds.py` 把两份钉在一起。落库时 `_assemble_persisted_answer()`（`services/session/_turn_runtime_shared.py:103-107`）按序拼接所有已发布片段 —— docstring 就是实现：「Replay all published answer text, including commentary before tool calls.」`call_role` 只标阶段（`narration` / `finish`），不管去留；`answer_visible` 恒 `True`，只为兼容保留。

**易错点也跟着换了**：以前是「UI 看到的长流 ≠ 下轮 history」；现在的风险是 **新增一类会写答案的 `call_kind` 却忘了同时改这两处** —— 症状是文字流式出现、刷新后从正文里消失，而 trace 里仍然看得见。

---

## 6. ContextBuilder 做了什么

```mermaid
flowchart LR
    MSG["messages 表"] --> CB["ContextBuilder.build"]
    MEM["memory_context"] --> CB
    PER["persona / skills_manifest"] --> CB
    ATT["附件 extracted_text"] --> CB
    CFG["llm_config · token 预算"] --> CB

    CB --> OUT["UnifiedContext.conversation_history<br/>+ memory_context 等"]
    OUT --> SYS["Capability 拼 system"]
    SYS --> LLM["本轮采样"]
```

| 步骤 | 设计意图 |
|------|----------|
| 拉取最近 N 轮 messages | 控制 token |
| 超限时 LLM 摘要 | 保留语义、丢字面 |
| 注入 L3 memory | 跨会话个性化 |
| 附件转文本 | 多模态统一进 user 侧 |

---

## 7. regenerate 如何用轨迹

```mermaid
sequenceDiagram
    participant UI as 用户点「重新生成」
    participant RP as TurnRequestPreparer
    participant ST as SessionStore
    participant TE as TurnEngine → ChatOrchestrator

    UI->>RP: regenerate_last_turn(session_id, overrides)
    RP->>ST: get_active_turn → 有活跃 turn 直接 regenerate_busy
    RP->>ST: get_last_message(role=user) + get_last_message()
    Note over RP: 默认用「当前会话 preferences」重建请求；<br/>overrides.replay_snapshot=true 时改用<br/>last_user.metadata.request_snapshot（失败重发）
    RP->>ST: 删除尾部 assistant 消息（原 user 行留在原地）
    RP->>TE: start_turn(persist_user_message=False, regenerate=True,<br/>regenerated_from_message_id, superseded_turn_id)
    TE-->>RP: 新 StreamEvent 链 → 新 assistant sibling
```

**要点（纠正旧说法）**：regenerate **不读 turn_events 的 seq 链**来重建上下文。它的输入是「最后一条 user 消息 + 会话 preferences（或该消息上保存的 `request_snapshot`）」，见 `services/session/turns/request_preparer.py:1014-1250`。turn_events 的用处是审计，以及**把这条答案本身重放出来**（`get_events` + `_assemble_persisted_answer` + `assistant_content_offset`），不是喂模型。

---

## 8. 与 Codex / Prime 对照

| | DeepTutor | Codex | Prime |
|--|-----------|-------|-------|
| 流式协议 | `StreamEvent` | `EventMsg` | Daemon v7 事件 |
| 模型历史 | `ContextBuilder` 产出 | `ContextManager.history` | `buildSessionContext()` |
| 审计轨迹 | `turn_events` | Rollout JSONL | Session JSONL 树 |
| UI≠模型 | ✅ 三层+Builder | ✅ EventMsg≠ResponseItem | ✅ Turn 事件≠持久化 Turn |

---

## 9. 心智模型（五句）

1. **StreamEvent 是给「看」的** — 实时、可订阅。  
2. **messages 是给「记对话」的** — 下轮默认输入源。  
3. **turn_events 是给「重放」的** — regenerate 与审计。  
4. **LLM input 是给「想」的** — Builder 裁剪后的第四层。  
5. **四层不同构是设计，不是 bug。**

---

## 相关文档

| 文档 | 内容 |
|------|------|
| [DESIGN_THINKING_SERIES.md](./DESIGN_THINKING_SERIES.md) | 总运行路径 |
| [CORE_RUNTIME_WALKTHROUGH.md](./CORE_RUNTIME_WALKTHROUGH.md) | CLI/WS 实例 |
| [PART1 §6、§9](./ARCHITECTURE_PART1.md) | 字段与实现深潜 |
