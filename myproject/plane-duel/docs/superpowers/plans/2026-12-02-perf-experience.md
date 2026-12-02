# 深度优化（perf-experience）实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 按 spec `docs/superpowers/specs/2026-12-02-perf-experience-design.md` 落地五刀：字体自托管、nginx 缓存/压缩、倒计时免疫设备时钟偏移、/health 去 DB 真查、RTT 度量工具。

**Architecture:** 前端（H5/小程序）把渲染阻塞外链换成打包字体；服务端在**事件信封层**统一加 `serverNowMs`（加性字段，旧端忽略即可），三端 socket 层各校准一个 `ClockSync`（shared/TS 一份，Dart 手抄端口一份），倒计时组件用校准后的 now。nginx 只改 testserverV 仓库文件，由运维在两机执行。

**Tech Stack:** Vue3+Vite（apps/client）、uni-app（apps/mini）、Flutter（apps/mobile，手写 Dart 端口——**不吃 packages/shared**）、Java 21 Spring（testserverV vvv-game）、共享 TS 纯函数（packages/shared）、nginx 1.24。

**Spec:** `myproject/plane-duel/docs/superpowers/specs/2026-12-02-perf-experience-design.md`

## Global Constraints

- 两仓提交纪律：agent-docs 镜像 `/tmp/pd-wt`（前缀 `myproject/plane-duel/`，`git push origin HEAD:main`）；后端 testserverV 分支 `testjava_springboot` 按路径提交 + `git push origin testjava_springboot`。commit message 尾行 `Co-Authored-By: Claude Code <noreply@anthropic.com>`。
- mvn 真实跑测试必须 `-DskipTests=false`（根 pom 默认 skip）。
- 新文件不得含真实连接串/密钥；度量工具 token 只从环境变量读，绝不回显。
- 协议改动只做**加性**（旧客户端必须能忽略）；parity 64 例必须保持绿。
- 设计红线不变：页面不挂 api 域、token 不进 URL。

## Review Focus（spec 隐含、任务测试必须钉住的输入）

1. **旧 jar（无 serverNowMs）+ 新客户端**：信封缺字段 → ClockSync 不更新、offset=0，倒计时与今天完全一致（不得 NaN/负数）。
2. **极端设备时钟偏移（±30min）+ 少量乱序样本**：median-of-5 后显示秒数仍与服务器一致（±1s）。
3. **重连**：ClockSync 样本跨连接保留（服务器时间不变，样本继续有效）；新连接首帧即可校准。
4. **字体不可用（打包失败/低端机）**：`font-display: swap` + 回退栈 + size-adjust，首屏不阻塞、不跳版（CLS 肉眼核对截图）。
5. **DB 宕时 /health**：ping 腿异常必须把 mysql 报 false（rankList 的 try/catch 语义不丢）。

---

### Task 1: 字体自托管（H5 首屏去外链）

**Files:**
- Modify: `apps/client/index.html`（删 Google Fonts `link`×3，含 preconnect）
- Modify: `apps/client/package.json`（+`@fontsource/rajdhani`、`@fontsource/figtree`）
- Modify: `apps/client/src/main.ts`（import 四个字重 CSS）
- Test: 无新单测；`pnpm build:h5` 产物 grep + dist 字体存在性为验证

**Interfaces:**
- Produces: dist 自包含字体；`--font-display/--font-body` 变量不变（styles.css 不动栈）。

- [ ] Step 1: `pnpm --filter @plane-duel/client add @fontsource/rajdhani @fontsource/figtree`
- [ ] Step 2: index.html 删除 3 个 googleapis 标签；main.ts 追加：
  `import '@fontsource/rajdhani/600.css'`、`'@fontsource/rajdhani/700.css'`、`'@fontsource/figtree/400.css'`、`'@fontsource/figtree/600.css'`（500 权重现网未用，不打包——我的定夺）。
- [ ] Step 3: `pnpm build:h5`；验证 `grep -r "googleapis\|gstatic" dist/` 无输出；`ls dist/assets/*.woff2` ≥4 个；`pnpm test`（client）仍绿。
- [ ] Step 4: preview 起 H5，screenshot 对比字体观感（标题/倒计时仍是 Rajdhani 风）+ `preview_inspect` 确认 computed font-family。
- [ ] Step 5: Commit（pd-wt）："perf: H5 字体自托管，拆掉渲染阻塞的 Google Fonts 外链"

### Task 2: ClockSync 纯函数（packages/shared）

**Files:**
- Create: `packages/shared/src/clock-sync.ts`
- Modify: `packages/shared/src/index.ts`（导出）
- Test: `packages/shared/test/clock-sync.test.ts`

