# tool/perf — 线上延迟基线

perf spec §E 的可重复度量入口。**账号自备、用完即焚**：`PD_TOKEN` 只经环境变量传入，
脚本不打印、不落盘、不进文件名；跑完建议改密/登出。

## 跑法

```bash
node --version   # 需 ≥ 20.10（全局 WebSocket）
PD_BASE=wss://game.sspacee.com/vvv/api/game/ws \
PD_TOKEN=<登录 token> \
node myproject/plane-duel/tool/perf/measure.mjs
```

- `PD_HTTP`：HTTP 腿基址，缺省从 `PD_BASE` 把 `ws→http` 推导（线上即 `https://game.sspacee.com`）。
- `PD_FIRES`：T3 开炮样本数，缺省 10。
- token 自己取（口径上 login 不计入延迟基线，脚本不做）：
  `curl -s https://game.sspacee.com/vvv/api/game/v1/login -H 'Content-Type: application/json' -d '{"name":"<账号>","pwd":"<密码>"}'`
  → `data.token`。

## 输出里程碑

| 里程碑 | 量什么 | 对应优化 |
|---|---|---|
| handshake(open) | WS 握手（TLS+Upgrade+拦截器鉴权） | nginx/h2、TLS 会话复用 |
| T1 first profile.now | 握手发起 → 首个 profile.now（首包） | 服务端热路径 |
| T2 create→playing | `practice.create` → `phase.changed=playing` | bot 补位粒度（tickMs） |
| T3 fire→shot | 自己 `game.fire` → 自己 `game.shot`，min/median/max | 引擎同步路径、WS 背压 |
| T4 TTFB | `GET /api/game/v1/profile`、`/coins/ledger` | DB 读、nginx 上游 |

脚本会自建一局人机练习（standard 预设、摆放 (1,1) 一机），逐回合串行开炮，测完即弃。

## 基线表（2026-12-02，跑完粘贴到这里）

| 里程碑 | 值 |
|---|---|
| handshake(open) | _待测_ |
| T1 first profile.now | _待测_ |
| T2 create→playing | _待测_ |
| T3 fire→shot min/med/max | _待测_ |
| T4 profile / ledger TTFB | _待测_ |

## 干跑（无需真账号）

```bash
PD_BASE=wss://game.sspacee.com/vvv/api/game/ws PD_TOKEN=bad \
node myproject/plane-duel/tool/perf/measure.mjs
```

预期 `FAIL ws-handshake: handshake error`（GameHandshakeInterceptor 对坏 token 在
Upgrade 前就 403，连不上流），退出码 1，无任何 token 回显。
