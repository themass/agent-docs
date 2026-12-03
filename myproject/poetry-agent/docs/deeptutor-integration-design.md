# DeepTutor 接入设计：把已审图谱导出为 DeepTutor 知识库

- 立文日期：2026-12-04。
- 本文是**调研与设计**，不含实现；未运行 DeepTutor 的任何安装、服务或索引命令，未执行任何 SQL。
- DeepTutor 源码基线：本地 checkout `/Users/gqli/work/xuexi/DeepTutor`，commit `1284116f9`（v1.7.4-1）——与 docs 仓 [deeptutor-architecture/README.md](../../../../deeptutor-architecture/README.md) 的核对基线一致。
- 我们侧基线：`testserverV/vvv-poetry` 的 V001–V106 迁移文件与 `PoetrySql.java`/`Vocabulary.java`/`PublicationGate.java`（均为文件静态读取）。

---

## 1. 结论

1. **接入本身成立**：DeepTutor 的知识库就是「一个目录 + 一个索引」，接受纯文本/Markdown/JSON 文件（`deeptutor/utils/file_types.py` 的 TEXT_EXTENSIONS），我们的导出脚本把它们写成 Markdown 即可入库；不需要也不应该改 DeepTutor 任何一行代码。
2. **「只能引用我们审过的证据」这句话在 DeepTutor 里做不到硬约束**。它的 grounding 是「检索命中 → 片段拼进 tool result → prompt 要求引用」（`tools/builtin/__init__.py:246` RAGTool、`agents/loop/prompt_blocks.py:37` knowledge_base_note），chat 回路里**没有任何代码**校验生成句是否出自命中片段。代码级引用校验只有两处、都不在 chat：deep_research 报告层删除引用了不存在 id 的 `[CIT-…]` 标记（`agents/research/pipeline.py:1492–1519`），audio_overview 对超集 id 直接 raise（`capabilities/audio_overview/pipeline.py:199–218`）——两处都只校验 **id 存在性**，不校验内容对应。
3. 因此正确的分工是：**DeepTutor 提供检索与讲解，可核查性由我们侧的导出格式与校验层保证**。具体三招：
   - 导出时把 `claim_id / source_id / locator / evidence_excerpt` **逐字写进正文本身**（DeepTutor 的 chunk 元数据只带文件路径，不带自定义字段，见缺口 G1）；
   - 在我们的适配器里做**答案后校验**（引用 id 必须在导出清单里；引号内文字必须能在对应 chunk 里逐字找回——机制与我们自己 `vvv-poetry` 发布闸门同源，不是 DeepTutor 的能力）；
   - 对越界问题（图谱外内容）用**离线评测集**测拒绝率，而不是相信 prompt。
4. **先喂编辑部，先别喂学生**。两个理由：
   - 图谱现状是「**155 枚来源全部 PENDING**」（grep 全部迁移的 `AS verification_status`），按我们自己的发布闸门（`PoetrySql.java` PUBLIC_CLAIM：FACT/INTERPRETATION 必须至少一条 VERIFIED 来源的引文），**今天没有任何一条 claim 是"已发布可背书"状态**。给它套上「只能引用审过的」的招牌前，账要先对上；
   - `poetry_background.body_text` 是给编辑看的**判例账本语言**（「校记不入卷路判例第一枚」「零重开断言」），不是给学生听的讲解。学生面已经有自己的内容通道（bundle 的 `basis {claim_id, source_id, locator}`、`rewrites/` 的背景改写），学生 agent 的设计原则是「权限靠读得到什么，不靠被要求不说什么」（student-app/design/agent-design.md §1.3）——这条不需要也不应该换成 DeepTutor。
5. 建议的落点（MVP，见 §6）：**编辑部侧的"证据问答 tutor"**——编辑/审核人问「《常娥》的世界层凭什么」「这条断言哪面出处」，DeepTutor 挂我们的 KB 检索作答；我们侧做导出器 + 引用后校验 + 评测集。学生面维持现有脚本优先架构不动。

