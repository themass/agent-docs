# 三端齐备（PC / 小程序 / App）+ 全量 UI 重设计 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 按已批准设计落地三端（H5 重设计、uni-app 微信小程序、Flutter App）+ 后端微信登录/绑定、广告 challenge 核销、防漂移用例表，直到全部可跑可测。

**Architecture:** 方案 B——PC=现有 Vue3 H5（apps/client），小程序=uni-app Vue3+Vite（apps/mini，进 pnpm workspace），App=Flutter（apps/mobile，不进 workspace）。后端新增落在 testserverV：wxlogin/wxbind/ad-callback 进 **vvv-link**（GameLoginController 隔壁），challenge/发币进 **vvv-game**（vvv-link 依赖 vvv-game，可直接注入其 bean）。账号表 `vpn.user` 不动，新增链接表 `game_wechat_bind`（V003）。

**Tech Stack:** Java 17 + Spring Boot（testserverV）、Vue3/Vite/vitest（pnpm workspace）、uni-app（mp-weixin）、Flutter 3.x/Dart、MySQL 8（真库 vpn）、Redis（StringRedisTemplate，键纪律 `game:` 前缀）。

**Spec:** `docs/myproject/plane-duel/docs/superpowers/specs/2026-12-01-multiplatform-ui-design.md`（§6.1 token 表为规范值）

## Global Constraints

- 两个仓库分别提交：`testserverV`（无冲突状态，按路径 commit + push origin main）；`agent-docs`（working tree 有 companion-agent 的 UU 冲突文件，**不许碰**——提交一律走 worktree 镜像：`git -C /Users/gqli/work/deepagents/docs worktree add /tmp/pd-wt origin/main` → rsync 改动的 plane-duel 路径进 worktree → 在 worktree 里 add/commit → `git push origin HEAD:main` → 主 checkout `git pull --ff-only origin main`）。
- commit message 结尾：`Co-Authored-By: Claude Code <noreply@anthropic.com>`。
- 微信 AppID/AppSecret、广告 key 一律 `Secrets.get(...)`（secrets.properties，外部文件），**绝不入仓、绝不写进任何 yml/源码**；mock 网关以 "secret 为空 + code 前缀 `mock:`" 触发。
- 新迁移只碰 `game_*` 前缀；`game_wechat_bind` 放 `vvv-game/src/main/resources/db/game/V003__wechat_bind.sql`。
- Redis 新键一律 `game:` 前缀（GameRedisKeys 是落点）。
- 不引入 docker；服务器操作只走 `ssh -i ~/.ssh/id_ed25519_104_deploy -o IdentitiesOnly=yes root@8.217.122.83`（写类操作可能被拦，被拦就交用户执行）。
- token 不进页面 URL；WS 握手沿用 `?vpnToken=`（socket 无法设 header 的平台口径，H5 现状即如此，三端一致）。
- 设计 token 权威 = spec §6.1，三端各写一份 token 文件（CSS 自定义属性 / SCSS 变量 / Dart const），色值逐字照抄。
- 回归底线：`cd /Users/gqli/work/testserverV && mvn -q -pl vvv-game,vvv-link test`；`pnpm -r test`（client 127 例 + shared ~120 例）全绿。
- 默认会话语义 = 单活跃会话（顶号），不改 GameHub sessions 模型。

## Review Focus

1. **WS 握手 Origin**：Origin=`https://servicewechat.com/...` 或任意 `*.servicewechat.com` → 放行；Origin=别的站（如 `https://evil.example`）→ 403；Origin 缺失 + token 有效 → 放行（现状语义保持）。
2. **广告重放**：同一 challenge 第二次核销（App S2S 或小程序 coin.adReward）→ 拒绝且不发币；日上限、净增上限仍生效。
3. **wxbind 抢占**：openid 已绑 user A，user B 再绑 → 明确错误码，绝不把 A 的账号发 token 给 B。
4. **弱信任腿频控**：小程序两次 coin.adReward 间隔 < minIntervalMs 或距 ad.start < minWatchMs → 拒绝。
5. **规则零漂移 + 降级动效**：Dart 与 TS 对同一 `tool/cases/*.json` 断言一致；`prefers-reduced-motion` 下棋盘命中/击沉信息仍完整可见（形状双编码，不靠动画）。

---

# M1 后端（repo: /Users/gqli/work/testserverV）

### Task 1: WS Origin 放行 servicewechat（配置 + 断言）

**Files:**
- Modify: `vvv-link/src/main/resources/bootstrap.yml:69`（allowed-origins 追加两项）
- Test: `vvv-game/src/test/java/com/timeline/game/config/GameWebSocketOriginTest.java`（新建）

**Interfaces:**
- Produces: 现网配置 `game.ws.allowed-origins` 含 `https://servicewechat.com,https://*.servicewechat.com`。代码侧零改动——`GameAutoConfiguration$GameWebSocketConfiguration` 已用 `setAllowedOriginPatterns(...)`（支持通配），只需确认。

