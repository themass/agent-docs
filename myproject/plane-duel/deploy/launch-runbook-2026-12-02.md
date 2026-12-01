# 上线操作单（2026-12-02，三端上线第一步）

按顺序执行。所有命令在 **8.217.122.83**（应用/后端机）上以 root 执行，
除非标了「DNS 控制台」或「本机」。
**本文不含任何密钥/连接串**——真实值只在服务器 `secrets.properties` 与 DNS 控制台。

---

## 0. 状态快照（2026-12-02 从开发机外部探测）

| 项 | 实测 | 判定 |
|---|---|---|
| `api.sspacee.com` A | **8.217.122.83** | ✅ 正确 |
| `api.sspacee.com/vvv/api/game/v1/health` | HTTP 200，`errno 0`（redis/mysql 均 true） | ✅ 后端活着，**不需要重启也能先跑 H5** |
| `game.sspacee.com` A | **64.32.22.150** | ❌ **不是本机**——这是当前头号阻塞 |
| `https://game.sspacee.com/` | 连不上（000） | ❌ 该 IP 上有别的站点在响应，域名指向错误机器 |
| `https://api.sspacee.com/plane/` | 404 | H5 站点根不在 api 域名下（本来也不该在，见设计红线） |
| `game_schema_version` 到 V003？ | 未查（需服务器执行，见 §3） | ⏳ |
| `game.sspacee` nginx server 块 | 未查（见 §4） | ⏳ |

**先修 §1 DNS，其余都要等它。** DNS 指错机器意味着：修好前任何指向
game.sspacee.com 的证书签发、小程序白名单校验、App 联调都会失败或打到别人站点。

---

## 1. DNS（DNS 控制台操作）

把 `game.sspacee.com` 的 A 记录从 `64.32.22.150` 改成 **`8.217.122.83`**。

- 若 64.32.22.150 上还有别的服务在用这个子域，先确认它是不是废弃记录（外部看它
  80/443 都有响应，值得顺手查一眼是不是旧机/被占用）。
- 顺带加（小程序后台白名单只认这两个，不需要别的）：
  - `game.sspacee.com` → 8.217.122.83（H5 站点 + HTTP API + WS，同一个 server 块）
  - 不需要给 game 加 AAAA / CNAME。

改完在本机核对（TTL 生效可能要几分钟）：

```bash
dig +short game.sspacee.com A
```

期望输出：`8.217.122.83`。**这一步没通过就别往下走。**

---

## 2. 证书（服务器）

```bash
certbot certonly --nginx -d game.sspacee.com
```

- 走 nginx 插件（机上有 nginx/1.24.0），证书路径 certbot 会打印，§4 里引用。
- renew timer 已有（api.sspacee.com 一系在用），新域名自动纳入同一 timer。
- 验证续期没配错：

```bash
certbot certificates | grep -A3 game.sspacee.com
```

---

## 3. V003 迁移（**上新 jar 之前**，服务器）

> 迁移纪律照旧：逐条执行、禁 `--force`、脚本不 `USE`、只碰 `game_*` 前缀。
> 真库实测 MySQL 8.0.46，脚本只用 5.6 子集写法。

先查现在到几：

```bash
mysql -N -B -e "SELECT version_no FROM vpn.game_schema_version ORDER BY version_no"
```

- 输出含 `3` → V003 已执行，跳到 §4。
- 输出只到 `2` → 执行（脚本已在仓库，随 jar 一起 pull 下来）：

```bash
cd /root/work/testserverV
git pull --ff-only
mysql --default-character-set=utf8mb4 < vvv-game/src/main/resources/db/game/V003__wechat_bind.sql
```

核对（两条都要符合预期）：

```bash
mysql -N -B -e "SELECT version_no FROM vpn.game_schema_version ORDER BY version_no"
mysql -N -B -e "SHOW TABLES FROM vpn LIKE 'game_wechat_bind'"
```

审计（**应无输出**，有输出说明数据不变量破了，先停下别上新 jar）：

```bash
mysql --default-character-set=utf8mb4 -N -B < vvv-game/src/main/resources/db/game/audit_integrity_checks.sql | awk -F'\t' '$2!=0'
```

---

## 4. nginx server 块（服务器）

先看有没有：

```bash
grep -rl 'game.sspacee' /etc/nginx/ || echo '还没有 server 块'
```

没有就新建 `/etc/nginx/conf.d/game.sspacee.conf`：

```nginx
server {
    listen 443 ssl http2;
    server_name game.sspacee.com;

    ssl_certificate     /etc/letsencrypt/live/game.sspacee.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/game.sspacee.com/privkey.pem;

    # H5 站点根（deploy-plane-h5.sh 的发布目标）
    root  /home/web/webroot/plane-duel;
    index index.html;

    location / {
        try_files $uri $uri/ =404;
    }

    # 后端 HTTP API + WebSocket（同一个 /vvv 前缀，与 dev vite 代理口径一致）
    # 8888 = bootstrap.yml server.port（2026-12-02 核对）
    location /vvv/ {
        proxy_pass http://127.0.0.1:8888;
        proxy_http_version 1.1;
        proxy_set_header Host              $host;
        proxy_set_header X-Real-IP         $remote_addr;
        proxy_set_header X-Forwarded-For   $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        # WS upgrade（缺这两行 duel 连不上）
        proxy_set_header Upgrade    $http_upgrade;
        proxy_set_header Connection $connection_upgrade;
        proxy_read_timeout 3600s;
    }
}

server {
    listen 80;
    server_name game.sspacee.com;
    return 301 https://$host$request_uri;
}
```

- `connection_upgrade` 变量在 nginx.conf 的 `map` 里（api.sspacee.com 那套已有；
  没有就加 `map $http_upgrade $connection_upgrade { default upgrade; '' close; }`）。