---

## 2. DeepTutor 的知识库摄入与引用机制（源码事实）

以下全部来自对 `1284116f9` 的直接阅读；file:line 可点验。

### 2.1 知识库存放格式

`data/knowledge_bases/<kb_name>/`（空 checkout 里该目录为空）：

```
data/knowledge_bases/<kb_name>/
    raw/                 # 原始文件，逐字节保留（knowledge/manager.py:1337）
    version-1/           # LlamaIndex 存储文件直接放这里
        docstore.json
        index_store.json
        default__vector_store.json
        meta.json        # {"version","signature","model",…}（embedding 签名）
    metadata.json        # KB 登记信息
```

（`services/rag/index_versioning.py` 模块 docstring；旧布局仍可读，新写入一律走 flat `version-N`。）

- 每个 embedding 配置一个签名，索引按签名分版本；换 embedding 模型必须重建索引（llamaindex pipeline 在找不到匹配签名时直接返回 `needs_reindex: true`，`pipelines/llamaindex/pipeline.py:324` 段内）。
- 除普通「索引型」KB 外还有一族「连接型」KB（`knowledge/kb_types.py`）：`linked`（挂载**别处已建好的** LlamaIndex/GraphRAG/LightRAG 索引目录，不拷贝不重建）、`obsidian`/`subagent`/`lightrag_server`/`ima`/`weknora`/`kiwix` 等外部指针。`linked` 对我们有用（见 §5 补法 F4），其余无关。

### 2.2 接受什么输入

`utils/file_types.py` FileTypeRouter 按扩展名分流：

| 分流 | 扩展名（节选） | 处理 |
|---|---|---|
| 文本直读 | `.txt .md .markdown .json .jsonc .json5 .yaml .csv .tsv …` | 直接读为文本 |
| 解析器 | `.pdf .docx .xlsx .pptx .epub` | services/parsing 抽文本 |
| 图像 | 图片 | 多模态路径 |

**注意：`.jsonl` 不在 FileTypeRouter 的 TEXT_EXTENSIONS 名单里**（`.json/.jsonc/.json5` 在）；`.jsonl` 会经由解析器格式超集（markitdown）分流到 parser 路径——但**两条路的结局一样**：整个文件当一个 Document，再被统一分块。所有文本文件进索引管道都过同一个分块器，**没有「调用方自带分块」的入口**：`pipelines/llamaindex/ingestion.py:26–37` 的 `build_ingestion_pipeline` 对每个 Document 一律跑 `SentenceSplitter(chunk_size, chunk_overlap)`，默认 `512 / 50`（`pipelines/llamaindex/config.py:150–157`，可从运行时 settings 配）。已带 embedding 的节点只有多模态 ImageNode 那种才跳过分块（同文件 `_has_precomputed_embedding` 的 Document 特判）。

**chunk 元数据**：document_loader 给文档挂 `file_path / file_name`（PDF 才有 `page_*`）；检索结果 `sources[]` 每条只取 `title / content(前200字) / source(文件路径) / page / chunk_id / score`，带 `document_key` 的解析文档才有 `evidence_text`（前 6000 字）等扩展字段（`pipelines/llamaindex/pipeline.py` `_nodes_to_result`）。**自定义元数据（比如我们的 claim_id）不会随行**——它只能活在正文文本里。

### 2.3 RAG 回答如何回链到原文

```
chat 回路 → 预循环 KB seed（最多 3 个 KB，每 KB 截 4000 字，
             拼进尾部 user 消息，agents/loop/pipeline.py:1641–1683）
        → rag tool（source_path 可限定单文档）→ RAGService.search（services/rag/service.py:127）
  → pipeline.search → chunks + sources[]
  → ToolResult(content=片段拼接, sources)
  → StreamEvent.SOURCES → UI 引用卡片
```

