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
