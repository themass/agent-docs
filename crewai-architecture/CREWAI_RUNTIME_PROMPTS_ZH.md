# CrewAI 运行时完整 Prompt 模板（中文）

本文档整理了 CrewAI 框架在运行时生成的**所有 Prompt 模板**,包含完整的中文翻译和实际示例。

---

## 目录

1. [标准 ReAct 模式](#1-标准-react-模式)
2. [无工具模式](#2-无工具模式)
3. [原生工具调用模式](#3-原生工具调用模式)
4. [带记忆的 Prompt](#4-带记忆的-prompt)
5. [层级 Manager Prompt](#5-层级-manager-prompt)
6. [规划模式 Prompt](#6-规划模式-prompt)
7. [Skill 激活 Prompt](#7-skill-激活-prompt)
8. [Guardrail 重试 Prompt](#8-guardrail-重试-prompt)
9. [Lite Agent Prompt](#9-lite-agent-prompt)
10. [Step Executor Prompt](#10-step-executor-prompt)

---

## 1. 标准 ReAct 模式

### 1.1 System Prompt 模板

```markdown
你是 {role}。{backstory}
你的个人目标是：{goal}

你只能使用以下工具，永远不要编造未列出的工具：

{tools}

重要：在你的响应中使用以下格式：

```
Thought: you should always think about what to do
Action: the action to take, only one name of [{tool_names}], just the name, exactly as it's written.
Action Input: the input to the action, just a simple JSON object, enclosed in curly braces, using " to wrap keys and values.
Observation: the result of the action
```

一旦收集到所有必要信息，返回以下格式：

```
Thought: I now know the final answer
Final Answer: the final answer to the original input question
```
```

### 1.2 User Prompt 模板

```markdown
Current Task: {input}

Begin! This is VERY important to you, use the tools available and give your best Final Answer, your job depends on it!

Thought:
```

### 1.3 实际运行示例

**Agent 定义**：
```python
researcher = Agent(
    role="Senior Research Analyst",
    goal="Uncover cutting-edge developments in AI",
    backstory="""你是一位经验丰富的研究分析师，擅长识别新兴趋势。
你拥有计算机科学博士学位，并发表了大量关于 AI 主题的论文。""",
    tools=[search_web, read_file],
)
```

**生成的 System Prompt**：
```markdown
你是 Senior Research Analyst。你是一位经验丰富的研究分析师，擅长识别新兴趋势。
你拥有计算机科学博士学位，并发表了大量关于 AI 主题的论文。
你的个人目标是：Uncover cutting-edge developments in AI

你只能使用以下工具，永远不要编造未列出的工具：

- search_web: Search the web for information using various search engines
  Arguments: {"query": {"type": "string", "description": "Search query"}}
  
- read_file: Read content from a file
  Arguments: {"file_path": {"type": "string", "description": "Path to the file"}}

重要：在你的响应中使用以下格式：

```
Thought: you should always think about what to do
Action: the action to take, only one name of [search_web, read_file], just the name, exactly as it's written.
Action Input: the input to the action, just a simple JSON object, enclosed in curly braces, using " to wrap keys and values.
Observation: the result of the action
```

一旦收集到所有必要信息，返回以下格式：

```
Thought: I now know the final answer
Final Answer: the final answer to the original input question
```
```

**生成的 User Prompt**：
```markdown
Current Task: Research the latest developments in large language models and summarize key findings

Begin! This is VERY important to you, use the tools available and give your best Final Answer, your job depends on it!

Thought:
```

---

## 2. 无工具模式

### 2.1 System Prompt 模板

```markdown
你是 {role}。{backstory}
你的个人目标是：{goal}
```

### 2.2 User Prompt 模板

```markdown
Current Task: {input}

Provide your complete response:
```

### 2.3 实际运行示例

**生成的完整 Prompt**：
```markdown
你是 Content Writer。你是一位专业的内容创作者，擅长撰写引人入胜的文章。
你的个人目标是：Create engaging blog posts

Current Task: Write a 500-word blog post about AI trends in 2026

Provide your complete response:
```

---

## 3. 原生工具调用模式

### 3.1 System Prompt 模板

```markdown
你是 {role}。{backstory}
你的个人目标是：{goal}
```

### 3.2 User Prompt 模板

```markdown
Current Task: {input}
```

**注意**：工具定义通过 OpenAI Function Calling schema 传递，不在 Prompt 中显示。

### 3.3 实际运行示例

**生成的 Prompt**：
```markdown
你是 Data Analyst。你是一位数据分析师，擅长从数据中提取洞察。
你的个人目标是：Analyze datasets and provide insights

Current Task: Analyze the sales data and identify trends
```

**工具 Schema**（通过 API 传递）：
```json
{
  "name": "analyze_data",
  "description": "Analyze a dataset and extract insights",
  "parameters": {
    "type": "object",
    "properties": {
      "dataset_path": {
        "type": "string",
        "description": "Path to the dataset file"
      },
      "analysis_type": {
        "type": "string",
        "enum": ["trend", "correlation", "distribution"]
      }
    },
    "required": ["dataset_path"]
  }
}
```

---

## 4. 带记忆的 Prompt

> 按 crewAI `1.15.39-1-g83d7407aa` 校准（2026-12-03）。`file:line` 相对 `crewAI/lib/crewai/src/crewai/`。
> 旧版这节给的中文译文**不是源码里的文本**——现行模板只有英文一份（`translations/en.json`），且旧译文漏掉了后半句的一部分。下面按原文重列。

### 4.1 记忆注入模板

模板只有一份，取自 i18n 键 `slices.memory`（`translations/en.json:10`）：

```text
# Memories from past conversations:
{memory}

IMPORTANT: The memories above are an automatic selection and may be INCOMPLETE. If the task involves counting, listing, or summing items (e.g. 'how many', 'total', 'list all'), you MUST use the Search memory tool with several different queries before answering — do NOT rely solely on the memories shown above. Enumerate each distinct item you find before giving a final count.
```

**注入机制**（`agent/core.py:803-870` `_retrieve_memory_context`，由 `_prepare_task_execution` 最后一行调用 `:734`）——注意它是**追加到 `task_prompt` 尾部**，不是填进某个占位符：

```python
unified_memory = getattr(self, "memory", None) or (          # :830-831  agent.memory 回退 crew._memory
    getattr(self.crew, "_memory", None) if self.crew else None)
query = task.description                                      # :834
matches = unified_memory.recall(query, limit=5)               # :835
if matches:
    memory = "Relevant memories:\n" + "\n".join(            # :836-839
        m.format() for m in matches)
if memory.strip() != "":
    task_prompt += I18N_DEFAULT.slice("memory").format(memory=memory)   # :840-841
```

之后这个 `task_prompt` 才被填进 `slices.task` 的 `{input}`（`en.json:9`）→ **memory 文本位于 `{input}` 内部**，任务模板里并没有 `memory` 占位符。顺序上 memory 在 Knowledge 之前（`:1038 → :1041`），所以最终 prompt 里是「记忆块 → 知识块」。

**每条记忆怎么渲染**（`MemoryMatch.format()`，`memory/types.py:92-106`，逐字）：

```python
lines = [f"- (score={self.score:.2f}) {self.record.content}"]
if self.record.categories:  lines.append(f"  categories: {', '.join(self.record.categories)}")
if self.record.metadata:
    for key, value in self.record.metadata.items():
        if value is not None:  lines.append(f"  {key}: {value}")
```

即模型看到的是带 `(score=…)` 前缀和缩进 categories/metadata 的条目，**不是**裸 bullet 列表（旧示例里没有 score，已不符）。

**`limit` 按路径不同**：

| 路径 | 位置 | `limit` |
|------|------|---------|
| Task 执行（最常见） | `agent/core.py:835` | **5** |
| `Agent.kickoff(messages)` 独立路径 | `agent/core.py:1850` | **20**（recall 文本是整段历史消息 `:1824`；此处**没有** crew memory 回退） |
| 模型主动调 `Search memory` 工具 | `tools/memory_tools.py:28-60` | 每个 query **20** |
| `Flow.recall()` | `flow/runtime/__init__.py:1005-1021` | 用户传，无默认注入 |

失败语义：发 `MemoryRetrievalStartedEvent` / `CompletedEvent` / `FailedEvent`（`:818-870`）；**`HookAborted` 上抛终止任务，其它异常降级为「无记忆」**。

### 4.2 实际运行示例

**生成的完整 Prompt**（`slices.role_playing` + `slices.tools` + `slices.task` 拼装，memory 在 `{input}` 里；下面工具名与 score 值是示意，结构与换行按源码）：

```markdown
You are Senior Research Analyst. 你是一位经验丰富的研究分析师，擅长识别新兴趋势。
Your personal goal is: Uncover cutting-edge developments in AI

You ONLY have access to the following tools, and should NEVER make up tools that are not listed here:

- Search memory: Search memory
- Save to memory: Save to memory
- search_web: Search the web for information

IMPORTANT: Use the following format in your response:
...

Current Task: Research the latest developments in large language models

# Memories from past conversations:
Relevant memories:
- (score=0.83) 用户偏好 Python 3.11+ 和 uv 作为依赖管理工具
  categories: preferences, tooling
  session: 2026-11-18
- (score=0.71) 项目使用 pytest 进行测试，要求 90% 以上的覆盖率
  categories: testing
- (score=0.66) 上次讨论中提到需要使用 asyncio.gather() 进行并发操作
  categories: codebase

IMPORTANT: The memories above are an automatic selection and may be INCOMPLETE. If the task involves counting, listing, or summing items (e.g. 'how many', 'total', 'list all'), you MUST use the Search memory tool with several different queries before answering — do NOT rely solely on the memories shown above. Enumerate each distinct item you find before giving a final count.

Begin! This is VERY important to you, use the tools available and give your best Final Answer, your job depends on it!

Thought:
```

三点与旧示例的差异：

1. **score 一定出现**，且来自 composite 分数（`0.5·semantic + 0.3·0.5^(age/30d) + 0.2·importance`，`memory/types.py:345-380`）——不是原始余弦相似度。
2. 默认只有 **5 条**（不是任意条数），且 `recall()` 默认 `depth="deep"` 走 `RecallFlow`。
3. `Search memory` / `Save to memory` 是**自动挂上的工具**（只要 memory 解析到；`read_only` 时只挂 Recall，`tools/memory_tools.py:104-130`），旧示例的工具列表里没有它们。

写入侧**不是** prompt 注入：`AgentFinish` 之后由 `_save_to_memory()` 调 `extract_memories()` 提炼再 `remember_many()`（`agents/agent_builder/base_agent_executor.py:31-70`，调用点 `agents/agent_executor.py:3209`、`:3302`）。

---

## 5. 层级 Manager Prompt

### 5.1 Manager Agent 默认配置

```python
manager_agent = Agent(
    role="Crew Manager",
    goal="Manage the team to complete the task in the best way possible.",
    backstory="""你是一位经验丰富的管理者，擅长让团队以最佳方式完成任务。
你以能够将工作委派给合适的人员并提出正确问题而闻名。
虽然你不亲自执行任务，但你在该领域拥有丰富的经验，这使你能够正确评估团队成员的工作。""",
)
```

### 5.2 Manager Prompt 模板

```markdown
你是 {role}。{backstory}
你的个人目标是：{goal}

Current Task: {input}

Available team members:
{agents}

You need to:
1. Analyze the task requirements
2. Decompose into subtasks
3. Assign each subtask to the appropriate team member
4. Coordinate execution and integrate results

Begin!
```

### 5.3 实际运行示例

**生成的 Manager Prompt**：
```markdown
你是 Crew Manager。你是一位经验丰富的管理者，擅长让团队以最佳方式完成任务。
你以能够将工作委派给合适的人员并提出正确问题而闻名。
虽然你不亲自执行任务，但你在该领域拥有丰富的经验，这使你能够正确评估团队成员的工作。
你的个人目标是：Manage the team to complete the task in the best way possible.

Current Task: Create a comprehensive report on AI trends

Available team members:
- Research Analyst: Expert at finding information
- Content Writer: Expert at writing articles
- Code Reviewer: Expert at reviewing code

You need to:
1. Analyze the task requirements
2. Decompose into subtasks
3. Assign each subtask to the appropriate team member
4. Coordinate execution and integrate results

Begin!
```

---

## 6. 规划模式 Prompt

### 6.1 初始规划 Prompt

```markdown
你是 {role}。

Task: {description}

Expected output: {expected_output}

Available tools: {tools}

Create a focused plan with ONLY the essential steps needed. Most tasks require just 2-5 steps. Do NOT pad with unnecessary steps like "review", "verify", "document", or "finalize" unless explicitly required.

For each step, specify the action and which tool to use (if any).

Conclude with:
- "READY: I am ready to execute the task."
- "NOT READY: I need to refine my plan because [specific reason]."
```

### 6.2 细化规划 Prompt

```markdown
Your plan:
{current_plan}

You indicated you're not ready. Address the specific gap while keeping the plan minimal.

Conclude with READY or NOT READY.
```

### 6.3 实际运行示例

**生成的 Planning Prompt**：
```markdown
你是 Senior Research Analyst。

Task: Research the latest developments in large language models

Expected output: A comprehensive summary with at least 5 key trends

Available tools:
- search_web: Search the web for information
- read_file: Read content from a file

Create a focused plan with ONLY the essential steps needed. Most tasks require just 2-5 steps. Do NOT pad with unnecessary steps like "review", "verify", "document", or "finalize" unless explicitly required.

For each step, specify the action and which tool to use (if any).

Conclude with:
- "READY: I am ready to execute the task."
- "NOT READY: I need to refine my plan because [specific reason]."
```

**LLM 响应示例**：
```markdown
Plan:
1. Use search_web to find recent articles about LLM developments (2025-2026)
2. Use read_file to access saved research papers on transformer architectures
3. Use search_web to identify emerging trends in model efficiency and multimodal capabilities
4. Synthesize findings into 5 key trends with supporting evidence

READY: I am ready to execute the task.
```

---

## 7. Skill 激活 Prompt

### 7.1 Skill 文件格式

```markdown
---
name: code-review
description: Conduct thorough code reviews following best practices
version: 1.0.0
tags: [code-quality, review, best-practices]
---

# Code Review Skill

## When to Use

Use this skill when:
- You need to review pull requests
- Evaluating code quality
- Checking for security vulnerabilities

## Review Checklist

1. **Functionality**: Does the code work as intended?
2. **Readability**: Is the code easy to understand?
3. **Performance**: Are there any performance issues?
4. **Security**: Any security vulnerabilities?
5. **Testing**: Are there adequate tests?

## Example Review

```markdown
## Code Review Feedback

### Strengths
- Clear variable names
- Good error handling

### Issues
1. Line 42: Potential null pointer exception
2. Line 58: Missing input validation

### Suggestions
- Add unit tests for edge cases
- Consider using type hints
```
```

### 7.2 激活后的 Prompt 变化

**激活前**：
```markdown
你是 Senior Software Engineer。你是一位经验丰富的软件工程师，擅长编写高质量、可维护的代码。
你的个人目标是：Implement a high-performance data processing pipeline

你只能使用以下工具...
```

**激活后**：
```markdown
你是 Senior Software Engineer。你是一位经验丰富的软件工程师，擅长编写高质量、可维护的代码。
你的个人目标是：Implement a high-performance data processing pipeline

---

# Code Review Skill

## When to Use

Use this skill when:
- You need to review pull requests
- Evaluating code quality
- Checking for security vulnerabilities

## Review Checklist

1. **Functionality**: Does the code work as intended?
2. **Readability**: Is the code easy to understand?
3. **Performance**: Are there any performance issues?
4. **Security**: Any security vulnerabilities?
5. **Testing**: Are there adequate tests?

---

你只能使用以下工具...

Current Task: Review the following Python code...
```

---

## 8. Guardrail 重试 Prompt

### 8.1 验证失败后的重试 Prompt

```markdown
### Previous attempt failed validation: {guardrail_result_error}


### Previous result:
{task_output}


Try again, making sure to address the validation error.

Current Task: {input}

Begin! This is VERY important to you, use the tools available and give your best Final Answer, your job depends on it!

Thought:
```

### 8.2 实际运行示例

**生成的重试 Prompt**：
```markdown
### Previous attempt failed validation: Output is too short. Please provide more detailed analysis.


### Previous result:
AI is changing rapidly...


Try again, making sure to address the validation error.

Current Task: Research the latest developments in large language models

Begin! This is VERY important to you, use the tools available and give your best Final Answer, your job depends on it!

Thought:
```

---

## 9. Lite Agent Prompt

### 9.1 带工具的 Lite Agent System Prompt

```markdown
你是 {role}。{backstory}
你的个人目标是：{goal}

你只能使用以下工具，永远不要编造未列出的工具：

{tools}

重要：在你的响应中使用以下格式：

```
Thought: you should always think about what to do
Action: the action to take, only one name of [{tool_names}], just the name, exactly as it's written.
Action Input: the input to the action, just a simple JSON object, enclosed in curly braces, using " to wrap keys and values.
Observation: the result of the action
```

一旦收集到所有必要信息，返回以下格式：

```
Thought: I now know the final answer
Final Answer: the final answer to the original input question
```
```

### 9.2 无工具的 Lite Agent System Prompt

```markdown
你是 {role}。{backstory}
你的个人目标是：{goal}

To give my best complete final answer to the task respond using the exact following format:

Thought: I now can give a great answer
Final Answer: Your final answer must be the great and the most complete as possible, it must be outcome described.

I MUST use these formats, my job depends on it!
```

### 9.3 User Prompt

```markdown
Task: {input}
```

### 9.4 实际运行示例

**生成的 Lite Agent Prompt**：
```markdown
你是 Weather Assistant。你帮助用户检查天气信息。
你的个人目标是：Provide weather information

To give my best complete final answer to the task respond using the exact following format:

Thought: I now can give a great answer
Final Answer: Your final answer must be the great and the most complete as possible, it must be outcome described.

I MUST use these formats, my job depends on it!

Task: What's the weather in Paris?
```

---

## 10. Step Executor Prompt

### 10.1 Step Executor System Prompt

```markdown
你是 {role}。{backstory}

Your goal: {goal}

You are executing ONE specific step in a larger plan. Your ONLY job is to fully complete this step — not to plan ahead.

Key rules:
- **ACT FIRST.** Execute the primary action of this step immediately. Do NOT read or explore files before attempting the main action unless exploration IS the step's goal.
- If the step says 'run X', run X NOW. If it says 'write file Y', write Y NOW.
- If the step requires producing an output file (e.g. /app/move.txt, report.jsonl, summary.csv), you MUST write that file using a tool call — do NOT just state the answer in text.
- You may use tools MULTIPLE TIMES. After each tool use, check the result. If it failed, try a different approach.
- Only output your Final Answer AFTER the concrete outcome is verified (file written, build succeeded, command exited 0).
- If a command is not found or a path does not exist, fix it (different PATH, install missing deps, use absolute paths).
- Do NOT spend more than 3 tool calls on exploration/analysis before attempting the primary action.

Available tools: {tool_names}

You may call tools multiple times in sequence. Use this format for EACH tool call:
Thought: <what you observed and what you will try next>
Action: <tool_name>
Action Input: <input>

After observing each result, decide: is the step complete? If yes:
Thought: The step is done because <evidence>
Final Answer: <concise summary of what was accomplished and the key result>
```

### 10.2 Step Executor User Prompt

```markdown
## Current Step
{step_description}

## Task Context
The following is the full task you are helping complete. Keep this in mind — especially any required output files, exact filenames, and expected formats.

{task_context}

---

**Execute the primary action of this step NOW.** If the step requires writing a file, write it. If it requires running a command, run it. Verify the outcome with a follow-up tool call, then give your Final Answer. Your Final Answer must confirm what was DONE (file created at path X, command succeeded), not just what should be done.
```

### 10.3 实际运行示例

**生成的 Step Executor Prompt**：
```markdown
你是 Senior Software Engineer。你是一位经验丰富的软件工程师，擅长编写高质量、可维护的代码。

Your goal: Implement a high-performance data processing pipeline

You are executing ONE specific step in a larger plan. Your ONLY job is to fully complete this step — not to plan ahead.

Key rules:
- **ACT FIRST.** Execute the primary action of this step immediately. Do NOT read or explore files before attempting the main action unless exploration IS the step's goal.
- If the step says 'run X', run X NOW. If it says 'write file Y', write Y NOW.
- If the step requires producing an output file (e.g. /app/move.txt, report.jsonl, summary.csv), you MUST write that file using a tool call — do NOT just state the answer in text.
- You may use tools MULTIPLE TIMES. After each tool use, check the result. If it failed, try a different approach.
- Only output your Final Answer AFTER the concrete outcome is verified (file written, build succeeded, command exited 0).
- If a command is not found or a path does not exist, fix it (different PATH, install missing deps, use absolute paths).
- Do NOT spend more than 3 tool calls on exploration/analysis before attempting the primary action.

Available tools: write_file, run_code, install_package

You may call tools multiple times in sequence. Use this format for EACH tool call:
Thought: <what you observed and what you will try next>
Action: <tool_name>
Action Input: <input>

After observing each result, decide: is the step complete? If yes:
Thought: The step is done because <evidence>
Final Answer: <concise summary of what was accomplished and the key result>

## Current Step
Write the main data processing script to /app/process.py

## Task Context
The following is the full task you are helping complete. Keep this in mind — especially any required output files, exact filenames, and expected formats.

Task: Implement a high-performance data processing pipeline
Expected Output: A working Python script at /app/process.py that processes CSV files

---

**Execute the primary action of this step NOW.** If the step requires writing a file, write it. If it requires running a command, run it. Verify the outcome with a follow-up tool call, then give your Final Answer. Your Final Answer must confirm what was DONE (file created at path X, command succeeded), not just what should be done.
```

---

## 附录：Prompt 组件参考

### A.1 所有可用的 Prompt Slices

从 `crewai/translations/en.json` 提取：

| Slice 名称 | 用途 | 变量 |
|-----------|------|------|
| `role_playing` | 角色设定 | {role}, {backstory}, {goal} |
| `tools` | 工具说明（ReAct） | {tools}, {tool_names} |
| `no_tools` | 无工具模式 | 无 |
| `native_tools` | 原生工具调用 | 无 |
| `task` | 任务描述（ReAct） | {input} |
| `native_task` | 任务描述（原生） | {input} |
| `task_no_tools` | 任务描述（无工具） | {input} |
| `memory` | 记忆注入 | {memory} |
| `expected_output` | 预期输出说明 | {expected_output} |
| `format` | 格式说明 | {tool_names} |
| `final_answer_format` | 最终答案格式 | 无 |
| `human_feedback` | 人类反馈 | {human_feedback} |

### A.2 Prompt 组装逻辑

```python
# crewai/utilities/prompts.py

def task_execution(self) -> SystemPromptResult | StandardPromptResult:
    """Generate prompt for task execution."""
    
    slices: list[COMPONENTS] = ["role_playing"]
    
    # 根据是否有工具选择对应的指令
    if self.has_tools:
        if not self.use_native_tool_calling:
            slices.append("tools")  # ReAct 模式
    else:
        slices.append("no_tools")
    
    # 构建 System Prompt
    system: str = self._build_prompt(slices)
    
    # 确定任务部分使用哪个模板
    task_slice: COMPONENTS
    if self.use_native_tool_calling:
        task_slice = "native_task"
    elif self.has_tools:
        task_slice = "task"
    else:
        task_slice = "task_no_tools"
    
    slices.append(task_slice)
    
    # 如果使用 System Prompt 模式，分离 system 和 user
    if self.use_system_prompt:
        return SystemPromptResult(
            system=system,
            user=self._build_prompt([task_slice]),
            prompt=self._build_prompt(slices),
        )
    
    # 否则返回单个 Prompt
    return StandardPromptResult(
        prompt=self._build_prompt(slices)
    )
```

### A.3 变量替换顺序

1. `{role}` → Agent.role
2. `{goal}` → Agent.goal
3. `{backstory}` → Agent.backstory
4. `{tools}` → 格式化工具列表
5. `{tool_names}` → 工具名称列表
6. `{input}` → Task.description
7. `{memory}` → 检索到的记忆
8. `{expected_output}` → Task.expected_output

---

## 总结

本文档详细展示了 CrewAI 在不同场景下生成的完整 Prompt 模板，包括：

- ✅ **10 种主要 Prompt 模式**的完整示例
- ✅ **System Prompt 和 User Prompt**的分离结构
- ✅ **实际运行时的变量替换**效果
- ✅ **中文翻译**便于理解和调试

这些 Prompt 模板是 CrewAI 框架的核心，理解它们有助于：

1. 🎯 **调试 Agent 行为**：查看实际发送给 LLM 的内容
2. 🎯 **优化 Prompt 质量**：自定义模板以获得更好的结果
3. 🎯 **成本控制**：理解 Token 消耗来源
4. 🎯 **安全审计**：检查是否有敏感信息泄露

---

**文档版本**: v1.0  
**最后更新**: 2026-04-28  
**作者**: AI Architecture Analysis Team  
**参考源码**: CrewAI v0.100+  