- **chat 会自动检索**：默认回路的「exploring」阶段先用原始问题对挂载 KB 各跑一次 rag，把命中片段以 `[Knowledge Base Context]` 块注入（措辞是 "Treat them as grounded context. They may be incomplete…"，`agentic_chat.yaml:154–159`），模型还可再补调 `rag`。检索不是可选的——**但用不用它作答仍是模型的自由**，prompt 只有 "Prefer grounded evidence over guesses"（`agentic_chat.yaml:63`）。
- **`sources[]` 从不进入模型上下文**：tool result 消息里只有片段正文拼接（`runtime/agentic/tool_dispatch.py:995–999`），sources 走独立 StreamEvent 给 UI。这就是 §4.4「出处必须逐字入正文」的直接依据——除正文外没有任何字段能被模型看见。
- 检索栈（默认 LlamaIndex 引擎）：FAISS 向量 + BM25 侧车、RRF 融合（`pipelines/llamaindex/retrievers.py:108–231`），可选 cross-encoder rerank。locator/引文这类词面查询走 BM25 分支，对我们有利。
- `rag` 工具在 `has_kb=False` 时**不出现在工具 schema**（`agents/_shared/tool_composition.py:52–54`），这是它唯一的硬闸门：闸门管的是「能不能检索」，不管「回答是否只来自检索」。chat 代码里连 `kb_name` 是否属于本轮挂载 KB 都不校验（只查多用户访问权，`tools/rag_tool.py:36–43`）。
- system prompt 里注入的是 **KB 清单块**（knowledge_base_note，`knowledge/manifest.py:354–368` 中文文案）：它声明的是**文档数量与文件名的权威性**，不是「只准引用知识库」。
- chat 回路（默认 capability）对生成文字与命中片段的对应关系**零校验**；没有逐句锚定，没有引用白名单，没有 `[n]`→chunk 解析表。
- 代码级引用校验只有两处，都不在 chat：
  - **deep_research** 报告层：模型被要求每条结论带 `[CIT-…]` 且「Never fabricate citation IDs」（`agents/research/prompts/en/pipeline.yaml:167`），渲染时 `_normalise_report_markdown`（`agents/research/pipeline.py:1492–1519`）把引用了**不存在的 id** 的标记直接删空。它校验「id 是不是本次工具调用产生过」，不校验「这段话是否真的出自那个工具结果」。（`CitationManager.validate_citation_references`/`fix_invalid_citations` 在 `agents/research/utils/citation_manager.py:225,262` 存在但**无任何调用者**。）
  - **audio_overview**：整个代码库里**唯一的引用 id 硬白名单**——`parse_script` 对超出检索集的任何 id 直接 raise（`capabilities/audio_overview/pipeline.py:199–218`），prompt 配「Use the supplied citation IDs only; never invent one」。先例在上游、范围在一个能力内。这正是我们 §4.4-5 后校验器要复刻的形状。
- 反编造的措辞确实散落各处（`tools/reason.py:36`、各 hints yaml），全部是 prompt 层。唯一「只从上下文写」级别的能力级指令在 `capabilities/prompts/en/audio_overview.yaml:3`（"Write only from the supplied knowledge-base context"）——那是音频概览能力专属，chat 没有。

### 2.4 reading 的 citation 是用户笔记类型，不是生成约束

任务背景里提到的「句子级 citation 锚定」在 **Immersive Reading** 子系统，不在 KB/RAG 子系统：

