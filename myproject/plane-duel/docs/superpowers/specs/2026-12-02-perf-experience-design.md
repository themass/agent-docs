# 深度优化：首包 / 延迟 / 交互体验设计

日期：2026-12-02　状态：**待审**　背景：用户指令"深度优化，包括 UI 体验、交互体验、延迟体验（首包、响应耗时等）"。
本文所有基线数字为 2026-12-02 开发机外部实测（curl -w / vite build 输出），非估算。

## 1. 基线（实测）

| 项 | 值 | 说明 |
|---|---|---|
| H5 产物 | index.html 0.81KB；CSS 38.8KB→gzip 6.9KB；JS 145.5KB→gzip 54.1KB；单 chunk，103 模块 | 体积健康 |
| 字体 | index.html 渲染阻塞外链 fonts.googleapis.com（Rajdhani 500/600/700 + Figtree 400/500/600，已有 preconnect + display=swap） | **首屏最大风险**：国内不可达时整页渲染挂到样式表超时 |
| 网关 api.sspacee.com | TLS 0.10–0.51s；读接口冷 TTFB 0.7–1.0s、暖 0.24–0.29s；**HTTP/1.1** | WS 升级（会话复用）total 0.19s |
| 应用机 :8888 直连 | TTFB 0.85–1.1s（HTTP 明文） | 同 jar 比走网关还慢：/health 里跑 `profiles.rankList`（真查库）是嫌疑，待查 |
| 登录 POST | TTFB 0.15–0.23s | 正常 |
| 服务端对局路径 | 命令容器线程同步入内存引擎（GameHub.route→Table→Engine），**每发子弹零 DB**，DB 只在结算批 | 服务端不是瓶颈 |
| tick | tickMs=200 只影响匹配/超时粒度，不影响回合逻辑 | 无关 |
| 发弹手感 | 发出即 fx+vibrate，乐观锁格（pendingKey），结果等 `game.shot` | 单 RTT，架构性、不可再压 |
| 倒计时 | Countdown.vue：服务端**绝对** deadlineAt vs 客户端 `Date.now()`；250ms setInterval | 设备时钟偏 → 倒计时错（可偏任意分钟数）；≤250ms 显示滞后 |

## 2. 目标 / 非目标

**目标**：国内首屏不被外链吊死；静态资源一次访问后零重复下载；倒计时对时钟偏移免疫；读接口 TTFB 压到 <300ms（暖）；把"首包/首帧/首响"变成可持续度量的东西。
**非目标**：不动服务器地域/网络线路；不改服务器权威对局模型（发弹单 RTT 保留）；不为省 5KB 做路由级拆包（54KB gzip 单 chunk 在移动端不是问题）。

## 3. 改动清单（按收益排）

### A. 字体自托管（首屏，最大收益）
- 删 index.html 的 Google Fonts 样式表与 preconnect。
- 拉取 woff2 **latin 子集**（数字/拉丁字形，中文本来就走 PingFang 栈）：Rajdhani 600/700 + Figtree 400/600，共 4 文件 ~40–60KB，入库 `apps/client/public/fonts/`。
- styles.css 里 @font-face（`font-display: swap` + `size-adjust` 回退度量防 CLS）。
- index.html 加 `<link rel="preload" as="font">` 仅 2 个最常用字重。
- ⚖ 取舍：牺牲"运营随时换 web 字"——字体是设计资产，入库合理。

### B. nginx 缓存/压缩（应用机 game vhost，我直接改仓库文件）
- `location ^~ /assets/`：hash 文件名 → `Cache-Control: public, max-age=31536000, immutable`；index.html 保持 no-cache（现状已是）。
- server 块开 `gzip on; gzip_types text/css application/javascript application/json image/svg+xml; gzip_min_length 1024;`（H5 走 game vhost；网关 snippets 同款补一条给运维清单）。
- 若 certbot 后 :443 打开，http2 已在注释块里（`http2 on`），无需新增。

