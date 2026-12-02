# 上线操作单 v2（2026-12-02，定案版）

**定案：`game.sspacee.com` A 记录保持 `64.32.22.150`（用户 2026-12-02 拍板"不改"）。**
这条本来就是对的：`64.32.22.150` / `104.160.191.87` 是**同一台应用机**的两个公网 IP
（testserverV `deploy/README.md` 2026-11-24 确认，探测指纹一致）；v1 里"指错机器"是误判，作废。
游戏后端 jar（vvv-link :8888，含 vvv-game）就跑在这台应用机上。

⇒ 上线缺口只剩两样，都在**应用机**上：
1. `game.sspacee.com` 的 certbot 证书 + nginx vhost（文件已入库：
   `testserverV deploy/nginx/game-sspacee.conf` + `game-routes-sspacee.conf`，
   `deploy/ssl/certbot-game-sspacee.sh`，提交 7eea2079/e26c25a5）；
2. H5 静态发布到应用机（deploy-plane-h5.sh 在应用机跑，见 §3）。

所有命令在**应用机**以 root 执行，除非另标。本文不含任何密钥/连接串。

---

## 0. 线上实测快照（2026-12-02，开发机外部探测）

| 项 | 实测 | 判定 |
|---|---|---|
| `game.sspacee.com` A | 64.32.22.150（应用机） | ✅ 定案保持 |
| `64.32.22.150:8888/api/game/v1/health` | `errno 0`（mysql/redis/module 全 true） | ✅ 游戏后端在应用机活着 |
| `104.160.191.87:8888` 同路径 | 逐字节一致 | ✅ 同机佐证 |
| `api.sspacee.com/vvv/api/game/v1/health`（网关） | `errno 0` | ✅ 网关→jar 通路也活着（小程序 HTTP 腿现在就能用） |
| `https://game.sspacee.com/` | 握手失败（该域尚无证书/vhost） | ⏳ 本单要修的 |
| 应用机 :80（默认 vhost） | nginx/1.24.0 有响应 | ✅ certbot webroot 可校验 |

⚠ 顺带：README 里已记过——应用机 `:8888` 在两个公网 IP 上**明文可达、无来源限制**。
上 game 流量前建议收成只允许 `8.217.122.83` + 本机回环（安全组/iptables，你执行）。

---

## 1. 证书 + vhost（应用机，两步，顺序不能反）

**✅ 2026-12-02 已执行完毕**：证书已签（exp 2027-03-02），:80/:443 都在跑，外部
`https://game.sspacee.com/` 200、`/vvv/api/game/v1/health` errno 0、WS 握手 401（后端拒无 token = 通路对）。
下面保留完整流程 + 踩过的坑，换机重建照走。

应用机 nginx 不在 PATH：`/root/local/nginx-1.24.0/sbin/nginx`；
server 配置目录 `conf/server/`（poetry.sspacee.com 同款惯例，无 snippets）。
⚠ **路由片段放 `conf/locations/`，不放 `conf/server/`**：该机 nginx.conf 顶层有
`include server/*.conf` 通配，纯 location 片段丢进 server/ 会被 http 层直接吞掉——
`"location" directive is not allowed here`（2026-12-02 实测踩过）。

```bash
cd /root/local/nginx-1.24.0   # 仓库 testserverV git pull 后（checkout = /home/web/webroot/testserverV）
cp <repo>/deploy/nginx/game-sspacee.conf        conf/server/
mkdir -p conf/locations
cp <repo>/deploy/nginx/game-routes-sspacee.conf conf/locations/
/root/local/nginx-1.24.0/sbin/nginx -t && /root/local/nginx-1.24.0/sbin/nginx -s reload
```

> `game-sspacee.conf` 入库状态 = **两步上线**：`:80` server 块活着（含 acme-challenge
> location），`:443` 块整体注释——证书文件不存在时 `nginx -t` 会挂，所以先只放 :80。

```bash
mkdir -p /var/www/letsencrypt   # webroot 根；acme token 落在 .well-known/acme-challenge/，目录要真实存在
bash <repo>/deploy/ssl/certbot-game-sspacee.sh you@example.com
```

> 机器上已有 LE 账户时 certbot 自动复用（0.40 没有 `--reuse-account`，别加）。

成功后取消 `game-sspacee.conf` 里 `:443` 块的注释，再：

