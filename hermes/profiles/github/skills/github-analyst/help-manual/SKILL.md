---
name: help-manual
description: "GitHub 分析师帮助手册。用户在 Chat 里说“GitHub帮助”“分析师帮助”“帮助”时，输出 Skills 能力树、指令系统、手动命令、报告目录和常见工作流。"
version: 1.0.0
author: gqli
license: MIT
platforms: [linux, macos]
metadata:
  hermes:
    tags: [GitHub, help, manual, skills, usage]
    related_skills: [playbook, report-library]
---

# GitHub 分析师帮助手册

当用户说 `GitHub帮助`、`分析师帮助`、`帮助`、`help`、`使用说明`、`有哪些 skills`、`怎么用` 时，输出本手册。

**输出规则**：必须原样输出本手册中从 `# GitHub 分析师帮助手册` 开始的 Markdown 内容，保留所有标题、空行、代码块和树形缩进。不要摘要、不要改写、不要压缩换行。

一句话：我是 GitHub 趋势分析师，负责日报、工具雷达、周报、趋势分析视频脚本、分镜规划、视频生成和报告管理。

---

## Skills 能力树

```text
GitHub 分析师 Agent
│
├── 工作手册
│   ├── playbook
│   │   └── 总 SOP：决定每条指令走哪个流程。
│   └── help-manual (`help-manual` 兼容别名)
│       └── 帮助：输出本说明。
│
├── 报告生产
│   ├── daily-trending
│   │   └── 日报：每天抓 GitHub Trending。
│   ├── production-tool-radar
│   │   └── 工具雷达：寻找真正能落地、能集成的生产级开源工具。
│   └── weekly-deep-analysis
│       └── 周报：汇总一周日报，去重项目并分析趋势。
│
├── 视频内容
│   ├── video-script-generator
│   │   └── 趋势分析脚本：生成 thesis、叙事链、口播和分镜表。
│   ├── storyboard-planner
│   │   └── 分镜规划：把口播转成 storyboard 和 production spec。
│   └── video-pipeline
│       └── 视频流水线：按脚本和分镜规范生成视频、封面、发布指引。
│
├── 社区研究
│   ├── last30days (`research/last30days`)
│   │   └── 跨平台检索：Reddit/X/YouTube/HN 社区在说什么。
│   └── social-trend-brief (`social-trend-brief`)
│       └── 社区简报：基于日报 Top 3，合成 last30days 结果。
│
└── 报告管理
    └── report-library
        └── 报告库：查看、检索、打开、摘要 reports 目录下的文档。
```

---

## 指令系统

你不需要记 skill 名，只要说自然语言。Agent 会先经过 `playbook` 路由，再调用对应 skill。

```text
帮助 / GitHub帮助 / 分析师帮助 / help / 怎么用 / 有哪些 skills
  → 输出帮助手册

日报 / daily / 今日热门 / trending
  → 生成今日日报

补跑 2026-05-30 日报
  → 生成指定日期日报，同日文件覆盖

工具雷达 / 生产级工具 / 发现有用项目
  → 生成生产级工具雷达

周报 / weekly / 本周分析
  → 生成周报，汇总本周日报并去重分析

视频脚本 / 小红书脚本
  → 生成趋势分析脚本：本期主题、叙事链、口播、分镜表

分镜 / storyboard / production spec
  → 把视频脚本转成 storyboard 和 production spec

生成视频 / 视频 pipeline / 出视频
  → 生成完整视频素材包

社区简报 / social brief / 大家在说什么 / last30days
  → 基于今日日报 Top 3，检索 Reddit/HN 社区讨论并生成简报

报告库 / 查看 reports / 打开最新日报
  → 查看报告目录或读取报告内容

查看 2026-05-30 的报告
  → 列出该日期的日报、周报、视频脚本、发布包等文件
```

指令原则：

```text
1. 你说目标，不用说 skill 名。
2. 如果带日期，就按该日期执行。
3. 同一天重复执行，会覆盖同名文件。
4. 日报生成成功后，会自动触发视频 pipeline。
5. 视频 pipeline 可以先用固定音频验证，不必一开始接 TTS。
```

---

## 手动命令系统