- [ ] Step 1: 写失败测试：构造 `GameWebSocketConfiguration`（handler/interceptor 用 null 或简单 stub），反射/断言 registry 收到的 allowedOriginPatterns 数组含 `https://*.servicewechat.com`。若类不可直接测，改为解析 yml 字符串 + 用 Spring 的 `OriginPattern` 匹配 `https://servicewechat.com` 与 `https://foo.servicewechat.com` → true、`https://evil.example` → false 的纯单测。
- [ ] Step 2: 跑 `mvn -q -pl vvv-game test -Dtest=GameWebSocketOriginTest`，确认 FAIL。
- [ ] Step 3: bootstrap.yml 第 69 行 allowed-origins 追加 `,https://servicewechat.com,https://*.servicewechat.com`，注释补一行"小程序真机 socketTask 上报 servicewechat.com Origin；setAllowedOriginPatterns 支持通配，无需自定义拦截器"。
- [ ] Step 4: 重跑测试 PASS；`mvn -q -pl vvv-game,vvv-link test` 全绿。
- [ ] Step 5: commit `feat(game): allow servicewechat.com origin patterns for mini-program sockets`（按路径 add）。

### Task 2: V003 迁移 game_wechat_bind

**Files:**
- Create: `vvv-game/src/main/resources/db/game/V003__wechat_bind.sql`
- Modify: `docs/game/migration.md`（执行顺序加 V003 行 + 真库执行说明）

- [ ] Step 1: 写 DDL（只用 MySQL 5.6 子集写法）：

```sql
CREATE TABLE IF NOT EXISTS game_wechat_bind (
  id BIGINT AUTO_INCREMENT PRIMARY KEY,
  user_id BIGINT NOT NULL,
  openid VARCHAR(64) NOT NULL,
  unionid VARCHAR(64) DEFAULT NULL,
  bound_at BIGINT NOT NULL COMMENT 'epoch ms',
  UNIQUE KEY uk_openid (openid),
  KEY idx_user_id (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
```

- [ ] Step 2: 真库执行（SSH；被拦则把命令交用户）：`mysql --default-character-set=utf8mb4` 灌该文件，再 `SHOW TABLES LIKE 'game_wechat_bind'` 确认。
- [ ] Step 3: migration.md 加 V003 条目与"已执行 2026-12-01"记录；commit `feat(game): V003 game_wechat_bind link table`。

### Task 3: WxMiniClient（code2session + mock 网关）

**Files:**
- Create: `vvv-link/src/main/java/com/timeline/vpn/wxapi/WxMiniClient.java`
- Test: `vvv-link/src/test/java/com/timeline/vpn/wxapi/WxMiniClientTest.java`

**Interfaces:**
- Produces:
  - `record WxSession(String openid, String unionid, String errmsg) {}`（失败时 openid==null）。
  - `WxSession code2session(String code)`——真实路径 GET `https://api.weixin.qq.com/sns/jscode2session?appid=&secret=&js_code=&grant_type=authorization_code`（HttpClient5，已在 vvv-link 依赖里）；appid/secret 取 `Secrets.get("wechat.mini.appid")` / `("wechat.mini.appsecret")`。
  - **mock 网关**：secret 为空且 code 以 `mock:` 开头 → `openid = "mock_" + code.substring(5)`，unionid=null。secret 为空且 code 不是 mock: → 返回失败 errmsg="wechat appid/secret not configured"。

- [ ] Step 1: 写失败测试：mock 网关分支（`new WxMiniClient()` 在 test JVM 无 secrets.properties → `code2session("mock:abc123")` 得 openid=`mock_abc123`；`code2session("bad")` openid==null）。
- [ ] Step 2: 确认 FAIL；Step 3: 实现（JSON 解析用仓内 `JsonUtil`；HTTP 超时 5s）；Step 4: PASS；Step 5: commit `feat(game): wx mini-program code2session client with mock gateway`。

### Task 4: WxBindDao + wxlogin / wxbind 控制器

**Files:**
- Create: `vvv-link/src/main/java/com/timeline/vpn/dao/db/WxBindDao.java`（+ MyBatis XML 若仓内 UserDao 用 XML，照 UserDao 同款样式）
- Create: `vvv-link/src/main/java/com/timeline/vpn/web/controller/api/WxAuthController.java`
- Test: `vvv-link/src/test/java/com/timeline/vpn/web/controller/api/WxAuthControllerTest.java`