### C. 倒计时免疫时钟偏移（shared + client + 服务端各一小步）
- 服务端：`phase.changed` 事件 data 增发 `serverNowMs`（向后兼容的新增字段，旧客户端忽略即可）。
- 客户端 socket 层：收到任何带 `serverNowMs` 的事件时校准 `clockOffset = serverNowMs - Date.now()`（滑动取最近 N=5 个中位数）。
- Countdown.vue 用 `deadlineAt - clockOffset` 计算剩余；interval 250ms→100ms（或 rAF 秒边界，实现者择一）。
- 测试：注入 ±3 分钟偏移，断言显示秒数与注入前的 deadlineAt 一致。

### D. /health 去 DB（服务端）
- `GameApiController.health()` 现在调 `profiles.rankList(1, nowMs())` 真查库定 db 布尔——改成 mapper 级 `SELECT 1` 探测；rank 榜不再被健康检查扫。
- 顺带解开 ":8888 直连 TTFB 0.85–1.1s vs 网关 0.24–0.29s" 的观测差异（改完复测即证）。

### E. 度量工具（防"感觉变快了"）
- 新建 `tool/perf/measure.mjs`（node，无依赖外 ws 用 node20 内置 WebSocket）：对给定账号跑
  `WS 握手→首个 profile.now→practice.create→首个 phase.changed→每发 game.fire→game.shot RTT`
  逐里程碑打印 ms 分布；HTTP 腿记录 login/ledger/profile TTFB。
- 运行属用户侧（需账号）；仓库带 README 用法。上线前后各跑一次入 docs。

## 4. 留给实现者的

woff2 具体子集生成命令（fonttools/pyftsubset 或 Google 抓取）；rAF vs 100ms interval 择一；
网关侧 nginx gzip 由运维在网关机同步（我给 snippets 补丁文件，不 SSH）。

## 5. 验收口径

- vite build 后 dist 无对 fonts.googleapis.com 引用；首屏渲染不再依赖外网。
- `curl -H 'Accept-Encoding: gzip' https://game.sspacee.com/` 返回 Content-Encoding: gzip；
  二次访问 assets 命中 `immutable`。
- 注入时钟偏移的单测通过；真机对局倒计时与服务器回合时限一致（±1s）。
- /health TTFB 复测：直连与网关差 <100ms。
- perf/measure.mjs 在现网跑通，产出首包/首帧/每发 RTT 表归档 docs/。

## 6. 实现注记（2026-12-02，实施时定夺）

- **字体自托管走「woff2 入库 + 手写 @font-face」**（终审修正）：初版用 @fontsource import，
  但它给不了 §4 要求的两样——preload（npm 路径在 CSS 解析后才发现字体）和 size-adjust 回退
  度量。现 latin 子集 4 个 woff2（含 OFL）入库 apps/client/public/fonts/，@font-face 在
  styles.css，度量全部 fontTools 实测（Rajdhani x-height .51 vs Avenir Next Condensed .523
  → size-adjust 97.5%；回退 face 要 PostScript 名 Chrome 才解析——浏览器实测族名会落到系统字）。
  仍不用 pyftsubset：@fontsource 的 latin 子集就是现成裁剪。
- **Countdown 保持 250ms interval**，不切 rAF：读秒粒度 1s，250ms 足够跟手且小程序端
  无 rAF 对等物，三端口径统一优先。
- **serverNowMs 走信封级字段**（GameEnvelopeCodec.encode 6 参重载），不在每个 evt data 里
  复制；旧 jar → 客户端无字段 → offset=0，行为与改动前逐位一致（两端均有回归测试钉住）。
- **measure.mjs 干跑基线**（坏 token）：`FAIL ws-handshake: handshake error`（拦截器在
  Upgrade 前 403），退出码 1、无 token 回显——真实测量待用户带账号跑，README 留基线表占位。