所有手动入口都在：

```bash
"$HERMES_HOME/scripts/github-analyst.sh"
```

常用命令：

```bash
# 生成今日日报；日报完成后自动触发 video-pipeline
"$HERMES_HOME/scripts/github-analyst.sh" daily

# 补跑指定日期日报（同日覆盖）
"$HERMES_HOME/scripts/github-analyst.sh" daily 2026-05-30

# 生成生产级工具雷达
"$HERMES_HOME/scripts/github-analyst.sh" radar

# 生成周报
"$HERMES_HOME/scripts/github-analyst.sh" weekly

# 只生成视频脚本
"$HERMES_HOME/scripts/github-analyst.sh" video

# 生成完整视频素材包
"$HERMES_HOME/scripts/github-analyst.sh" video-pipeline 2026-05-30

# 生成社区趋势简报（last30days）
"$HERMES_HOME/scripts/github-analyst.sh" social-brief
"$HERMES_HOME/scripts/github-analyst.sh" social-brief 2026-05-30

# 重跑完整日常 SOP：日报 → 工具雷达 → 社区简报 → 视频 Pipeline → 报告库
"$HERMES_HOME/scripts/github-analyst.sh" sop
"$HERMES_HOME/scripts/github-analyst.sh" sop 2026-05-31

# 用固定音频验证视频链路，不调用 TTS
GITHUB_ANALYST_VIDEO_AUDIO_FILE="/path/to/audio.mp3" \
  "$HERMES_HOME/scripts/github-analyst.sh" video-pipeline 2026-05-30

# 刷新并查看报告库索引
"$HERMES_HOME/scripts/github-analyst.sh" library

# 查看命令行帮助
"$HERMES_HOME/scripts/github-analyst.sh" help
```

---

## 报告目录

报告根目录：

```text
~/.hermes/profiles/github/reports/
```

归档结构：

```text
reports/
  ├── index.md
  └── YYYY/
      └── MM/
          ├── YYYY-MM-DD.md                 # 日报
          ├── YYYY-MM-DD-production-radar.md # 生产级工具雷达
          ├── YYYY-MM-DD-social-brief.md    # 社区趋势简报（last30days）
          ├── YYYY-MM-DD-weekly.md          # 周报
          ├── YYYY-MM-DD-video-script.md    # 视频脚本
          ├── YYYY-MM-DD-video.mp4          # 生成的视频
          ├── YYYY-MM-DD-video-cover.jpg    # 视频封面
          └── YYYY-MM-DD-video-publish.md   # 小红书发布指引
```

查看报告库：

```bash
"$HERMES_HOME/scripts/github-analyst.sh" library
```

Chat 里说：

```text
报告库
打开最新日报
打开最新视频脚本
查看 2026-05-30 的报告
```

---

## 常见工作流速查

```text
每日完整 SOP:
  github-analyst.sh sop
  → 日报
  → 工具雷达
  → 社区简报
  → 视频 Pipeline
  → 更新 reports/index.md

只生成日报:
  github-analyst.sh daily
  → 日报
  → 默认自动触发视频 Pipeline（定时任务中会关闭自动视频，避免重复）

每日社区讨论（08:45 Cron 或手动）:
  github-analyst.sh social-brief
  → 从日报 Top 3 调用 last30days
  → 生成 YYYY-MM-DD-social-brief.md

只看生产级工具:
  github-analyst.sh radar
  → 生产级工具雷达

只看历史文档:
  Chat 里说“报告库”
  → 展示 reports/index.md

快速验证视频:
  GITHUB_ANALYST_VIDEO_AUDIO_FILE="/path/to/audio.mp3" github-analyst.sh video-pipeline 2026-05-30
  → 跳过 TTS，使用固定音频生成 mp4
```

火山引擎 TTS 环境变量：

```bash
export VOLCENGINE_APP_ID="你的 AppID"
export VOLCENGINE_TOKEN="你的 Token"
export VOLCENGINE_CLUSTER="volcano_tts"
export VOLCENGINE_VOICE_TYPE="zh_female_wanwanxiaohe_moon_bigtts"
```

---

## 如果你忘了

只要说：

```text
帮助
```

我就会输出这份手册。