**Interfaces:**
- Produces: `class ClockSync { observe(serverNowMs: number, localNow: number): void; offset(): number; now(localNow: number): number }` + 单例 `export const serverClock = new ClockSync()`。语义：observe 把 `serverNowMs - localNow` 压入（保留最近 5 个），offset 取中位数（无样本=0）。

- [ ] Step 1: 写失败测试：空样本 offset=0；单样本 offset=样本值；`[100,105,95,10000]` 中位≈102（离群 10000 被压掉）；第 6 个样本挤掉最旧；`now(local)` = local+offset。Review Focus #2 的 ±30min（±1800000ms）用例在此钉。
- [ ] Step 2: `pnpm --filter @plane-duel/shared test` 确认 FAIL。
- [ ] Step 3: 实现（排序取中位；数组 cap 5 shift）。
- [ ] Step 4: 测试 PASS；`pnpm parity` 保持绿。
- [ ] Step 5: Commit。

### Task 3: H5 接线（socket 校准 + Countdown 免疫）

**Files:**
- Modify: `apps/client/src/net/socket.ts`（onmessage 里 `if (typeof m.serverNowMs === 'number') serverClock.observe(m.serverNowMs, Date.now())`）
- Modify: `apps/client/src/components/Countdown.vue`（`Date.now()` → `serverClock.now(Date.now())`；interval 保持 250ms——我的定夺：偏移修的是错，不是滞后，250ms 显示滞后不值得加帧率）
- Test: 追加到 `apps/client/test/socket.test.ts`（FakeWS.emit 带 serverNowMs）

- [ ] Step 1: 失败测试：emit 一帧 data 带 `serverNowMs = Date.now()+180000` → 断言导出的 serverClock.offset()≈180000；再 emit 不带该字段的帧 → offset 不变（Review Focus #1/#3）。
- [ ] Step 2: client test FAIL 确认。
- [ ] Step 3: 实现 socket.ts 一行 + Countdown.vue 换 now。
- [ ] Step 4: `pnpm --filter @plane-duel/client test` PASS。
- [ ] Step 5: Commit。

### Task 4: 服务端信封加 serverNowMs（testserverV）

**Files:**
- Modify: `vvv-game/src/main/java/com/timeline/game/protocol/GameEnvelopeCodec.java`（`encode(...)` 尾增参 `long serverNowMs`，`node.put("serverNowMs", serverNowMs)`；`encodeError` 同步加参）
- Modify: `vvv-game/.../service/GameHub.java`（全部调用点：`send` :954、`sendError` :959 及 tick/引擎出站路径——**grep `GameEnvelopeCodec.encode` 全量替换**，时钟源用 Hub 现成 `nowMs` supplier）
- Test: `vvv-game/src/test/java/com/timeline/game/protocol/GameEnvelopeCodecTest.java` 追加

- [ ] Step 1: 追加测试：encode 产物 JSON 含 `serverNowMs` 数值=传入值；`decode` 对**不带** serverNowMs 的旧帧照旧成功（加性验证）。
- [ ] Step 2: `mvn -pl vvv-game -DskipTests=false test -Dtest=GameEnvelopeCodecTest` FAIL。
- [ ] Step 3: 实现签名+字段+调用点。
- [ ] Step 4: `mvn -pl vvv-game -DskipTests=false test` 全绿（当前基线 388 例 + 新增）。
- [ ] Step 5: Commit + push origin testjava_springboot。

### Task 5: 小程序接线（apps/mini）

**Files:**
- Modify: `apps/mini/src/net/socket-mp.ts`（同 Task 3 的一行 observe）
- Modify: `apps/mini/src/pages/duel/duel.vue:222`、`apps/mini/src/pages/place/place.vue:76`（`Date.now()` → `serverClock.now(Date.now())`）
- Test: mini 现有 test 目录追加 socket-mp 校准用例（若 mini 无 vitest 基建则并入 shared 测试并在 plan 日志注明——允许）

- [ ] Step 1–5: 同上节奏（失败测试→实现→`pnpm --filter @plane-duel/mini test` + `pnpm --filter @plane-duel/mini build:mp-weixin` 通过→Commit）。

### Task 6: Flutter 端口镜像（apps/mobile，手写 Dart）

**Files:**
- Create: `apps/mobile/lib/net/clock_sync.dart`（与 shared 同语义：最近 5 样本取中位）
- Modify: `apps/mobile/lib/net/*.dart` WS onMessage（帧含 `serverNowMs` 时 observe；Dart 读 map 对缺字段天然容忍）
- Modify: 倒计时消费点（grep `deadlineAt` 在 lib/ 的 widget/逻辑，全部换 `ClockSync.now()`）
- Test: `apps/mobile/test/clock_sync_test.dart`（空=0；离群鲁棒；±30min）