> ⚠ **该机 nginx 没编 `ngx_http_v2_module`**（`nginx -V` 无 http_v2）。入库 conf 的 :443 块若写
> `listen 443 ssl http2;`，取消注释后 `nginx -t` 直接 `[emerg] the "http2" parameter requires
> ngx_http_v2_module` 失败（2026-12-02 线上实测踩过）。该机其余 vhost 全是 `listen 443 ssl;`。
> 放 :443 前先把这一行去掉 http2：
>
> ```bash
> sed -i 's/listen 443 ssl http2;/listen 443 ssl;/' conf/server/game-sspacee.conf
> ```

```bash
/root/local/nginx-1.24.0/sbin/nginx -t && /root/local/nginx-1.24.0/sbin/nginx -s reload
curl -I https://game.sspacee.com/        # 200/301 即通
certbot renew --dry-run                  # 续期回归
```

> **续期坑（2026-12-02 实证）——✅ 当日已根治**：该机原有全局钩子
> `/etc/letsencrypt/renewal-hooks/pre/stop-nginx.sh`（给 gpt/jc 两张 **standalone** 证书让出 :80）。
> 它先停 nginx ⇒ **webroot 型证书（game/studio/sspacee/livekit）的 http-01 必然
> `Connection refused`**，整轮 renew 失败，站点还被停在停的状态
> （实测：dry-run 后 :80/:443 全灭，`nginx -s reload` 报 `invalid PID number "" in /var/run/nginx.pid`，
> 手工 `nginx` 拉起才活）。
>
> **根治步骤（2026-12-02 已在线上执行，全部通过）**：
> 1. `newapi_http.conf`（gpt :80）与 `jc-site-http.conf`（jc :80）各补
>    `location ^~ /.well-known/acme-challenge/ { root /var/www/letsencrypt; }`
>    （改前留 `.bak-<UTC时间戳>`；`nginx -t` 过才 reload，本机 self-test 两域 200）。
> 2. gpt/jc 转 webroot 重签：
>    `certbot certonly --webroot -w /var/www/letsencrypt -d <域> --force-renewal`
>    （renewal conf 里 authenticator 变 webroot + `webroot_map`；新证书 exp 2027-03-02）。
> 3. 三个钩子全部清掉/换掉，原件备份在应用机 `/root/work/le-hook-backups/`：
>    - pre/stop-nginx.sh —— 删除（病根）；
>    - deploy/start-nginx.sh —— 旧钩子调旧路径 `/root/local/nginx` 且是"启动"语义，
>      nginx 在跑时必报 `Address already in use`（gpt 重签时被它拖累报错但签发本身成功）；
>      换成 `/etc/letsencrypt/renewal-hooks/deploy/reload-nginx.sh`（`-t && -s reload`，实测退出 0）；
>    - post/start-nginx.sh —— 兜底钩子，钩子体系已不需要，一并移走。
> 4. 验证：`certbot renew --dry-run` 六张全绿（log: `no renewal failures`），
>    期间 0.5s 轮询 `pgrep -x nginx` 零掉线样本；六站 https 外部 200/301。
>
> ⚠ 遗留提醒：`/root/local/nginx/sbin/nginx`（旧目录）仍在机器上，与 `nginx-1.24.0` 并存，
> 旧钩子调的就是它——以后写任何钩子/脚本一律用 `/root/local/nginx-1.24.0/sbin/nginx`。

## 2. V003 迁移（上新 jar 之前；库在第三台 mysql.sspacee.com:6666）

**✅ 2026-12-02 已执行完毕**：V003/V004/V005 全部跑过，`game_schema_version` 现为
1,2,3,4,5；种子行数实测 36/4/20；`game_match.ticket_fee/ticket_reward` 快照列已加；
审计 integrity 无输出。⚠ 迁移脚本**没有 USE 语句**，mysql 必须带 `-D vpn`
（当日第一遍就是 "No database selected" 挂的）。V003 当时漏记版本号，已补跑登记。

迁移纪律（testserverV `docs/game/migration.md`）：逐条、禁 `--force`、只碰 `game_*`。
在有库访问权限的机器上（照旧例，应用机或网关皆可）：

```bash
mysql -N -B -e "SELECT version_no FROM vpn.game_schema_version ORDER BY version_no"
```

- 含 `3` → 已执行，跳过。
- 只到 `2` →

