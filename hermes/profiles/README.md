# Hermes profiles — 单一事实源

这个目录是这台工作机上**所有 Hermes 角色（profile）的权威源**。换机器时，
clone 本仓库 → 跑一次 `./sync.sh install-all`，五个角色就全部重建，不依赖旧机器。

## 五个角色

| 目录 | 角色 | 干什么 | 源级别 |
|---|---|---|---|
| `github/` | GitHub 分析师 | **GitHub 日榜**/周报/雷达 → 洞察报告 → 视频素材 | 全量源 |
| `content-studio/` | Content Studio | 内容生成主线（含 `github-daily` cron 定义） | 全量 bundle |
| `her-production/` | Her 生产协调员 | 一句话 brief → persona 卡 + portrait + asset pack | 全量源 |
| `coder/` | Coding 专员 | 本地编码/调试/测试 | SOUL + profile.yaml |
| `stocks/` | 股票研究专员 | 公开信息整理与分析框架 | SOUL + profile.yaml |

`coder/` `stocks/` 的 skills 是 Hermes 内置技能集（装了 hermes-agent 就有），
不进 git；只有自写的 SOUL/配置进 git。

## host-skills/ —— host 级第三方技能（pin 上游，不 vendoring）

`~/.hermes/skills/` 下装的**上游开源技能**不属于任何 profile，但换机器必须可重建。
本目录不存它们的源码（体积大、上游活跃），只存 **pin 版本的安装器**：

| 安装器 | 上游 | pin | 装到哪 |
|---|---|---|---|
| `host-skills/install-last30days.sh` | [mvanhorn/last30days-skill](https://github.com/mvanhorn/last30days-skill)（MIT） | **v4.8.1** | `~/.hermes/skills/research/last30days` |

```bash
./host-skills/install-last30days.sh          # 安装/升级（自动 0600 备份旧版）
./host-skills/install-last30days.sh --check  # 只核对已装版本
```

注意事项（2026-11-29 实测）：
- v4 引擎要求 **Python 3.12+**；本机用 `~/.config/last30days/.env` 里的
  `LAST30DAYS_PYTHON=/opt/homebrew/bin/python3.13`，**不要**用 hermes venv 的 3.11。
- `hermes skills install`（hub 通道）本机触发 hermes CLI 的 rich MarkupError
  （扫描报告含方括号被当 markup），故安装器走官方 HERMES_SETUP.md 的手动通道。
- 引擎全局配置 `~/.config/last30days/.env` 含密钥，不进 git；换机器时手动拷。
- `sync.sh install-all` 会自动跑全部 `host-skills/install-*.sh`。

## 密钥纪律（重要）

**密钥不进 git，但也不能丢。** 每个角色的密钥都在它自己的 `.env` 里，
`.gitignore` 已屏蔽。备份走 `./sync.sh backup-secrets` → 生成
`~/.hermes/secrets-backup/<profile>-<日期>.tar.gz`（0600），换机器时手动拷这个包。

## 常用操作

```bash
# 看某个角色装了什么
cat hermes/profiles/<name>/README.md

# 把源装进运行时（幂等，不动 state/runs/.env）
hermes/profiles/github/install.sh
hermes/profiles/her-production/install.sh
./hermes/profiles/sync.sh install-all

# 把运行态里新增/改过的东西回收到本目录（改了 SOUL 之后跑）
./hermes/profiles/sync.sh pull coder stocks

# 换机器第一步：先备密钥
./hermes/profiles/sync.sh backup-secrets
```

## 装完之后

```bash
hermes gateway list          # 五个 profile 都在（一主机一网关，多路复用）
hermes -p github chat        # 或别名 github chat
```

日榜任务：`github` 的 `scripts/github-analyst-daily.sh`（详见 `github/README.md`）。