**Interfaces:**
- Consumes: Task 3 `WxMiniClient.code2session`；`CacheService.putUser(UserPo)`；`UserService.reg(UserRegForm, BaseQuery)`；GameLoginController 同款 `buildBaseQuery(HttpServletRequest)`（复制该私有方法，注释指明同族）。
- Produces（HTTP 契约，明文 JSON，与 GameLoginController 同皮：`JsonResult` 覆写 getData 出明文）：
  - `POST /api/game/v1/wxlogin` body `{code, nickname?}` → data `{token, name}`；openid 无绑定 → 先建最小 user：`name = "wx_" + openid 前 8 位`（撞 uk_name 再后缀 1–9）、pwd 随机 32 字符、email 空，走 `userService.reg(form, baseQuery)`；再 `userService.login(baseQuery, name, randomPwd, null)` 拿 token。有绑定 → `UserDao` 按 user_id 取 UserPo → `cacheService.putUser` 发 token（不校验 pwd）。
  - `POST /api/game/v1/wxbind` header `Vpn-Token` → `cacheService.getUser(token)` 解当前 user；openid 已绑**他人** → `errno=ERRNO_PARAM, msg="该微信已绑定其他账号"`；已绑自己 → errno 0 幂等；否则 insert。
  - `WxBindDao`：`insert(long userId, String openid, String unionid, long boundAtMs)`、`findByOpenid(String openid)`（返回 `record WxBindPo(long id, long userId, String openid, String unionid, long boundAtMs)`）、`findByUserId(long userId)`。
- DAO 层测试用 H2 跑 V003 DDL（照 `vvv-game/.../GamePersistenceH2Test` 的 H2 建法；vvv-link 若无 H2 test 依赖，加 test-scope h2）。控制器测试：mock WxMiniClient/CacheService/UserService（仓里若无 mockito-core test 依赖则加 test-scope mockito-core，注释说明）。

- [ ] Step 1: 失败测试：①`wxlogin` mock code → 200，data.token 以 `token_` 开头（假 cacheService 回 `token_test`）；②openid 已绑 user 1，user 2 wxbind → 返回"已绑定其他账号"；③重复 wxbind 同一 user → errno 0 且 DAO 不重复 insert。
- [ ] Step 2: FAIL；Step 3: 实现 DAO + 控制器（错误分支 try/catch 与 GameLoginController 同构，中文文案）；Step 4: PASS + `mvn -q -pl vvv-link test` 全绿；Step 5: commit `feat(game): wxlogin/wxbind endpoints on game_wechat_bind`。

### Task 5: 广告 challenge 核销（vvv-game 腿）

**Files:**
- Create: `vvv-game/src/main/java/com/timeline/game/service/GameAdService.java`
- Modify: `vvv-game/src/main/java/com/timeline/game/realtime/GameRedisKeys.java`（加 `adChal(userId)` = `game:ad:chal:<userId>`、`adLast(userId)` = `game:ad:last:<userId>`）
- Modify: `vvv-game/src/main/java/com/timeline/game/protocol/GameCmd.java`（加 `AD_START("ad.start")`）、`GameEvt.java`（加 `AD_CHALLENGE("ad.challenge")`）、`GameErrorCode.java`（加 `AD_CHALLENGE_INVALID`、`AD_TOO_FAST`）
- Modify: `vvv-game/src/main/java/com/timeline/game/service/GameHub.java`（AD_START 分支；重写 COIN_AD_REWARD 分支）
- Modify: `vvv-link/src/main/resources/bootstrap.yml`（game: 下加）

```yaml
  ad:
    requireCallback: true    # prod 口径：coin.adReward 走弱信任腿（challenge 时序 + 频控）
    minWatchMs: 10000        # ad.start 到领取的最小间隔（视频不可能比这短）
    minIntervalMs: 60000     # 两次弱信任发币的最小间隔
```

（bootstrap-local.yml 里 `game.ad.requireCallback: false` 保 dev 直发老行为。）

**Interfaces:**
- Produces:
  - `GameAdService(StringRedisTemplate redis, long minWatchMs, long minIntervalMs)`：
    - `record StartResult(String challenge, long expiresAtMs) {}`；`StartResult start(long userId, String adRef, long nowMs)` — SETEX `adChal(userId)` 值 `"<challenge>:<adRef>:<atMs>"`，TTL 300s，challenge 为 `AuthUtil`-无关的 24 字符随机 Base64URL（`java.util.UUID` 两段拼接即可）。
    - `record RedeemResult(boolean ok, long atMs) {}`；`RedeemResult redeem(long userId, String challenge)` — GET，比对首段，命中则 DELETE（单次性），返回 ok 与 atMs。
    - `boolean weakIntervalOk(long userId, long atMs, long nowMs)` — `now-atMs >= minWatchMs && now - lastWeak(userId) >= minIntervalMs`，通过后 SET `adLast(userId)=now`。
  - GameHub：`AD_START` → `adService.start(...)` → `send(session, GameEvt.AD_CHALLENGE, seq, node{challenge, expiresInMs:300000})`。
  - GameHub `COIN_AD_REWARD`：
    - `requireCallback=false`（dev）→ 现行为（直调 `profiles.adReward`）不变。
    - `requireCallback=true` → data 里 `challenge` 必带且 `redeem` 成功，否则 `error(..., AD_CHALLENGE_INVALID)`；再 `weakIntervalOk` 不过 → `error(..., AD_TOO_FAST)`；然后 `profiles.adReward` → `coins.now`（与现状同）。
  - `public void pushAdCoins(String playerId, int granted, int balance, int seq)` — GameHub 公开方法，内部 `sendToPlayer(playerId, GameEvt.COINS_NOW, seq, HubOutbound.coinsNowNode(...))`（供 Task 6 的 HTTP 回调腿推 WS）。
  - GameAutoConfiguration：注册 `GameAdService` bean（读 `game.ad.*` @Value），GameHub 构造参数注入；`requireCallback` 同样 @Value 进 GameHub。