```bash
mysql --default-character-set=utf8mb4 < vvv-game/src/main/resources/db/game/V003__wechat_bind.sql
mysql -N -B -e "SHOW TABLES FROM vpn LIKE 'game_wechat_bind'"   # 应有 1 行
mysql --default-character-set=utf8mb4 -N -B < vvv-game/src/main/resources/db/game/audit_integrity_checks.sql | awk -F'\t' '$2!=0'   # 应无输出
```

> **✅ 2026-12-02 已核实**：mboot 重发两次后，运行中的 jar 已含 12-01 微信登录/广告
> challenge 与 12-02 运营层代码（冒烟：checkin/venues/闯关 WS 全通）。

## 3. H5 发布（应用机）

**✅ 2026-12-02 已发布**：`deploy-plane-h5.sh` 在应用机跑通（site=d56c7fd8），外部
200；bundle 带 `Cache-Control: public, max-age=31536000, immutable` + gzip；线上
bundle 内含闯关/严格解锁/打卡代码。下面流程留作换机/重发参考。

`deploy-plane-h5.sh`（agent-docs `myproject/plane-duel/deploy/`，服务器副本
`/root/work/deploy-plane-h5.sh`）发布目标 `DST=/home/web/webroot/plane-duel/`，
现按定案要在**应用机**上跑（vhost 的 root 就指它）：

```bash
mkdir -p /home/web/webroot/plane-duel
/root/work/deploy-plane-h5.sh
```

前提：node20 + pnpm（脚本默认 PATH=/usr/local/node20/bin；应用机上装在哪就改哪一行）。
若应用机不方便装 node 工具链，退路是本机：

```bash
cd /tmp/pd-wt/myproject/plane-duel/apps/client && pnpm install && pnpm test && pnpm build:h5
rsync -a --delete dist/ root@64.32.22.150:/home/web/webroot/plane-duel/
```

自检：

```bash
curl -s -o /dev/null -w '%{http_code}\n' https://game.sspacee.com/
curl -s https://game.sspacee.com/vvv/api/game/v1/health
```

缓存/压缩自检（perf spec §B；改过 nginx conf 先 `nginx -t && nginx -s reload`）：

```bash
ASSET=$(ls /home/web/webroot/plane-duel/assets/*.js | head -1 | xargs basename)
curl -s -H 'Accept-Encoding: gzip' -I "https://game.sspacee.com/assets/$ASSET" \
  | grep -i 'content-encoding\|cache-control'
# 期望：content-encoding: gzip 且 cache-control: public, immutable（max-age=31536000）
```

## 4. WS 验证（本机）

**✅ 2026-12-02 已验证**：登录后握手 101；`campaign.state` → 20 关目录；
`campaign.start` → table.state（practice 桌 waiting→in_game）；无 token 被后端拒。

```bash
wscat -c "wss://game.sspacee.com/vvv/api/game/ws"
```

不带 token 被后端拒（收到错误帧/关闭码）= upgrade 通了。直接 TCP 断且无帧 = vhost
里 WS 的 `Upgrade/Connection` 头没生效。

## 5. 后端重发 = mboot（要用 12-01 新代码时；V003 已先行）

**✅ 2026-12-02 已执行**：迁移→mboot ×2 走通（jar 148 MB，coverage 探活 200），
`game.admin.token` 已生成进 secrets（不落仓），admin 面实测：economy 200、
错 token `NOT_AUTHED`、venue 表 36 行。流程留作换机重建参考。

运营层（12-02）合并后重发后端：**线上唯一启动方式是 mboot，绝不手工换 jar**。V004（venue/preset/checkin/审计 + game_match 费用快照列）与
V005（闯关目录/进度）没有自动迁移器，**先手工迁移、后 mboot**（新代码读不到表会整族
UNSUPPORTED，见 protocol.md）。纪律同 §2（`docs/game/migration.md`：逐条、禁 `--force`、只碰 `game_*`；
迁移脚本的种子 INSERT 不是 INSERT IGNORE —— 先看版本号，别重放）。