- 后端端口 **8888**（bootstrap.yml:2 权威；上线前 `ss -lntp | grep java` 复核一次）。
- 后端 WS `allowed-origins` **已含** `https://game.sspacee.com`（bootstrap.yml:73，
  还有 api/localhost/servicewechat.com）——无需改后端。

```bash
nginx -t && systemctl reload nginx
```

---

## 5. H5 发布（服务器）

```bash
/root/work/deploy-plane-h5.sh
```

脚本只管 H5（clone/pull → pnpm install/test/build:h5 → rsync 到站点根 → 自检），
对 mini/mobile 完全惰性，**无需为三端改动**。

自检：

```bash
curl -s -o /dev/null -w '%{http_code}\n' https://game.sspacee.com/
curl -s https://game.sspacee.com/vvv/api/game/v1/health
```

期望：`200` 与 `{"errno":0,...}`。

---

## 6. WS 验证（本机）

```bash
wscat -c "wss://game.sspacee.com/vvv/api/game/ws"
```

连上后应收到后端的错误/握手帧（不带 token 会被拒，说明 upgrade 通了）。
不带 token 直接断且无 upgrade 报错 = nginx 那两行头没生效。

---

## 7. 后端 jar 重发（可选，V003 之后才做；systemd 收编）

V003 表已就位再上新 jar（新代码读不到缺列会整模块起不来）。

```bash
cd /root/work/testserverV
git pull --ff-only
mvn -q -DskipTests package
```

收进 systemd（替代 nohup/手工起，重发机后进程会自己回来）——
`/etc/systemd/system/vvv-link.service`：

```ini
[Unit]
Description=vvv-link (plane-duel backend)
After=network.target

[Service]
WorkingDirectory=/root/work/testserverV
ExecStart=/usr/bin/java -jar target/vvv-link.jar --spring.profiles.active=prod
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
systemctl daemon-reload
systemctl enable --now vvv-link
journalctl -u vvv-link -n 50
```

> 若现在后端跑得好好的、且新 jar 没有必须的改动，这一节可以留到下次发布窗口——
> H5/小程序/App 三端只依赖 §1–§6。

---

## 8. 小程序（本机 + 微信后台）

1. 填 AppID：`apps/mini/src/manifest.json` 第 3 行 `"appid": ""` → 真实 AppID
   （第 8 行 `"appid": "touristappid"` 是 mp-weixin 段的游客占位，填了真值后可留）。
2. 微信后台 → 开发设置 → 服务器域名白名单（与 `apps/mini/src/config.ts` 实际调用一致）：
   - request：`https://api.sspacee.com`（API_BASE，证书/DNS 现在就是通的）
   - socket：`wss://game.sspacee.com`（WS_URL，依赖 §1–§4 完成）
   - （可选统一）§4 nginx 上线后把 `config.ts` 的 `API_BASE` 改指
     `https://game.sspacee.com/vvv` 并重建，则白名单只留 game 一个域名；
     不改也能跑，当前代码走 api 域名。
   - 白名单校验要求备案主体与小程序主体一致。
3. 构建上传（本机）：

```bash
cd /tmp/pd-wt/myproject/plane-duel
pnpm --filter @plane-duel/mini build:mp-weixin
```

产物 `apps/mini/dist/build/mp-weixin/` → 微信开发者工具导入该目录 → 上传体验版。

---

## 9. App（本机，不带广告参数先跑通）

```bash
cd /tmp/pd-wt/myproject/plane-duel/apps/mobile
flutter build apk --debug          # 已在本机跑过，见下
flutter install                    # 直连华为机安装（调试打法见记忆 plane-duel-device-debug）
```

- debug 包广告走 `MockAdProvider`（没给 `--dart-define=AD_PANGLE_APP_ID` 就是 mock），
  先把九屏 + WS 真机走通，再出 release。
- release 出包（有 Android SDK 的机器）：

```bash
flutter build apk --release --dart-define=AD_PANGLE_APP_ID=<穿山甲应用ID>
```

**App ID 只走 dart-define，绝不写进仓库。** iOS 侧见 store/checklist-ios.md。

---

## 10. 广告变现（穿山甲后台 + 服务器 secrets.properties）

1. 穿山甲后台建应用/代码位，拿 App ID 与广告位 ID。
2. 后台配 S2S 奖励回调：

```
GET https://game.sspacee.com/vvv/api/game/v1/ad/callback
```

3. 验签 secret 写进服务器 `secrets.properties`（`AdSignVerifier` 读），**不入仓**。
4. 替换代码占位：
   - 小程序：`apps/mini/src/config.ts` 的 `REWARDED_AD_UNIT_ID` / `INTERSTITIAL_AD_UNIT_ID`
     （现为 `adunit-mock` / `adunit-mock-interstitial`）
   - App：构建参数 `--dart-define=AD_PANGLE_APP_ID=…`
5. 服务端开关（bootstrap.yml，已在仓库）：`game.ad.requireCallback: true`（prod）、
   `minWatchMs: 10000`、`minIntervalMs: 60000`。

---

## 11. 收尾

- 删验收账号 `accept1201` 及其 game_* 流水（同 paneltest1201 先例）。
- 商店素材按 store/assets-spec.md 替换；隐私政策【】占位填实体信息。
- 上线巡检：`journalctl -u vvv-link`、`/vvv/api/game/v1/health`、WS 断线率。

---

## 我能替你做的部分

§8–§10 的本机构建、占位替换（AppID/广告位 ID 由你给值）、以及 §3/§4/§5/§7 的
命令单已经全部写在这里——服务器上的写操作我不代跑（权限边界），
DNS 那一条只能在你的域名控制台改。