- [ ] Step 1: 失败测试（GameAdService + GameHub 两支）：
  - `GameAdServiceTest`：start→redeem 成功一次；同 challenge 再 redeem → ok=false；weakIntervalOk 时序断言（minWatch 内 false、minInterval 内 false、通过后写 adLast）。Redis 用 Mockito mock `StringRedisTemplate`/`ValueOperations`（缺 mockito-core test 依赖就加）。
  - `GameHubTest` 加两例：`coin.adReward` 无 challenge（requireCallback=true）→ AD_CHALLENGE_INVALID 且不发币；`ad.start` → 收到 `ad.challenge` 事件。
- [ ] Step 2: FAIL；Step 3: 实现；Step 4: `mvn -q -pl vvv-game test` PASS；Step 5: commit `feat(game): ad challenge issue + weak-trust redeem with frequency gates`。

### Task 6: ad/callback 核销端点（vvv-link 腿，S2S 验签）

**Files:**
- Create: `vvv-link/src/main/java/com/timeline/vpn/web/controller/api/AdCallbackController.java`
- Create: `vvv-link/src/main/java/com/timeline/vpn/wxapi/AdSignVerifier.java`（interface）+ `PangleSignVerifier.java` + `MockSignVerifier.java`
- Test: `vvv-link/src/test/java/com/timeline/vpn/web/controller/api/AdCallbackControllerTest.java`

**Interfaces:**
- Consumes: vvv-game `GameAdService.redeem`、`GameProfileService.adReward`、`GameHub.pushAdCoins`（vvv-link pom 已依赖 vvv-game；bean 经 `ObjectProvider` 注入，game 模块未装载时回 errno）。
- Produces: `GET /api/game/v1/ad/callback`（无 token 鉴权——调用方是广告平台服务器；靠验签）。参数：`user_id`（即我们发 ad.start 时随 SDK extra 带出的平台 userId）、`challenge`（SDK extra 字段原样回传）、`trans_id`、`sign`。
  - `AdSignVerifier.verify(Map<String,String> params) → boolean`。
  - `MockSignVerifier`：`Secrets.get("ads.s2s.secret")` 为空时启用，规则 `sign == "mock"` 且参数齐全。
  - `PangleSignVerifier`：secret 存在时启用，规则 = `md5(secret + ":" + trans_id + ":" + user_id + ":" + challenge)`——**注释标明**：穿山甲真实签名口径拿到广告平台 key 后按其后台文档改这一个文件（本期无 key，mock 为准）。
  - 流程：verify → `adService.redeem(userId, challenge)` 失败 → 回 `{errno:0}`（幂等：已核销/重放不报错但**不再发币**，防平台重试打日志噪音）→ 成功 → `profiles.adReward(userId, now)` → `hub.pushAdCoins(String.valueOf(userId), granted, balance, 0)` → 回 errno 0。
- [ ] Step 1: 失败测试：mock 验签下 ①首次 callback → adReward 被调一次 + pushAdCoins 一次；②同 challenge 二次 → adReward 不再被调；③sign 错 → 不调 redeem。
- [ ] Step 2: FAIL；Step 3: 实现；Step 4: `mvn -q -pl vvv-link test` PASS；Step 5: commit `feat(game): server-side ad callback with one-time challenge redemption`。

### Task 7: 后端文档（api.md / protocol.md）

**Files:** Modify: `docs/game/api.md`（wxlogin/wxbind/ad-callback 三端点 + `game.ad.*` 配置表）、`docs/game/protocol.md`（`ad.start` cmd 与 `ad.challenge` evt；`coin.adReward` data 加 `challenge` 字段说明两套信任模型）

- [ ] Step 1: 按 Task 4–6 实现原样写文档（请求/响应样例用 mock 网关值，不含真密钥）；Step 2: commit `docs(game): wx auth + ad challenge protocol`。

---

# M2 H5 UI 重设计（repo: agent-docs，apps/client）

所有任务共用：改完跑 `pnpm -C /Users/gqli/work/deepagents/docs/myproject/plane-duel -r test` 必须全绿；视觉改动用 preview 面板（launch.json `plane-login-dev`，端口 5199）截图核对；提交走 Global Constraints 的 worktree 镜像协议。

### Task 8: token 文件 + 全局样式重写

**Files:** Modify: `apps/client/src/styles.css`（`--pd-*` 自定义属性逐字照 §6.1；海面渐变、网格线、两层阴影、1px 内描边）、`apps/client/index.html`（Google Fonts：Rajdhani 500/600/700 + Figtree 400/500/600；`<link>` preconnect）

