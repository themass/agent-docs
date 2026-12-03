# DeepTutor 核心运行时走查

> **配套**: [DESIGN_THINKING_SERIES.md](./DESIGN_THINKING_SERIES.md) · [CONTEXT_AND_PROJECTION.md](./CONTEXT_AND_PROJECTION.md)  
> **深潜**: [PART1 §1.2](./ARCHITECTURE_PART1.md#12-分层架构) · [ENTITY_AND_SEQUENCES](./ENTITY_AND_SEQUENCES.md)
> **源码基线**：DeepTutor `1284116f9`（v1.7.4-1，核查 2026-12-03）  

---

## 场景 A：CLI 冷启动 — 第一次 `deeptutor chat`

### A.1 用户操作

```bash
pip install deeptutor
deeptutor chat
# 输入：解释一下傅里叶变换
```

### A.2 时序

```mermaid
sequenceDiagram
    participant U as User
    participant CLI as deeptutor_cli
    participant APP as DeepTutorApp.start_turn<br/>app/service.py:113
    participant RT as TurnRuntimeManager<br/>（六服务门面）
    participant TE as TurnEngine
    participant OR as ChatOrchestrator
    participant CAP as ChatCapability
    participant PL as AgenticLoopPipeline
    participant AL as AgentLoop
    participant LLM as services/llm
    participant ST as SessionStore

    CLI->>APP: run_turn_and_render → start_turn(TurnRequest)
    APP->>RT: runtime.start_turn(payload)
    RT->>ST: ensure_session + begin_turn + acquire_turn lease
    RT->>TE: execute(UnifiedContext)（turns/executor.py:1122）
    TE->>OR: handle(context)
    OR->>CAP: run(ctx, StreamBus)
    CAP->>PL: pipeline 组装 tools + prompt
    PL->>AL: run()
    AL->>LLM: stream(messages, tools)
    LLM-->>AL: content chunks
    AL-->>OR: StreamEvent CONTENT*
    alt 无 tool call
        AL->>AL: finish round
    end
    AL->>OR: emit_capability_result（RESULT）
    OR-->>RT: DONE
    RT->>ST: add_message(user + 完整 assistant 答案)
    RT->>ST: transition_turn(completed)
    RT-->>CLI: 事件流（NDJSON 或 rich）
```

> CLI 也走 TurnRuntime：`deeptutor chat` / `deeptutor run <cap>` 都经 `run_turn_and_render`（`deeptutor_cli/common.py:129`）→ `DeepTutorApp.start_turn`。旧文档「CLI 直调 Orchestrator」不再成立（Orchestrator 只在 `runtime/turn_engine.py:22-28` 被惰性构造）。

### A.3 UnifiedContext 实例

```python
UnifiedContext(
    session_id="unified_01J...",
    user_message="解释一下傅里叶变换",
    conversation_history=[],
    active_capability=None,  # → chat
    enabled_tools=None,      # 未指定 toggles
    knowledge_bases=[],
    language="zh",
    runtime=TurnRuntimeContext(turn_id="turn_01J...", workspace=WorkspaceRuntimeContext(...)),
    extension_state={},
)
```

### A.4 StreamEvent 序列（典型无工具）

```
SESSION { session_id, turn_id }
STAGE_START { stage: "responding", source: "chat" }
CONTENT { ... }              # 流式
RESULT { response, cost_summary }
STAGE_END
DONE
```

### A.5 LLM messages（简化）

```json
[
  {
    "role": "system",
    "content": "<general>...</general><memory>...</memory><tools>...</tools>..."
  },
  {
    "role": "user",
    "content": "解释一下傅里叶变换"
  }
]
```

---

## 场景 B：同 Session 第二次提问

### B.1 用户操作

```
那它和拉普拉斯变换有什么区别？
```

### B.2 差异点

| 步骤 | 第一次 | 第二次 |
|------|--------|--------|
| session_id | 新建 | **复用** |
| conversation_history | `[]` | **从 SessionStore 加载** |
| context_builder | 无裁剪 | 可能 **摘要中间历史** |
| memory_context | 可能空 | 可能含 **L2 快照**（若 consolidator 跑过） |

### B.3 context_builder 裁剪逻辑

`get_messages_for_context(session_id)` → token 总和超限时：

1. 保留 system 侧注入（在 pipeline 内单独算）
2. 保留最近 N 条消息
3. 可选：对更早消息调用 summarizer → 插入一条 `role: system` 摘要

与 Codex `CompactionSummary` **类似目标、不同实现**（无独立 Condensation 事件类型）。

---

## 场景 C：WebSocket 提问 + 断线重连

### C.1 客户端消息

```json
{
  "type": "start_turn",
  "protocol_version": "2.0",
  "session_id": "unified_01J...",
  "content": "画一个正弦函数的图",
  "capability": "visualize",
  "config": { "render_mode": "svg" }
}
```

字段名是 `content`（不是 `message`），且 **每条命令都必须带 `protocol_version: "2.0"`**（`api/contracts/turn_protocol.py:12`；`unified_ws.py:195` 校验）。

### C.2 服务端

1. `begin_turn(...)` + `coordinator.acquire_turn(...)`（租约，带 fencing token）
2. `TurnEngine.execute` → `ChatOrchestrator.handle` → `VisualizeCapability.run`（`agents/visualize/capability.py:89`；该类经 manifest `visualize.json` 注册，不在 `capabilities/` 下）
3. 每个 `StreamEvent` 经 `TurnLifecycle._publish_live_event`（seq 在此赋值）→ 批量 `append_turn_events`
4. visualize 会把本轮内建工具面收窄到 `_VISUALIZE_SAFE_BUILTINS`（`capability.py:77-86`：`rag / kb_files / read_source / read_memory / list_notebook / read_skill / web_fetch / ask_user`），**不放** `exec / write_memory / write_note / cron / github / load_tools`

### C.3 重连

```json
{ "type": "subscribe_turn", "turn_id": "turn_01J...", "after_seq": 42 }
```

服务端 `subscribe_turn(turn_id, after_seq=42)`（`turns/lifecycle.py:382`）从 `turn_events` 重放 `seq > 42`（`get_events`），或从 coordinator journal 读；随后挂 live 队列。若该 turn 已无 live execution，用 `_synthesize_done_event` 补一个终态，前端不会空等。

### C.4 ask_user 暂停

1. `AgentLoop` 调用 `ask_user` tool
2. `StreamEventType.WAIT_FOR_INPUT`
3. 客户端 `submit_user_reply` 或 `user_input`
4. **同一 turn_id** 上循环 resume（非新 turn）

---

## 场景 D：`/regenerate` 或 WS `regenerate`

### D.1 触发

CLI REPL：`/regenerate`  
WS：`{ "type": "regenerate", "session_id": "..." }`

### D.2 步骤

```mermaid
flowchart TD
    A["取最后一条 user message"] --> B{"有活跃 turn?"}
    B -->|是| ERR["regenerate_busy"]
    B -->|否| C["删除尾部 assistant message"]
    C --> D["新 turn_id"]
    D --> E["用存活的 capability/tools/KB 重跑"]
```

### D.3 overrides 示例

```json
{
  "type": "regenerate",
  "session_id": "unified_01J...",
  "overrides": {
    "capability": "deep_solve",
    "tools": ["rag", "web_search"],
    "knowledge_bases": ["math-kb"]
  }
}
```

---

## 场景 E：切换 Capability — `deep_research`

### E.1 CLI

```bash
deeptutor run deep_research "2024 年 RLHF 综述" \
  -t web_search -t paper_search
```

### E.2 与 chat 的路径差异

```mermaid
flowchart LR
    OR[ChatOrchestrator] --> DR["DeepResearchCapability<br/>agents/research/capability.py<br/>（manifest research.json）"]
    DR --> P1["stage rephrasing<br/>_PROTOCOL_REPHRASE"]
    P1 --> P2["stage decomposing<br/>_PROTOCOL_DECOMPOSE"]
    P2 --> P3["stage researching<br/>动态队列，每 block 一个<br/>run_agentic_loop(THINK/TOOL/FINISH)"]
    P3 --> P4["stage reporting<br/>OUTLINE / INTRO / SECTION / CONCLUSION 各自协议"]
    P4 --> R["emit_capability_result<br/>（pipeline.py:720）"]
```

- **不**实例化 `AgentLoop`；用 `run_agentic_loop` + 十来个 `LabelProtocol`（`agents/research/pipeline.py:154-223`）
- 各 stage **不是** 各自 `BaseAgent` —— 是同一 loop 的不同协议 + 不同 stage 包装（`stream.stage(...)` `:589/:649`）
- `StreamEvent.STAGE_START/END` 标记阶段边界；manifest 声明的 stages 就是 `rephrasing / decomposing / researching / reporting`
- 最终 `RESULT` 常为长报告 Markdown

### E.3 enabled_tools

`-t` 映射到 `UnifiedContext.enabled_tools`；research pipeline 内部再过滤可用工具。

---

## 场景 F：带 RAG + tool 的 chat 一轮

### F.1 用户

已选 KB `physics`，问：「根据课本解释麦克斯韦方程组」

### F.2 循环展开

```
Round 1:
  LLM → tool_call: rag(query="麦克斯韦方程组")
  dispatch → chunks
  messages += assistant(tool_calls) + tool(results)

Round 1 的 commentary 文本（「我先查你的课本」）也进答案，位置在工具卡之前
Round 2:
  LLM → content: "根据教材，麦克斯韦方程组..."
  finish → emit_capability_result
  stream.sources([{title, url, snippet}, ...])
```

### F.3 metadata

`emit_capability_result`（`agents/_shared/capability_result.py:21`；不是 `capabilities/_shared.py`，该文件从未存在）原地把用量并进 payload：`usage.summary()` → `metadata.cost_summary`，`services/llm/metrics.current_usage` 采集器 → `metadata.usage_summary`（Web 页脚读后者，CLI/SDK 仍读 cost_summary）。chat loop 侧的 payload 字段实测见 `agents/loop/agent_loop.py:282-305`：`response / completed / engine / scheduler / rounds / settlement_rounds / tool_steps`（`DEEPTUTOR_CHAT_ENGINE=typescript-native` 时另有 `execution_runtime`）。

```json
{
  "response": "...",
  "completed": true,
  "engine": "agent_loop",
  "rounds": 2,
  "tool_steps": 1,
  "metadata": {
    "context_budget": {
      "window": 128000,
      "used": 18500,
      "segments": { "system_prompt": 4200, "history": 12000, ... }
    }
  }
}
```

---

## 场景 G：Memory 写入后下一问

1. 用户通过 UI Memory 页或 `write_memory` tool 更新偏好
2. `consolidator` 将 L1 trace 合并进 L2 `PROFILE.md`
3. 下一 turn `read_memory` 或自动 `memory_context` 注入 system
4. 模型回答体现「用户偏好」（如偏好英文术语）

---

## 调试清单

| 现象 | 检查 |
|------|------|
| 工具未出现 | `compose_enabled_tools`（`agents/_shared/tool_composition.py:192`）+ `ToolMountFlags`（`:163`）+ 该工具是否在某 manifest 的 `tools` 段里；partner turn 还要看 `builtin_whitelist` 与 `suppressed` |
| capability 未出现 / 报 Unknown capability | manifest 是否存在且 `contribution_enabled()` 为真；`modules/catalog.py` 的依赖校验是否把它挡掉。Orchestrator 对未知 capability **不抛异常**，而是在 bus 上 `ERROR` + `DONE`（`runtime/orchestrator.py:115-133`） |
| WS 无事件 | `turn_events` 表 seq；`subscribe_turn` 的 after_seq；多进程时 coordinator journal 是否可用 |
| regenerate 失败 | `get_active_turn` → `regenerate_busy`；无 user 行 → `nothing_to_regenerate`（`turns/request_preparer.py:1033-1045`） |
| 答案刷新后少了一段 / 流式看到但正文没有 | 该事件的 `call_kind` 是否在 `ANSWER_BEARING_CALL_KINDS`（`core/trace.py:17`）里，且 `web/lib/stream.ts:23` 是否同步 |
| 两个进程/标签页同时跑同一 session | `ActiveTurnConflict`（`acquire_turn` 拿不到租约）；`check_active_turn` 看 owner_id |
| 上下文爆炸 | `context_builder` 摘要日志；`build_context_budget`（`agents/loop/context_budget.py:145`）读数；loop 内 `_guard_context_window` |

> 旧行「legacy JSON vs SQLite store 是否混用」已删：legacy `SessionManager`（JSON）不存在了，现行只有 `SQLiteSessionStore` / `PocketBaseSessionStore` / `SessionStoreProtocol`。

---

**返回**: [ARCHITECTURE.md](./ARCHITECTURE.md)