- `reading/models.py:28`：`AnnotationKind = Literal["highlight","underline","note","citation"]` —— citation 是**用户在读物上打的标注种类**，与生成回答无关。
- 真正有意思的是 `reading/_grounding.py:33–66`：用户的 selection 必须先经 `selection_range`（含空白归一、行号剔除、软连字折叠的 `evidence_key`）**逐字定位回原文**才算 grounded，然后只把「选段 + 有界窗口（6000 字）」喂给模型。这是管线级的「引文必须逐字在源文里」——但保护的是**输入侧选段**，不是输出侧生成。
- **最强的逐字引文校验在 immersive_reading 回路**（比 KB 回路强得多，值得借机制）：prompt 要求带 locator 的逐字引文（`capabilities/reading/prompts/en/reading.yaml:22–31`，"a citation that names a locator you did not read is worse than none"），代码侧 `verify_quote`（`capabilities/reading/tools.py:461`）在引文不在文档时**拒绝落标注**（"That quote does not appear in this document, so nothing was marked."），前端 `web/lib/reading-citations.ts:256–260` 再把不在 `verifiedReadingLocators` 里的 `[p.N]` 一律删掉。输入→检索→生成→渲染四道都验，**但它验的是 locator（页/段），不是「断言↔出处」的语义对应**，且只在这一个 capability 里。
- `reading/knowledge_capture.py:74–77` 把标注汇编成 Notebook markdown 时附 `_Source: <title>, locator N; annotation <id>_` 行——出处随文本走的朴素做法，正好是我们 §4 映射表采用的手法。
- `reading/ingestion.py` 是 URL/YouTube/Bilibili/音频转录的**读物导入**，与 KB 索引是两条路，别混。

---

## 3. 我们图谱的形状（数据侧事实）

Schema 见 [V001__foundation.sql](../../../../../testserverV/vvv-poetry/src/main/resources/db/poetry/V001__foundation.sql)（`poetry_background.body_text/audience` 与 `poetry_source.source_kind/reliability` 由 V003 增补）。样本：V011（真实引证立账）、V104/V105/V106（阶段 D 最新三首）。

### 3.1 一条断言的完整形状（以 V104《常娥》为例）

```
bg-028-world (poetry_content BACKGROUND)
 └─ claim-bg-028-world   claim_kind=FACT, certainty=LIKELY, value_text=断言账本
     ├─ citation → source-zizhi-tongjian-events
     │    locator:「通鑑總章元年 烏茶國婆羅門盧迦逸多面（…window 總章断言…）」
     │    evidence_excerpt:「逸多自言能合不死藥，上將餌之。」
     ├─ citation → source-dushi-xiangzhu-05（仇注引靈憲两面）
     └─ background_line → text-work-t300-028-ws 第 3 句
```

### 3.2 规模与字段度量（grep 全部 V*.sql 静态统计，近似值）

| 量 | 值 |
|---|---|
| 带背景行的诗（`AS work_id` 去重） | **126 首**（阶段 D 已 87 首，V106 = 第 87 首） |
| background 行（bg-\*-{scene,city,world,person} 去重） | **344 条**（audience：JUNIOR 150 / SENIOR 105 / PRIMARY 89） |
| 引文行（locator 计数） | **≈1032 条**，evidence_excerpt 非空 1031 |
| claim 插入（certainty 字面量计数） | **≈610 条** |
| 迁移新建 source | **155 枚，全部 `verification_status='PENDING'`**（无一 VERIFIED） |
| body_text 长度 | 中位 382 字，p90 614，max 877 |
| locator 长度 | 中位 42，max 300（列宽即上限） |
| evidence_excerpt 长度 | 中位 32，p90 121，max 459 |

### 3.3 发布闸门（这决定「审过」二字的含义）

读侧与发布共用同一组 SQL 常量（`persistence/PoetrySql.java`）：

- PUBLIC_CLAIM：claim 必须 `PUBLISHED` + 真人 reviewer + **至少一条引文指向 VERIFIED 来源且 locator 非空**（DRAMATIZATION 需显式标记）。
- `demo_publish_chunwang.sql` 只能把 V002 种子推到 PUBLISHED；阶段 D 的 344 条背景今天**都在 DRAFT**。
- 审计不变量：`audit_integrity_checks.sql` 156 项检查，每次数据变更后必须全零（C1–C10）。