- [ ] Step 1: styles.css 重写：§6.1 全部 12 个色 token + 海面 `#101828→#0c1320` + `rgba(255,255,255,.06)` 网格；间距阶 4/8/12/16/24/32、圆角 12/10/4/999 变量；按钮/卡片/输入框基础类按新 token；`prefers-reduced-motion` 全局块（动画 duration→0.01ms）。旧类名保留兼容，视图渐进替换。
- [ ] Step 2: `pnpm -r test` 绿；preview 截图登录页，对照 §6.1 色板；Step 3: commit `feat(client): planeduel design tokens`。

### Task 9: 登录屏（scramble 标题）

**Files:** Create: `apps/client/src/components/ScrambleTitle.vue`（props：`text: string`，逐字解密动画，reduced-motion 直切静态；纯逻辑导出 `scrambleFrame(text, t): string` 便于单测）；Modify: `apps/client/src/views/Login.vue`（token 化重排：标题 scramble + 登录卡 + "绑定微信说明"文案位）

- [ ] Step 1: 失败测试 `apps/client/src/components/scramble.test.ts`：`scrambleFrame('飞机对决', 0)` 全掩码字符、末帧（t≥时长）== '飞机对决'、掩码字符集不含中文。
- [ ] Step 2: FAIL → Step 3: 实现 → Step 4: PASS → Step 5: preview 截图 → Step 6: commit `feat(client): login screen with scramble title`。

### Task 10: 大厅（段位卡 + 主按钮 + 专区卡 + 金币条）

**Files:** Modify: `views/Lobby.vue`、`components/RankCard.vue`、`components/CoinBar.vue`、`components/RoomList.vue`

- [ ] Step 1: 按 §6.5 信息架构重排：段位卡（Rajdhani tabular 数字）+ "开始对决"主按钮（按压缩放 0.97 + 光泽扫过两态）+ 四专区卡 + 顶部金币条；全部走 token；Step 2: vitest 绿 + preview 截图；Step 3: commit `feat(client): lobby redesign`。

### Task 11: 专区 + 排队（雷达扫描）

**Files:** Modify: `views/Zone.vue`；Create: `apps/client/src/components/RadarSweep.vue`（内联 SVG 弧线旋转动画，`role="img" aria-label="正在匹配"`，reduced-motion 静态）

- [ ] Step 1: 排队态在棋盘缩略图上跑雷达扫描（1.2s/圈）；`queue.waiting/humansNeeded` 文案 token 化；Step 2: 测试绿 + 截图；Step 3: commit `feat(client): zone queue radar sweep`。

### Task 12: 等候室 + 摆放屏

**Files:** Modify: `views/WaitingRoom.vue`、`views/Place.vue`、`place-model.ts`（只动样式钩子，不动逻辑）

- [ ] Step 1: 座位卡/房号 chip(999) / 机身拖拽高亮 accent；Step 2: `place-model` 既有测试保持绿 + 截图；Step 3: commit `feat(client): waiting room and placement redesign`。

### Task 13: 对局棋盘 Canvas 层 + 共享 fx 数学

**Files:** Create: `packages/shared/src/fx.ts`（纯数学，无 DOM：`rippleFrames(tMs): {r:number,alpha:number}[]` 3 层同心圆 200ms；`spawnParticles(x,y,count): Particle[]` 20–40 粒 + `stepParticles(list, dtMs): Particle[]` 重力衰减 600ms；Particle={x,y,vx,vy,life}）、`packages/shared/src/index.ts` 导出；Create: `apps/client/src/components/BoardCanvas.vue`（Canvas2D：海面渐变+网格+命中环/击沉X/未中点 双编码 + fx 层，props=BoardModel 只读）；Modify: `views/DuelPlay.vue`、`views/MeleePlay.vue`（BoardGrid 变透明点击热区+aria，视觉由 BoardCanvas 承担）、`apps/client/src/fx/fx.ts`（触发 ripple/particles 接到 BoardCanvas 事件）

- [ ] Step 1: 失败测试 `packages/shared/src/fx.test.ts`：rippleFrames 首帧 r=0 alpha=1、末帧 alpha=0、时长 200ms 内帧数>2；stepParticles 600ms 后 life≤0 且 y 单调受重力；spawnParticles 数量∈[20,40]。
- [ ] Step 2: FAIL → Step 3: 实现（Canvas 每格语义双编码：hit=环、kill=X、miss=点——Review Focus #5）→ Step 4: `pnpm -r test` 全绿 → Step 5: preview 里跑一局截图（命中/未中态）→ Step 6: commit `feat: canvas board layer + shared fx math`。

### Task 14: 结算翻牌 + 金币反馈

**Files:** Modify: `components/ResultSheet.vue`（逐名翻牌 120ms/名 stagger；`prefers-reduced-motion` 直列）、`components/CoinSheet.vue`

- [ ] Step 1: 翻牌动效 + coinFlash 金币行；Step 2: vitest 绿 + 截图；Step 3: commit `feat(client): split-flap result sheet`。

### Task 15: 档案屏 + 金币明细

