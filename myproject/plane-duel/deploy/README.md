# deploy/ —— 部署与运维笔记

本目录权威版本在 agent-docs（`myproject/plane-duel/deploy/`）。
- `deploy-plane-h5.sh`：H5 前端发布脚本（服务器执行副本 `/root/work/deploy-plane-h5.sh`，改完 scp 覆盖）。
- 本文件：三端开工（2026-12-01）后的运维增量提醒。后端 jar（testserverV/vvv-link）部署在 testserverV 仓库自有流程，不在本目录。

## 1. 后端重发时：systemd vvv-link 收编提醒

后端在服务器是 nohup/手工起的话，重发机/重启后进程不会自己回来。建议收进
systemd unit（`vvv-link.service`）：

```ini
[Service]
WorkingDirectory=/root/work/testserverV
ExecStart=/usr/bin/java -jar target/vvv-link.jar --spring.profiles.active=prod
Restart=always
```

重发流程固定为：git pull → `mvn -q package` → `systemctl restart vvv-link`。
提醒：**prod 库先确认 V003 迁移已执行**（金币/广告 challenge 相关表列），
再上新 jar——新代码读不到旧库缺的列会整模块起不来。

## 2. `game.ad.*` 新配置（bootstrap.yml，2026-12-01）

```yaml
game:
  ad:
    requireCallback: true   # prod：coin.adReward 必须带 challenge 过时序门；dev=false 保留老"点击即发币"
    minWatchMs: 10000       # ad.start→领取 最小间隔（小程序弱信任腿）
    minIntervalMs: 60000    # 两次弱信任发币最小间隔；日额度 AD_DAILY_MAX 兜底
```

- 穿山甲 S2S 验签 secret 在服务器 `secrets.properties`（`AdSignVerifier` 读），**不入仓**。
- 广告平台后台回调地址配：`GET https://game.sspacee.com/vvv/api/game/v1/ad/callback`。

## 3. 域名与证书（小程序/WS 依赖）

- `game.sspacee.com`：H5 站点根（nginx server 块 root=/home/web/webroot/plane-duel）
  + `/vvv/api/*`（HTTP）+ `/vvv/api/game/ws`（WebSocket upgrade）。
- 小程序后台白名单（备案主体与小程序主体一致）：
  request `https://game.sspacee.com`、socket `wss://game.sspacee.com`。
- 证书：沿用 `testserverV/deploy/ssl/certbot.sh` 一系的 certbot 流程给
  game.sspacee.com 签 Let's Encrypt；renew timer 已有就不用动。
- WS 需要 nginx `Upgrade/Connection` 头透传（`snippets-proxy-common.conf` 口径）。

## 4. deploy-plane-h5.sh 与 mini/mobile 的关系

**不需要为小程序/Flutter 改动**：脚本只 `pnpm install/test/build:h5` 于
`apps/client`，`apps/mini`（uni-app）与 `apps/mobile`（Flutter）不在其路径，
对服务器 git pull 也完全惰性（见 spec §九.5）。
- 小程序发布走 `pnpm --filter @plane-duel/mini build:mp-weixin` → 产物
  `dist/build/mp-weixin` 用微信开发者工具上传（本机/开发者机器，不在服务器）。
- App 出包在有 Flutter/Android SDK 的开发者机器：
  `flutter build apk --release --dart-define=AD_PANGLE_APP_ID=…`（见 store/checklist-android.md）。

## 5. 上线自检（后端起来后）

```bash
curl -s https://game.sspacee.com/vvv/api/game/v1/health
# errno 0 才算通；WS 用 wscat -c 'wss://game.sspacee.com/vvv/api/game/ws?vpnToken=…' 验证
```