```bash
# 1) 版本号闸门（同 §2）
mysql -N -B -e "SELECT version_no FROM vpn.game_schema_version ORDER BY version_no"
# 只到 3 → 依次执行（在有库访问权限的机器上，应用机或网关皆可）：
mysql --default-character-set=utf8mb4 < vvv-game/src/main/resources/db/game/V004__operations.sql
mysql --default-character-set=utf8mb4 < vvv-game/src/main/resources/db/game/V005__campaign.sql

# 2) 校验（种子=现常量，行数定死）
mysql -N -B -e "SELECT COUNT(*) FROM vpn.game_venue; SELECT COUNT(*) FROM vpn.game_rule_preset; SELECT COUNT(*) FROM vpn.game_campaign_level;"
# 期望：36 / 4 / 20

# 3) 重发 = mboot（线上唯一启动方式，绝不手工换 jar）
#    mboot（/home/web/bin/mboot，web 用户）：停旧进程 → git pull → mvn -DskipTests clean
#    package → 在 /home/web/webroot/testserverV 启动（-Dsecrets.file=同目录 secrets.properties）
#    → 探活 :8888/api/poetry/v1/coverage。约 2 分钟。
ssh 104 'su - web -c "mboot"'
# 起来后 game 面自检：
curl -s http://127.0.0.1:8888/api/game/v1/health   # errno 0 才算通
```

> 顺序仍是 迁移 → mboot：mboot 自带 git pull，所以上面第 1–2 步的迁移脚本先在有 checkout 的
> 机器上 pull 到最新（服务器 checkout = `/home/web/webroot/testserverV`，web 用户，
> 分支 testjava_springboot），迁完再 mboot。老进程继续跑不受 pull 影响。

**admin 面（§5.3）需要配置一行**：应用机 `secrets.properties` 加

```
game.admin.token=<新生成的随机 token，不落任何文档/仓库>
```

- 没这行 = 整个 `/api/game/v1/admin/**` 一律 `ADMIN_DISABLED`（未配置即关闭，安全默认）；
  热读不重启（`AdminTokenSource` 每请求现读）。
- 生成建议：`openssl rand -hex 32`，只写进 secrets 文件。
- 调用手册：`myproject/plane-duel/docs/ops/admin-api.md`（curl 示例、审计查询）。

V004/V005 先上、mboot 后上也安全：老进程不认这些表（play 代码路径不查它们），
只是运营层没开；反之新代码缺表才报错——所以顺序必须是 迁移 → mboot。

## 6. 小程序（本机 + 微信后台）

1. `apps/mini/src/manifest.json:3` `"appid": ""` → 真实 AppID。
2. 白名单（与 `apps/mini/src/config.ts` 一致）：
   request `https://api.sspacee.com`（现在就能通）、socket `wss://game.sspacee.com`（§1 后通）。
3. 构建上传：

```bash
cd /tmp/pd-wt/myproject/plane-duel
pnpm --filter @plane-duel/mini build:mp-weixin
```

产物 `apps/mini/dist/build/mp-weixin/` → 微信开发者工具上传体验版。

## 7. App（本机）

debug APK 已出：`apps/mobile/build/app/outputs/flutter-apk/app-debug.apk`（152 MB，
广告走 MockAdProvider）。华为机 USB 直连：

```bash
cd /tmp/pd-wt/myproject/plane-duel/apps/mobile && flutter install
```

App 默认端点 = `game.sspacee.com`（api.dart:12 / ws.dart:36）——§1 完成前真机连不上，属预期。
release 出包：`flutter build apk --release --dart-define=AD_PANGLE_APP_ID=…`（ID 只走 dart-define）。

## 8. 广告变现（穿山甲 + 服务器 secrets.properties）

S2S 回调配 `GET https://game.sspacee.com/vvv/api/game/v1/ad/callback`（§1+§5 之后可达）；
secret 进服务器 `secrets.properties`（不入仓）；替换 `adunit-mock` 占位见 store/assets-spec.md。

## 9. 收尾

验收账号 `accept1201` 清理；商店素材/隐私政策占位按 store/ 清单填；
`:8888` 来源收紧（§0 ⚠）。

---

## 与 v1 的差异（为什么重写）

- v1 头号结论"game.sspacee.com 指错机器"**错误作废**：64.32/104.160 同属应用机，
  jar 就在上面跑（health errno 0 实测）。用户定案 DNS 不改。
- v1 的 nginx 块（网关 conf.d + `proxy_pass :8888`）作废：vhost 落**应用机**
  `conf/server/`，配置已在 testserverV 入库（game-sspacee.conf / game-routes-sspacee.conf），
  走每域一张 certbot（certbot-game-sspacee.sh），两步上线。
- 小程序 request 白名单从"game"修正为"api"（config.ts 权威，v1 已改过一次，保持）。