**Files:** Modify: `components/ProfileSheet.vue`、`components/RankListSheet.vue`、`components/SeatList.vue`

- [ ] Step 1: 账本列表 token 化（entryKey reason 图标：login/game/ad 三型）；Step 2: 绿 + 截图；Step 3: commit `feat(client): profile and coin ledger redesign`。

### Task 16: 九屏走查 + reduced-motion 验收

- [ ] Step 1: `pnpm -C apps/client dev`（preview 面板）逐屏截图：登录/大厅/专区+排队/等候/摆放/决斗/结算/档案/金币；Step 2: `prefers-reduced-motion` 仿真（preview_resize colorScheme+CSS 覆写或 devtools emulation 不可用时注入 `* {animation:none!important}` 断言信息可见）；Step 3: 截图存 `docs/superpowers/plans/screenshots-h5/`（plane-duel 目录内）；Step 4: commit `docs(client): 9-screen visual walkthrough`。

---

# M3 微信小程序（repo: agent-docs，apps/mini 新建）

### Task 17: uni-app 脚手架进 workspace

**Files:** Create: `apps/mini/{package.json,vite.config.ts,tsconfig.json,src/{main.ts,App.vue,pages.json,manifest.json},src/styles/tokens.scss}`

- [ ] Step 1: `package.json` deps：`@dcloudio/uni-app`、`@dcloudio/uni-mp-weixin`、`@dcloudio/vite-plugin-uni`（同一稳定版，如 3.0.0-4060620250520001 系——以 `npm view @dcloudio/uni-app version` 当日稳定版为准）、`@plane-duel/shared: workspace:*`；scripts：`dev:mp-weixin` / `build:mp-weixin` / `test: vitest run`。manifest.json：`mp-weixin.appid` 填 `"touristappid"`（游客调试位，真 AppID 到手换），`urlCheck:false` 仅 dev。
- [ ] Step 2: `pnpm install --frozen-lockfile` 会锁失败 → 先 `pnpm install`（lockfile 更新一并提交）；`pnpm -C apps/mini build:mp-weixin` 出 `dist/build/mp-weixin`。
- [ ] Step 3: commit `feat(mini): uni-app scaffold in workspace`。

### Task 18: net 适配层（storage / socket / api）

**Files:** Create: `apps/mini/src/net/{storage-mp.ts,socket-mp.ts,api-mp.ts,store.ts}`（store.ts 从 apps/client/src/net/store.ts 复制改 import）、`apps/mini/src/config.ts`（`API_BASE='https://api.sspacee.com/vvv'`、`WS_URL='wss://game.sspacee.com/vvv/api/game/ws'`——域名按 spec §5.5，注释标备案白名单前提）

**Interfaces:**
- Produces:
  - `storage-mp.ts`：`getItem/setItem/delItem`（uni.getStorageSync 包装）。
  - `socket-mp.ts`：`connectMpSocket(url, token): SocketHandle`——`uni.connectSocket(url + '?vpnToken=' + token)`（token 走 query：微信 socketTask 不能自定义 header，与 H5 同口径），指数退避重连 1s→8s，信封协议与 client/socket.ts 一致（直接移植其 cmd/evt 映射）。
  - `api-mp.ts`：`wxLogin(code): {token,name}`、`login(name,pwd)`、`wxbind(token, code)`——`uni.request` 到 `${API_BASE}/api/game/v1/...`，明文 JsonResult（后端这条路径本来就不加密）。
- [ ] Step 1: 写失败测试 `apps/mini/src/net/store.test.ts`：直接对复制来的 store 跑 apps/client 现有 store 用例中至少 10 例（消息进→状态出），import `@plane-duel/shared`。socket-mp 用 fake uni 对象测 URL 拼 token、重连计数。
- [ ] Step 2: FAIL → Step 3: 移植实现 → Step 4: PASS + `pnpm -r test` 全绿；Step 5: commit `feat(mini): net adapters (storage/socket/api) reusing shared`。

### Task 19: 登录页（微信一键 + 绑定已有账号）

**Files:** Create: `apps/mini/src/pages/login/login.vue`

- [ ] Step 1: `wx.login()` → code → `wxLogin(code)`；失败兜底"用户名+密码登录并绑微信"表单（login 成功后 `wxbind`）；mock 网关口径写进注释（无 AppID 时 code=mock:xxx）。
- [ ] Step 2: build 通过；commit `feat(mini): wx one-tap login with bind fallback`。

### Task 20: 大厅 / 专区 / 等候 / 摆放 四页

**Files:** Create: `apps/mini/src/pages/{lobby/lobby.vue,zone/zone.vue,waiting/waiting.vue,place/place.vue}`；pages.json 更新（tabBar 3：对决/档案/更多 —— 更多页并入档案页的入口区）

- [ ] Step 1: 手写 WXML/SCSS 按 §6.5/§6.6（tokens.scss 从 §6.1 逐字抄；字体：中文系统字体 + 数字 `wx.loadFontFace` Rajdhani woff2，失败静默回退）；雷达扫描 CSS 版。
- [ ] Step 2: `build:mp-weixin` 通过；commit `feat(mini): lobby/zone/waiting/place screens`。