- [ ] Step 1–4: TDD 节奏；`flutter test` 46+新增 全绿、`flutter analyze` 0 err。
- [ ] Step 5: Commit（pd-wt）。

### Task 7: /health 去 DB 真查（testserverV）

**Files:**
- Modify: `vvv-game/.../persistence/GameProfileMapper.java`（增 `@Select("SELECT 1") int ping();`）
- Modify: `vvv-game/.../service/GameProfileService.java`（增 `boolean dbAlive() { profileMapper.ping(); return true; }`——异常上抛由 controller catch，语义与 Review Focus #5 一致）
- Modify: `vvv-game/.../api/GameApiController.java:140`（`profiles.rankList(1, nowMs())` → `profiles.dbAlive()`）
- Test: `api/GameApiControllerHealthTest.java`（照 `GameApiControllerAdRewardTest` 的构造/替身风格：mapper 抛异常 → mysql:false；正常 → true）

- [ ] Step 1: 写失败测试（健康腿不再调 rankList；DB 异常报 false）。
- [ ] Step 2: FAIL 确认 → Step 3 实现 → Step 4 `mvn -pl vvv-game -DskipTests=false test` 全绿 → Step 5 Commit+push。

### Task 8: 度量工具 tool/perf（agent-docs）

**Files:**
- Create: `myproject/plane-duel/tool/perf/measure.mjs`（node≥20.10 全局 WebSocket 或 `--experimental-websocket`；零 npm 依赖）
- Create: `myproject/plane-duel/tool/perf/README.md`

**Interfaces:**
- Consumes: 线上信封协议 v1（cmd `practice.create`、`game.fire`；evt `profile.now`、`phase.changed`、`game.shot`）。
- 入参：`PD_BASE=wss://... PD_TOKEN=…（环境变量）`；输出：握手→首个 profile.now、practice.create→首个 phase.changed、N 发 `game.fire`→`game.shot` RTT 分布（min/median/max）、HTTP 腿 login 不算、profile/ledger TTFB。token 不打印、不进文件名。

- [ ] Step 1: 实现脚本 + README（含"账号自备、用完即焚"提示）。
- [ ] Step 2: 干跑验证：`PD_BASE=<线上> PD_TOKEN=bad node measure.mjs` 应在握手/鉴权处**干净失败**（不崩栈、不泄露 token）。真实测量留给用户跑（需账号），基线表占位在 README。
- [ ] Step 3: Commit（pd-wt）。

### Task 9: nginx 缓存/压缩（testserverV，运维侧执行）

**Files:**
- Modify: `deploy/nginx/game-routes-sspacee.conf`：`location /` 前增
  ```nginx
  location ^~ /assets/ {
      root /home/web/webroot/plane-duel;
      expires 1y;
      add_header Cache-Control "public, immutable" always;
  }
  ```
  并在文件头注释注明 gzip 随 server 块开。
- Modify: `deploy/nginx/game-sspacee.conf`：两个 server 块（:80 与注释中的 :443）各增
  ```nginx
  gzip on;
  gzip_types text/css application/javascript application/json image/svg+xml;
  gzip_min_length 1024;
  ```
- Test: 无本地 nginx——验证=逐行 diff 审查 + runbook 加一行"应用机 `nginx -t && -s reload` 后 `curl -H 'Accept-Encoding: gzip' -I https://game.sspacee.com/assets/index-*.js | grep -i 'content-encoding\|cache-control'`"。

- [ ] Step 1: 改两文件（注意 :443 块内每行仍以 `#` 注释——保持两步上线纪律）。
- [ ] Step 2: runbook（agent-docs `deploy/launch-runbook-2026-12-02.md`）§3 追加缓存自检命令。
- [ ] Step 3: Commit testserverV + push；Commit pd-wt runbook。

### Task 10: 门禁收口 + spec 注记

- [ ] Step 1: `mvn -DskipTests=false`（vvv-game+vvv-link 全量）0F/0E。
- [ ] Step 2: `pnpm -r test`、`pnpm cases`、`pnpm parity` 全绿。
- [ ] Step 3: `flutter test`、`flutter analyze`（0 err，info 数不增）。
- [ ] Step 4: perf spec 文末加"实现注记"：字体走 @fontsource（可复现构建）替代手工 pyftsubset；Countdown interval 保持 250ms 的定夺。Commit 推送。