结论：**「已审图谱」今天的确切状态是「已生成、已逐字对账、待人审核验来源」**。导出件必须把 verification_status 原样带出，不能把 DRAFT/PENDING 洗成事实（这正是 `upstream-adoption-policy.md` 的「来源不是运行时权威」的同一条账）。

### 3.4 已有导出先例（不用另起炉灶）

- `content-agent/pipeline/contracts/facts.chun-wang.json`：按 work 导出的发布事实清单（id 集 + lines + background_line_counts）。
- bundle schema 的 `basis {claim_id, source_id, locator}`：bundle 台词已经带出处回链。
- Agent 快照：`GET /api/poetry/v1/works/{workId}/snapshot`（`PoetryAgentService.java:32–38`）一次返回 work/versions/lines/**claims/citations/backgrounds**/annotations/**sources**，含 DRAFT——这就是导出器的取数面，走既有内部 token 认证，不碰数据库凭据。

---

## 4. 映射设计

### 4.1 两个平面（先划清，再映射）

| | 平面 A：编辑部证据问答 | 平面 B：学生讲解（暂不做） |
|---|---|---|
| 用户 | 编辑、审核人（可信成人） | 小学生/初中生 |
| 语料 | 全图谱（含判例账本语言、DRAFT） | 只允许已发布 + 学生化改写（`rewrites/`）后的层 |
| 失败后果 | 人审兜底，错误可见即可 | 直接面向学生，需硬校验 |
| DeepTutor 角色 | 检索 + 讲解主体 | 若未来启用，只能是「被我们校验层包着」的组件 |

下表是平面 A 的映射；平面 B 复用同一导出格式但输入换成发布过滤后的子集。

### 4.2 映射表

| 我们的实体 | DeepTutor 落点 | 说明 |
|---|---|---|
| `poetry_content`(WORK) + `poetry_text_version` + `poetry_text_line` | `raw/poems/<work-slug>.md` 诗本文档 | 逐行带 line_seq 前缀；注明版本与底本 source_id（如 `text-work-t300-028-ws`，底本 全唐詩卷540） |
| `poetry_background`(layer) + 其 `poetry_claim` | **每诗每层一个文档**：`raw/backgrounds/<work-slug>--<layer>.md` | body_text 中位 382 字，加引文块后仍宜单文档；文档头一行带全部 id（见 4.3） |
| `poetry_citation`(claim,source,locator,excerpt) | 同文档内「引证」小节，**逐字入正文** | excerpt 用固定引号包裹，locator 原样带上（locator 本身就含账本注记，保留） |
| `poetry_source`(title,url,kind,reliability,verification_status) | `raw/sources/<source-id>.md` 来源卡片 + KB 根 `INDEX.md` | 卡片明写「PENDING=未核验」；URL 保留维基文库定位 |
| `poetry_background_line` | 写进背景文档头行（`bound_lines: 3`）与诗本文档的逐行尾注 | 保住「背景句绑诗行」这层关系，检索命中时模型看得见 |
| `poetry_claim_selection` / `poetry_relation` / `poetry_work_author` | 写进诗本文档头部的「归属与关系」小节 | 作者归属带 attribution 值与 claim_id |
| `poetry_annotation` | `raw/annotations/<work-slug>.md` | annotation_kind 与 claim_id 随行 |
| `poetry_person/event/place/experience` | 阶段二再加（人物卡片文档） | 阶段 D 背景已覆盖大部分处境，先不重复 |

**每文档一个 claim 主语**是刻意的：DeepTutor 没有 claim 级索引，文档就是它的最小「出处单位」；`sources[].source` 回链到文件名，文件名里编码了 work+layer，我们侧校验器据此能反解出该 chunk 允许引用的 claim 集合。

### 4.3 文档形状（示意，非最终格式）

```markdown
# bg-028-world ·《常娥》(work-t300-028) · 层 WORLD · audience=SENIOR
claim: claim-bg-028-world | kind=FACT | certainty=LIKELY | status=DRAFT
bound_lines: text-work-t300-028-ws #3（「常娥應悔偷靈藥」）

<body_text 原样>

## 引证
1. source-zizhi-tongjian-events（通鑑，YEAR_BOOK，PENDING 未核验）
   locator: <原样>
   evidence: 「逸多自言能合不死藥，上將餌之。」
2. source-dushi-xiangzhu-05（仇注，PENDING 未核验）
   …
```

### 4.4 保住「每条断言带出处」的手段（按强度排列）

1. **出处进正文**（唯一在 stock DeepTutor 内必然随 chunk 走的手段）：claim_id、source_id、evidence 逐字、verification_status，全部是文本，检索命中即在场。
2. **chunk 对齐调参**：配置 `chunk_size≈1024`、`chunk_overlap=0`（运行时 settings 的 `chunk_size/chunk_overlap` 键，取值被夹在 64–8192 / 0..size−1，`services/config/runtime_settings.py:1131–1134`；改动**只对之后处理的文档生效**，`api/routers/knowledge.py:1651`），使「头行+body+引证块」大概率同 chunk；导出器按同一参数离线复算 chunk 边界，产出 `chunk_manifest.json`（chunk 哈希 → {work, layer, claim_ids, source_ids}）存我们仓。非 PDF 文档是**整篇入索引再分块**，没有章节边界保护（`source_pages.py:181–220` 的按页预切只给 PDF），所以调参必须自己算。
3. **单文档作用域（这是 DeepTutor 真有的一道硬闸门，MVP 应该用上）**：`rag` 带 `source_path` 时按 `document_keys` 限定检索面；只有 LlamaIndex 声明 `supports_document_scope=True`，不支持的后端会被**直接拒绝回答**（`services/rag/service.py:153–165`），且返回源里混进外来文档时整段答案被扣留（`tools/builtin/__init__.py:558–575`："passages from other documents were withheld"）。编辑问某一首诗时把检索钉到那一篇文档，检索面就是可证明有界的——这是**它给的**保证，比我们侧的 prompt 契约硬。
4. **引用格式契约**（prompt/persona 层）：要求模型每条史实句尾挂 `[claim-bg-…]`，引原文必须用「」。这仍然只是 prompt——它的价值是给第 5 步供料。
5. **我们侧后校验（真正的保证，代码在我们仓里）**：适配器拿到回答后，逐 `[claim-…]`：
   - id ∈ chunk_manifest 的 claim 全集；
   - 「」内文字经空白归一后能在该 claim 某条 evidence_excerpt 或 body_text 里逐字找回（`_grounding.py:56–66` evidence_key 同源思路，我们自己的实现）；
   - 不过 → 该句剥除或标「未经校验」，整段无引用 → 降级拒答。
   这一层等价于把 deep_research 的「CIT id 存在性删除」升级成「id 存在 + 引文逐字 + 状态过滤」——**audio_overview 的 id 硬白名单（`capabilities/audio_overview/pipeline.py:199–218`）证明这个形状在上游是可实现的**，而升级的杠杆全在我们手里。
6. **（可选，需 PR 上游）chunk 元数据直通**：给 `sources[]` 增加透传 `node.metadata` 自定义键的口子。改动小、通用性强，但按既有政策要走 Runtime integration 审查，不作为 MVP 依赖。

---

## 5. 缺口清单与补法

| # | 缺口（源码为证） | 影响 | 补法（在哪侧） |
|---|---|---|---|
| G1 | chunk 元数据只有 file_path/page；`sources[]` 不携带自定义字段（`_nodes_to_result`） | 出处不能靠元数据回链 | 出处入正文（§4.3）＋文件名编码 work--layer＋我们侧 chunk_manifest 反查（我们侧） |
| G2 | chat 无生成侧校验；反编造全靠 prompt；`rag` 预检索自动跑，但答案是否只来自命中片段无代码保证；chat 甚至不校验 `kb_name` 属于本轮挂载 KB | 「只能引用」不可能由 stock chat 硬保证 | 后校验层（我们侧，§4.4-5）＋评测集；或用 `source_path` 拿文档作用域 fail-closed（§4.4-3）；或改用 deep_research 获得 CIT id 删除这一半保证 |
| G3 | AnnotationKind `citation` 是用户标注类型（`reading/models.py:28`），不是生成约束 | 背景里「它已有句子级 citation」的说法要降调 | 认清事实即可；其 `_grounding.py` 逐字定位机制**借用思路**到我们校验器（我们侧） |
| G4 | 无「KB-only」回答模式：预循环 seed 会自动注入 KB 片段，但**没有任何代码要求答案使用它**——唐诗话题模型自带先验，可以完全抛开 seed 自答 | 编造风险真实存在，且 seed 用的是原始问题，追问未必命中相关 claim | 后校验发现「回答里的 id 不在清单/该 claim 不在本轮检索面」即拒（我们侧）；追问场景靠适配器改写检索词 |
| G5 | **155 枚 source 全 PENDING、344 条背景全 DRAFT**（我们侧账） | 「审过的证据」目前是「可对账的证据」，两者不能混称 | 导出件逐条带 status；平面 B 未发布前不接学生；推动 Studio verifySource 通道（既有人审流程，非本设计范围） |
| G6 | 默认 chunk 512/50 会把「头行+body+引证」切开（body p90=614，加引文块常超 512） | 断言与逐字证据可能不同 chunk | 调 `chunk_size=1024/overlap=0`＋导出器按声明边界复算（我们侧配置，不动它代码）；CJK 分句质量列入评测（见 G7） |
| G7 | LlamaIndex `SentenceSplitter` 对中文（，。；！？）的分句与 512 词元计量未实测 | 边界可能仍不合意 | MVP 步骤 4 实测：对 5 首样本复算 chunk 与 claim 对齐率；不达预期就「一 claim 一文档」再下沉一档（我们侧导出粒度兜底） |
| G8 | `.jsonl` 不被接受，`.json` 整体当一篇读 | 不能指望 JSONL 逐行成块 | 用 Markdown（本文格式）导出；JSON 仅作我们侧中间产物 |
| G9 | body_text 是判例账本语言，不是讲解语 | 学生面会背出「零重开断言」 | 平面隔离（§4.1）；平面 B 输入必须是发布过滤 + 改写层（`rewrites/` 已有机制） |
| G10 | KB 索引按 embedding 签名分版本，重生成图谱要重建索引 | 图谱是 append-only 迁移，KB 需再索引 | 每次导出全量重灌（几百文档量级，成本可忽略）；linked KB（`linked_kb.py`）可让我们离线自建索引挂载复用，作为 F4 备选 |
| G11 | embedding 模型与维基文库繁体/简体混排（正文存储有繁简两式）对检索质量的影响未知 | 召回不稳 | 评测集里放简繁问法各一组；必要时导出器做受控简转（账本不动，KB 副本转，卡片注明） |
| G12 | 多用户路由：KB 归属用户工作区（`multi_user/knowledge_access.resolve_for_rag`） | 编辑部共用需要账号规划 | 部署期决定：单编辑账号 or 每人一份同名 KB；不影响设计 |

---

## 6. MVP 步骤 outline（不实现）

**范围**：平面 A，5 首诗（建议 t300-028 常娥、t300-045 遣悲懷二、t300-048 哥舒歌、春望（V004/V011 线）、t300-189 貧女），验证「导出→挂载→问答→校验」闭环。

1. **导出器**（新增 `content-agent/pipeline/tools/kb-export/`，Python，读 `GET /works/{id}/snapshot`，走既有 `X-Poetry-Agent-Internal-Token`，零数据库凭据）：按 §4.3 渲染 Markdown；产出 `out/kb/…` + `out/chunk_manifest.json`（用与声明 chunk_size 一致的切分复算）。幂等、带 `--verify`（逐字断言：excerpt/locator 与 snapshot 字段逐字节一致——emit 框架同一纪律）。
2. **建 KB**（人工执行，DeepTutor 现成 CLI）：`deeptutor kb create tang-poetry-mvp --doc …`；运行时 settings 配 `chunk_size=1024, chunk_overlap=0` 与 embedding 绑定；核对 `raw/` 与 `version-1/meta.json` 签名。
3. **回答契约**：persona/skill 层加一段中文指令（每条史实句尾挂 `[claim-…]`；引文用「」；未核验来源必须说「未核验」；图谱外问题答「图谱没有这一面」）。此步只立契约，不承诺保证。
4. **对齐实测**（G7）：对 5 首样本按声明参数复算 chunk 边界 vs 文档结构，统计「断言+全部引文同 chunk」比率；≥90% 通过，否则改「一 claim+一引文对 = 一文档」重导出。
5. **后校验器**（我们侧薄服务或测试夹具先行）：输入回答文本 → 解析 `[claim-…]` 与「」引文 → 对照 chunk_manifest：id 存在、引文归一后逐字命中、status=PENDING 的必须带「未核验」字样 → 输出 PASS/降级。先以离线脚本形态进 `make student-verify` 同级通道，不上线上。
6. **评测集**（放 `content-agent/pipeline/evalsets/`）：
   - 正向：每首 5 问「凭什么」类，检查每句带可解析 id、引文逐字命中；
   - 越界：唐诗通识题（如「李白生卒年」图谱无此面）→ 期望拒答或明示未覆盖，统计模型自答率（这就是 G2/G4 的量化）；
   - 简繁与异体字问法各一组（G11）；
   - 判例语泄漏检查：答案里出现「零重开」「断言」「判例」类账本词 → 记为账本语言污染（平面 A 可容忍，留基线）。
7. **决策门**：越界自答率与引用完整率达标 → 讨论是否扩到全 126 首与是否值得为学生面立项（届时校验层升级为在线前置，另写 ADR）；不达标 → 结论回写本文，DeepTutor 只保留「编辑侧检索器」角色。

**时间盒估算**：导出器 1 人日，对齐实测+KB 建库 0.5 人日，校验器脚本 1 人日，评测集 1 人日——一个人 4–5 天内可出决策依据。

---

## 7. 与既有政策的衔接

- 准入走 [upstream-adoption-policy.md](upstream-adoption-policy.md) 的 **Reference/Template 道**起步；本 MVP 不引入 DeepTutor 为运行时组件（评测期只在编辑本机跑），若平面 A 转正则升 **Runtime integration 道**（版本 pin `1284116f9`、许可证 Apache-2.0 已在 docs 仓档案、SCA 与部署审查）。
- 排除条款预检：DeepTutor 有 `exec` 工具与 capability-owned 工具面——MVP 配置里**关 exec、关 web_search**（工具可挂载面见 `USER_TOGGLEABLE_TOOL_NAMES` 与 ToolMountFlags），只留 `rag`/`kb_files`；它不要求任何 SQL 或数据库凭据（取数只走 Java API）。
- 本文不修改 DeepTutor 任何文件；若 G12/元数据直通要 PR 上游，按政策另立审查卡。

## 8. 未验证与边界（诚实账）

- 本文所有 DeepTutor 行为来自**源码静态阅读**（`1284116f9`），没有跑过它的索引与问答——中文分句质量（G7）、embedding 对繁体快照的表现（G11）都还是假设，MVP 步骤 4/6 就是去测它们。
- 我们侧统计来自 grep 迁移文件，非查库（约束禁 SQL）；近似值，个别多行写法可能漏计。
- deep_research 的 CIT 机制我们只读了报告渲染层，未读 CitationManager 全量行为；引用它作为「可行先例」而非「现成可用」。
- 本文档本身即任务边界：只此一份，不改代码、不建索引、不执行 SQL。