### Task 21: 对局 + 结算 + 档案/金币 三页（canvas 2d 棋盘）

**Files:** Create: `apps/mini/src/pages/{duel/duel.vue,result/result.vue,me/me.vue,coins/coins.vue}`

- [ ] Step 1: duel 用 `<canvas type="2d">` + `packages/shared` fx.ts（同一数学）；语义双编码同 H5；result 翻牌 CSS 版；me/coins 列表 token 化。
- [ ] Step 2: `build:mp-weixin` 通过 + `pnpm -r test` 绿；Step 3: commit `feat(mini): duel/result/me/coins screens`。

### Task 22: 小程序广告腿（流量主弱信任）

**Files:** Create: `apps/mini/src/ads/rewarded.ts`；Modify: coins.vue

- [ ] Step 1: `wx.createRewardedVideoAd({adUnitId: <config.ts 常量，占位 'adunit-mock'>})`；close 事件 `isEnded` → WS `ad.start {adRef}` 先发（拿到 challenge 再播）→ 播完 `coin.adReward {challenge}`；服务端已有时序/频控（Task 5）。adUnitId 真值到手后填 config，注释标明。
- [ ] Step 2: 单测 rewarded 状态机（mock wx 对象：未看完 close → 不发 reward）；插屏（流量主 interstitial）只在 result→返回大厅 触发且本地频控 ≥3 局 && ≥5min（`wx.createInterstitialAd`，计数存 storage-mp）；Step 3: commit `feat(mini): rewarded video weak-trust flow + interstitial gating`。

---

# M4 规则防漂移 + Flutter App（repo: agent-docs，apps/mobile）

### Task 23: Flutter SDK 就位

- [ ] Step 1: `brew install --cask flutter`（后台跑，超时 10 分钟级）；`flutter --version` 出现 3.x stable。失败则 `git clone https://github.com/flutter/flutter -b stable` 到 `~/flutter` 并加 PATH。
- [ ] Step 2: `flutter doctor` 记录（Android SDK 缺失不阻塞：验证以 `flutter analyze` + `flutter test` 为准，APK 构建交用户在有 SDK 机器上做，写进 docs）。

### Task 24: tool/export-cases 用例表

**Files:** Create: `tool/export-cases/index.mjs`（Node，import `packages/shared` 经 tsx 或编译：用 `pnpm --filter @plane-duel/shared exec tsx` 风格，若无 tsx 依赖则加 devDep `tsx` 到 workspace 根）、Create: `tool/cases/rules.json`（生成物，提交进 repo）、Modify: 根 `package.json`（script `"parity": "node tool/export-cases/index.mjs && cd apps/mobile && flutter test test/rules_parity_test.dart"`）

**Interfaces:**
- Produces `tool/cases/rules.json`：`{version:1, cases:[{id, fn:"place|resolveShot|rankChange|rollDaily|sanitizeNickname", input:{...}, expect:{...}}]}`——place：合法/越界/重叠机身若干；resolveShot：hit/miss/sunk 序列；rankChange：升星/降级/MMR；rollDaily：日切/上限；每条 TS 断言一次通过才导出。Dart 侧读同一文件驱动断言。
- [ ] Step 1: 写 index.mjs（用例内联在脚本里，先断言 TS 再写 JSON）；`node tool/export-cases/index.mjs` 生成，git 可见 diff。
- [ ] Step 2: commit `feat(tool): rules case table export`。

### Task 25: Flutter 工程 + Dart 规则移植

**Files:** Create: `apps/mobile/`（`flutter create --org com.sspacee --platforms android,ios --project-name plane_duel apps/mobile`）；`apps/mobile/lib/rules/{rules.dart,rank.dart,coins.dart,ruleset.dart,placement.dart,nickname.dart,types.dart}`（与 packages/shared/src/*.ts 一一对应，函数名驼峰直译）；`apps/mobile/test/rules_parity_test.dart`（读 `../../tool/cases/rules.json`，按 fn 分派到 Dart 函数，逐 case expect）

- [ ] Step 1: 先写 parity 测试（读 JSON、fn 分派 switch、Dart 未实现 → FAIL）；Step 2: 移植 Dart（types.dart 定义 Plane/Shot/Board 等 record/class）；Step 3: `pnpm parity` 全绿（TS 导出 + Dart 断言）；Step 4: commit `feat(mobile): dart rules port verified against shared case table`。

### Task 26: Flutter 网络层 + 状态机

**Files:** Create: `apps/mobile/pubspec.yaml` 加 `web_socket_channel`、`dio`、`flutter_secure_storage`；`lib/net/{api.dart,ws.dart,store.dart}`（store 直译 apps/client store.ts 的纯归约，ChangeNotifier）

- [ ] Step 1: 失败测试 `test/store_test.dart`：喂 apps/client store 同款 ServerMessage JSON → 状态断言 ≥8 例；`test/ws_test.dart`：url 拼 `?vpnToken=`、断线重连退避（fake channel）；Step 2: 实现 → Step 3: `flutter test` 绿；Step 4: commit `feat(mobile): ws/http/store layers`。

### Task 27: 主题 + 九屏

**Files:** Create: `lib/theme.dart`（§6.1 全部色值 Dart const：`pdBgBody=0xFF0A0F1E …`、间距阶、圆角）、`lib/screens/{login,lobby,zone,waiting,place,duel,result,me,coins}_screen.dart`、`lib/widgets/{scramble_title,radar_sweep,split_flap,coin_bar,rank_card}.dart`

- [ ] Step 1: MaterialApp Material3 dark + theme.dart；逐屏实现（对照 §6.5 底部导航 3 tab）；Step 2: `flutter analyze` 零 error；widget test：登录屏 pump、大厅出现"开始对决"文本；Step 3: commit `feat(mobile): planeduel theme and 9 screens`。

### Task 28: 棋盘 CustomPainter + 粒子/触觉

**Files:** Create: `lib/widgets/board_painter.dart`（海面渐变+网格+双编码 marks）、`lib/fx/particles.dart`（自绘粒子，与 shared fx 同数学——把 tool/cases 加 `fxStep` 用例组：spawnParticles 数量区间 + stepParticles 衰减，TS/Dart 双跑）、Modify: duel_screen（AnimationController 驱动、`HapticFeedback.mediumImpact()` 击沉同拍）

- [ ] Step 1: export-cases 加 fxStep 用例 + Dart parity 断言；Step 2: 实现 painter；Step 3: `pnpm parity` + `flutter test` 绿；golden 测试可选（首跑 `--update-goldens` 存基线）；Step 4: commit `feat(mobile): canvas board painter + haptics`。

### Task 29: App 广告腿（challenge→S2S mock→push）

**Files:** Create: `lib/ads/ad_service.dart`（abstract：`Future<AdResult> showRewarded(String adRef)`；实现 `MockAdProvider`（开发用，直接模拟"看完"）与 `PangleAdProvider`（MethodChannel 占位 `com.sspacee.planeduel/ads`，app id 走 `--dart-define=AD_PANGLE_APP_ID`，不写死））；coins screen 接 WS `ad.start` + 注释：S2S 由平台直连 `POST /api/game/v1/ad/callback`，App 端只等 WS `coins.now`。

- [ ] Step 1: test：showRewarded(mock) → 状态回调 ended；插屏 `showInterstitial()` 仅 result→lobby 触发，客户端频控计数（≥3 局 && ≥5min，计数存 SharedPreferences——逻辑放 `lib/ads/interstitial_gate.dart` 纯函数便于单测）；对局内任何路径不得调用（gate 拒绝 duel phase）。Step 2: `flutter analyze`+`test` 绿；Step 3: commit `feat(mobile): rewarded-ads abstraction (pangle bridge stub) + interstitial gate`。

---

# M5 上架就绪与文档（repo: agent-docs，plane-duel/docs + store/）

### Task 30: store/ 目录：检查表 + 隐私政策模板 + 素材规格

- [ ] Step 1: Create `store/checklist-{mini,android,ios}.md`（照 spec §八逐行展开为可勾选）、`store/privacy-policy-{zh,en}.md`（模板：采集项=设备信息/广告 ID，用途，三方 SDK 清单占位）、`store/assets-spec.md`（图标 108/144/512/1024、截图规格）。本期不做美术资产本体（无美术授权），规格+占位说明。
- [ ] Step 2: commit `docs(store): launch checklists and privacy templates`。

### Task 31: 部署/运维文档更新

- [ ] Step 1: `deploy/README`（或 plane-duel docs）补：后端重发时 systemd vvv-link 收编提醒、`game.ad.*` 新配置、小程序合法域名白名单步骤、`deploy-plane-h5.sh` 不需为 mini/mobile 改动（只 build client）的说明；Step 2: commit `docs(deploy): multiplatform rollout notes`。

### Task 32: 总验收清单执行

- [ ] Step 1: `mvn -q -pl vvv-game,vvv-link test`、`pnpm -r test`、`pnpm parity`、`flutter test`、`flutter analyze` 五条命令输出贴进最终汇报；Step 2: 三端 9 屏截图（H5 preview；mini 以 `build:mp-weixin` 成功 + 页面源码走查替代（本机无微信开发者工具则记录为交用户验证项）；Flutter 以 widget 截图/golden 替代）；Step 3: commit `docs: acceptance run record`。

---

## 执行顺序与并行性

M1（后端）→ M2（H5）可并行（不同仓库不同文件）；M3 依赖 M1 的 wxlogin 契约（Task 4 完成即可开工）；M4 的 Task 24（case table）不依赖任何端，可最先跑；Flutter SDK 安装（Task 23）长耗时，开局就后台启动。全部任务完成前不碰 agent-docs 的 companion-agent UU 文件。
