# 飞机对决 · 三端产品与全量 UI 重设计（2026-12-01）

> 状态：**待批准**。批准后进入实施计划（writing-plans）。
> 前置决定：用户已定案 **方案 B**（按端选运行时：H5 / uni-app / Flutter），资质（软著/版号/企业主体）**以后补**，开发先全部完成。
> 本文取代 `docs/product/2026-11-19-product-blueprint.md` 中的视觉与客户端形态章节；玩法规则与红线仍以该蓝图和 `2026-11-11-plane-duel-design.md` 为准。

---

## 一、意图

把现在只有网页入口的飞机对决，做成 **PC（H5）+ 微信小程序 + Android/iOS 原生 App** 三端齐备、可上商店、有广告变现路径的完整产品；同时整体重做 UI——现在的界面（深色面板 + 电光青）方向对但完成度低，达不到"满足大众审美的上线级"。

**为什么现在做**：域名迁移后三端是下一个里程碑；小程序/App 的审核对"HTML 壳应用"有明确拒壳政策，越早按原生形态做，返工越少。

## 二、目标 / 非目标 / 反目标

**目标**
1. 三端共用同一后端与账号体系（现有 `Vpn-Token` 不动），同一对局体验，规则零分叉。
2. 小程序与 App 是**原生 UI**（WXML 组件 / Flutter 控件），不是 WebView 壳。
3. 一套设计系统（tokens + 组件规范 + 动效规范）约束三端视觉一致。
4. 广告链路完整可用：激励视频换金币（服务端验签），商店就绪的素材与合规清单。
5. 全部开发任务完成：代码、构建、文档、测试；资质缺口只阻塞上架不阻塞开发。

**非目标**
- 不做微信小游戏类目（需软著+小游戏框架重写，留作未来路线，见 §8）。
- 不做账号跨端合并工具（openid 绑定即完成合并语义）。
- PC 版不做下载客户端。
- 不在本期做战队/观战/回放（蓝图 L4 层，另案）。

**反目标**（做了就算失败）
- 用 WebView 套壳冒充原生去骗审核。
- 广告打断对局核心体验（对局中途弹广告 = 否决）。
- 三端规则各写一份导致行为漂移。
- 界面"AI 默认风"（紫渐变、emoji 图标、圆角卡片乱炖）。

## 三、约束

| 约束 | 事实 |
|---|---|
| 后端 | testserverV `vvv-game`（jar :8888，systemd 待收编），HTTP+WS 契约见 `testserverV/docs/game/{api,protocol,data-model}.md`，本期**不破坏现有协议**，只加端点 |
| 域名 | 页面 `game.sspacee.com`、API `api.sspacee.com`（迁移进行中，小程序上线前必须完成，域名须 HTTPS + 备案主体一致——小程序 request/socket 合法域名要求） |
| 规则库 | `packages/shared` 1104 行 TS（规则/协议/段位/金币），零 DOM 依赖，已有单测 |
| 状态机 | `apps/client/src/net/store.ts` + `socket.ts` 适配层与 DOM 解耦，uni-app 端可近乎原样复用 |
| 凭据 | 微信 AppID/AppSecret、广告平台 key 一律走服务器 `secrets.properties` / 构建期注入，**绝不入仓**（既有红线） |
| 环境 | 不引入 docker；服务器只经 SSH 操作；测试数据 `qa*` 前缀清理 |
| 现有壳 | Capacitor Android 壳已存在（`appId com.planeduel.app`）——**保留为兜底调试用**，上架主路径改为 Flutter（用户定案），避免两套 App |

## 四、方案（已定案）

| 方案 | 内容 | 取舍 | 结论 |
|---|---|---|---|
| A uni-app x 一栈四端 | 一份 UTS 代码编 H5/小程序/iOS/Android 原生 | 游戏逻辑要重写成 UTS；小程序端成熟度未验证 | ✗ 放弃（用户同意） |
| **B 分端原生** | PC=现有 Vue H5；小程序=uni-app(Vue3) 复用 shared/store；App=Flutter | 两套 UI 代码，靠设计 token 锁一致 | ✓ **定案** |
| C Capacitor+原生桥 | 现有壳上写 Kotlin/Swift UI | 桥接复杂、小程序仍需单独一份 | ✗ 放弃 |

## 五、三端架构

```
                      ┌────────────────────────────────────────────┐
   PC 浏览器 ──H5──▶  │ nginx: game.sspacee.com（页面+ /vvv 同源） │
   微信小程序 ──uni──▶ │  wss /v vv/api/game/ws + /vvv/api/game/v1 │──▶ vvv-link jar :8888
   App(Flutter) ────▶ │  api.sspacee.com（App 专用 API 域）        │      vvv-game 模块
                      └────────────────────────────────────────────┘
   账号：手机号/用户名 + 密码（现有）；小程序内 wx.login → openid 绑定 → 发同一 Vpn-Token
   广告：激励视频"看完"回调 → 广告平台服务端回调(验签) → coin.adReward → 发币
```

### 5.1 PC / H5（apps/client，重做视觉）
- 保留全部代码，按 §6 新设计系统重写样式与关键组件（棋盘、结算、大厅卡片）。
- 棋盘从"DOM 按钮网格"升级为 **Canvas 渲染层 + DOM 无障碍层**（命中粒子/爆炸动效走 Canvas，可访问性 aria 不变）。
- 现有 vitest（client 127 例 + shared 约 120 例）全绿是回归底线。

### 5.2 微信小程序（apps/mini，新建）
- **技术**：uni-app（Vue3 + Vite 版），编译目标 `mp-weixin`。
- **复用**：`packages/shared` 原样 import（pnpm workspace）；`net/store.ts` 逻辑复用，新增 `net/platform-mp.ts` 适配层：
  - `uni.connectSocket`（微信 socketTask 真机常上报 `servicewechat.com` Origin——后端要加放行，见 §5.4"WS Origin"）；
  - `uni.setStorageSync` 替换 localStorage；
  - `wx.login()` → `POST /api/game/v1/wxlogin {code}` → 后端换 openid（见 §5.4）。
- **登录体验**：首次进入 → 微信一键登录（openid 建号，昵称头像走 `getUserProfile` 降级手填）；已有网页账号 → 登录页内"绑定微信"（用户名+密码后绑 openid）。小程序内**不出现**密码注册引导（审核要求虚拟支付之外路径干净）。
- **UI**：按 §6 设计系统手写 WXML/SCSS（约 9 屏），不用重型组件库，避免审核体积与风格失控。
- **不做**：小程序内支付（门票只用金币，金币只由系统与广告产出——避开虚拟支付审核线）。

### 5.3 Android/iOS（apps/mobile，新建 Flutter）
- **技术**：Flutter 3.x（Dart ≥3）。界面全原生渲染（Material 3 定制 + 自绘棋盘 CustomPainter），满足商店"非壳"要求。
- **规则移植**：`shared` 的 TS → Dart 机械移植（规则/校验/段位/金币展示逻辑，约 1100 行）。**防漂移机制**：Dart 端测试直接读 TS 端导出的 JSON 用例表（写个小脚本 `tool/export-cases`，同一批输入断言同一批输出），CI 双跑。
- **网络**：`web_socket_channel` + Dio；Token 存 `flutter_secure_storage`；端点走 `api.sspacee.com`（App 无同源问题，Origin 白名单含 App 的 `https://localhost` WebView 语义不再需要——App 不发浏览器 Origin，后端握手对无 Origin 请求按 token 判定，现状已如此）。
- **登录**：账号密码 + 可选微信登录（`fluwx`，依赖开放平台 AppID，资质后可开）+ Apple 登录（iOS 上架硬要求，接口预留 `POST /applelogin`，本期只做按钮与流程占位）。
- **广告 SDK**：`ads-flutter` 桥接穿山甲（国内）/AdMob（海外），激励视频为主。SDK app id 走构建期 `--dart-define`，不写死。
- **Capacitor 旧壳**：保留目录不再演进，README 标注"仅调试"。

### 5.4 后端新增（testserverV）——**落点在 vvv-link，不是 vvv-game**

builder-check 核实的关键事实，决定了落点：账号表是 **`vpn.user`**（与 VPN/RADIUS 共用，`uk_name` 唯一、`pwd NOT NULL`）；`vvv-game` 的迁移纪律"只碰 `game_*` 前缀"、且 `vvv-game` **不依赖** `vvv-link`；只有 `vvv-link` 的 `UserService.reg`/`CacheServiceImpl.putUser`（PBKDF2+RADIUS+设备注册）能产出合法 `token_*` 与 `vpn.user` 行。所以微信登录**必须**落在 vvv-link，紧挨现有 `GameLoginController`（它已持有 `/api/game/v1/login|register`）。

| 端点（`/api/game/v1/...`，vvv-link） | 说明 |
|---|---|
| `POST wxlogin {code, nickname?}` | code2session（appid/secret 走 secrets.properties `wechat.mini.appid/appsecret`）→ 查 `game_wechat_bind` → 有则用其 `user_id` 经 `CacheServiceImpl.putUser` 发 token；无则建最小 user（`name=wx_<openid前8>`、随机 pwd）→ 发 token，`bindRequired=false` |
| `POST wxbind {code}` | 已登录态（Vpn-Token）下把 openid 绑到当前 user（写 `game_wechat_bind`）；openid 已绑他人 → 错误码 |
| `POST ad/callback` | 广告平台**服务端回调**（穿山甲/AdMob 各签名算法）→ 核销一次性 challenge → 发 `AD` 金币 |

新增迁移 `V003`：建 **`game_wechat_bind(id, user_id, openid UNIQUE, unionid, bound_at)`**（`game_*` 前缀，符合纪律），**不改 `vpn.user`**。openid→账号是一行链接表，"绑定已有网页账号" = 往这张表插一行，语义最干净。

**广告核销（challenge-回调，机制写实）**：现状确认 `GameProfileService.adReward` **无任何广告证明**，HTTP `coins/ad-reward` 与 WS `coin.adReward` 都可直接白给；日限额与幂等其实是同一机制 `ad:<day_key>:<seq>`（`ad_grants` 派生 + CAS），客户端传的 `adRef` **当前完全未被使用**。新机制：
- 客户端 `ad.start {adRef}` → 后端发一次性 `challenge`（Redis `ad_chal:<userId>:<challenge>`，TTL 5 分钟，**不占**日额度）。
- 广告"看完" → App 走 SDK 服务端回调 `ad/callback` 带签名核销；**核销时才** `ad_grants++`、写账本 `ad:<day_key>:<seq>`、WS 推 `coins.now`。重放同一 challenge（已核销 flag）→ 拒绝。
- **小程序腿（流量主激励视频）没有 S2S 验签回调**（微信不提供，见 §九-11）：改用"客户端 close 事件上报 + 服务端日额度/频控/时序校验"的**弱信任模型**，额度上限兜底。因此小程序与 App 是两套广告信任模型，不是同一套。
- 兼容：H5 未更新期间走 `game.ad.requireCallback`（prod=true），dev=false。

**WS Origin（builder-check 修正，确有后端工作）**：现网 Origin 拦截是 Spring `OriginHandshakeInterceptor`（`GameAutoConfiguration` 用 `game.ws.allowed-origins` 喂它，无 `GameWsOriginChecker` 这个类）。实测：Origin **缺失**→`isSameOrigin` 放行；Origin **存在但不在白名单**→403。Flutter（`web_socket_channel` 默认不发 Origin）→ 放行。**但微信小程序 socketTask 真机普遍上报 `servicewechat.com` Origin** → 会被现白名单（三个精确串）403。故需后端处理：在 allowed-origins 之外加一个 `HandshakeInterceptor` 前置放行 `https://*.servicewechat.com`（Spring 的 setAllowedOrigins 不支持通配），并真机抓一次握手日志确认。这条**是**要写的代码，不是"加注释"。

### 5.5 域名与部署前置（阻塞小程序上线，不阻塞开发）
1. `game.sspacee.com`/`api.sspacee.com` DNS+证书完成（迁移进行中）。
2. **小程序服务器域名白名单**：request `https://api.sspacee.com`，socket `wss://game.sspacee.com`——要求 ICP 备案主体与小程序主体一致（资质后补项，清单见 §8）。
3. App 走 `api.sspacee.com` 同域（证书 SAN 已含）。

## 六、设计系统 "planeduel"（三端共用规范）

**定位**：午夜电竞 · 冷色深海 + 电光青。克制、高对比、信息密度优先——像战术仪，不像卡通棋盘游戏。现有 CSS 变量方向保留，按 Astryx 主题编辑器已定稿的 tokens（`themes/planeduel/`，预览图 `preview-dark.png` 已确认观感）正式化：

### 6.1 色彩
| token | 值 | 用途 |
|---|---|---|
| bg/body | `#0a0f1e` | 页面底（近黑靛蓝） |
| bg/card | `#141b2e` | 卡片/面板（新增，替代现 #1b1b1b 纯灰——统一蓝调） |
| bg/raised | `#1c2740` | 抬起层/悬停 |
| ink | `#f4f7fb` | 主文本（不是纯白，减眩光） |
| ink-soft | `#8fa3bf` | 次级文本（蓝灰，统一调性） |
| accent | `#22d3ee` | 主行动/选中/焦点（电光青） |
| on-accent | `#06222b` | 主按钮上的文字 |
| hit | `#51dff8` | 命中（亮青） |
| kill | `#ff705d` | 击沉/危险（珊瑚） |
| miss | `#3b4a63` | 未中（冷灰蓝点） |
| warn | `#ffce2f` | 倒计时告急 |
| ok | `#5ed29c` | 成功/在线 |
| 棋盘海面 | `#101828 → #0c1320` | 线性微渐变底 + `rgba(255,255,255,.06)` 网格线 |

对比度底线：正文 ≥7:1、按钮文字 ≥4.5:1、色块语义双编码（色+形状/图标，命中=圆环、击沉=X、未中=点）——不靠颜色单独承载信息。

### 6.2 字
- 显示字（标题/数字/倒计时）：**Rajdhani**（免费开源，战术感 condensed）+ 数字用 tabular。
- 正文字体：**Figtree**（中英文回退 PingFang SC / MiSans）；小程序内置子集化 woff2（约 60KB）。
- 字号阶（App/小程序）：display 34 / title 22 / body 15 / caption 12；行高 1.5。

### 6.3 布局与形状
- 间距阶：4/8/12/16/24/32（4 的倍数全端统一）；卡片内边距 16，卡片间隙 12。
- 圆角：卡片 12、按钮 10、棋盘格 4、chip 999（Astryx `corners large` 已定）。
- 深度：两层阴影（现 `--shadow` 保留）+ 1px 内描边 `rgba(255,255,255,.08)`；**不拟态、不玻璃**（模糊只用于结算遮罩一处）。

### 6.4 动效（用户给的参考池 → 我们的落点）
| 落点 | 动效 | 参考 |
|---|---|---|
| 登录页标题 | Text Scramble 解码（"飞机对决"逐字解密，赛博感） | React Bits / Motion Prompt |
| 倒计时环 | SVG/CustomPainter 弧 + 最后 5s 珊瑚脉冲 | ui-moments 加载环 |
| 命中 | 涟漪扩散（3 层同心圆，200ms） | Particleify 涟漪思想（Canvas 实现，不用 WebGL——小程序 canvas 2d 兼容） |
| 击沉 | 粒子爆散（20–40 粒，重力+衰减，600ms）+ 轻微震屏（App 触觉反馈同拍） | Konva 粒子 / Proton |
| 结算排名 | 翻牌落定（Split-Flap 思想，逐名翻出） | 文字动效 #2 |
| 匹配等待 | 雷达扫描线（棋盘缩略图上） | ui-moments 扫描 |
| 主按钮 | 按压缩放 0.97 + 光泽扫过（hover/press 两态） | ui-moments |
| 页面转场 | 共享元素：棋盘从大厅卡片"放大进场" | Motion Prompt |
| 全局 | `prefers-reduced-motion` 全降级为直切；粒子层上限 60fps、低端机减半 | — |

动效库：H5/uni-app 用 CSS + Canvas（零重库，包体积敏感）；Flutter 用隐式动画 + `CustomPainter`（粒子自绘 ~200 行，不引 Flame——我们不是游戏引擎级需求）。Lottie 仅用于 App 的结算"击沉"图标动画（可选资产，资质后再做美术）。

### 6.5 信息架构（三端同构）
```
启动 → 登录/一键登录 → 首页(大厅)：段位卡 + 主按钮"开始对决"(上次档位) + 四专区卡 + 金币条
  ├─ 专区页 → 匹配排队(雷达动画) / 人机练习 / 公开房间列表
  ├─ 好友房 → 创建(6位房号+分享) / 房间号加入
  ├─ 对局流：等候(座位) → 摆放(棋盘+机身拖拽) → 决斗(双方棋盘镜像) → 结算(翻牌+金币+再来一局)
  ├─ 档案 → 战绩 / 段位详情 / 金币明细 / 改名
  └─ App/小程序新增：每日任务卡(L3 预留) · 设置(音效/震动/绑定) · 广告入口(看视频得金币)
```
App 底部导航 3 tab：对决 / 档案 / 更多；小程序 3 tab 同构；PC 侧栏式不变。

### 6.6 关键屏清单（每端 9 屏，设计稿按此验收）
登录 / 大厅 / 专区+排队 / 等候室 / 摆放 / 决斗 / 结算 / 档案 / 金币与任务。
视觉稿先行：OpenDesign 服务恢复后按此清单生成三端高保真（它当前不可用，先用 Astryx 主题预览 + H5 先行实现校准观感，小程序/Flutter 按同一 tokens 实现）。

## 七、广告与变现（合规红线内）

1. **激励视频 = 唯一广告主形态**：金币不足买门票时/金币页入口/每日签到翻倍。日上限沿用后端 `AD_DAILY_MAX=5 × 30 币`。
2. **插屏**：仅在"结算 → 返回大厅"后展示，频控 ≥3 局且 ≥5 分钟一次，App-only；小程序用流量主"插屏"同样规则。**对局内零广告**。
3. **Banner**：不用（棋盘空间神圣）。
4. 防刷：§5.4 服务端回调核销 + challenge 一次性；`AD:ref` 幂等键已有。
5. 收入路径（写清但不做）：门票是金币 sink、广告是金币 source、金币不跨玩家——合规三角不变。

## 八、上架就绪清单（资质后补，代码本期全做完）

| 项 | 小程序 | Android | iOS |
|---|---|---|---|
| 主体/账号 | 企业主体小程序（个人号放玩法大概率驳回） | 企业开发者 + 软著 | 企业开发者（Apple） |
| 资质 | 软著（游戏类目）；版号如国内商店要求 | 软著必备；版号视商店 | 游戏类无需版号（海外）；国内 App Store 同要求版号 |
| 合规 | request/socket 域名白名单（备案主体一致）；隐私协议页 | 隐私政策 + 权限清单（网络/震动/通知）；OAID 声明 | ATT 弹窗（广告 IDFA）、隐私 nutrition labels |
| 素材 | 图标 108/144、截图 6 张、简介 | 图标 512、手机截图 8、feature graphic | 图标 1024、6.7"截图、隐私标签 |
| 审核话术 | "休闲对弈，无虚拟支付，广告变现" | — | — |

本期产出：素材生成的规格与占位、隐私政策模板（中英）、`store/` 目录放检查表。

## 九、我替你做的决定（builder's calls，可否决）

1. uni-app 用 **Vue3+Vite 版**（非老 Vue2 CLI）——与现有代码同栈，shared 直接 import。
2. Flutter 而非 React Native——棋盘自绘能力与动画一致性更好；团队现有 Vue 背景，RN 的 JS 桥反而两头不深。
3. 棋盘渲染：H5 用 Canvas2D 不用 WebGL（小程序 canvas 兼容与审核包体），Flutter 用 CustomPainter。
4. 广告核销采用 **challenge-回调** 两段式（§5.4），H5 现有"点击即发币"逻辑保留为 dev 开关。
5. **仓库与 CI 布局（builder-check #4，我的决定）**：`apps/mini`（uni-app）**进本 pnpm workspace**——它是纯 npm 包，`pnpm -r test`/`build:h5` 的服务器部署路径对它惰性（部署脚本只 build client）；`apps/mobile`（Flutter）**不进 pnpm workspace**、也不进服务器 deploy 的构建路径（Flutter 目录对 pnpm/git-pull 完全惰性，已核对 deploy 脚本只做 `pnpm` 命令）。防漂移用例表：`tool/export-cases` 生成的 JSON **提交进 repo**（`tool/cases/*.json`），TS 侧 vitest 与 Dart 侧 flutter test 各自读同一文件——**无托管 CI 也必须本地可跑**（`pnpm parity` + `flutter test`），把它写进 Makefile/脚本，不依赖不存在的 CI 系统。shared 经 workspace `@plane-duel/shared` 直接被 uni-app import。
6. **会话语义（builder-check #5）**：后端 `GameHub.onConnect` 是**顶号**语义（同 userId 新连接强关旧连接）。三端共用同一 token 意味着 PC 打对局时小程序登录会把 PC 踢下线。**默认按"单活跃会话"设计**（跨端验收改为两账号互通）；若要多端同时在线，GameHub 的 sessions 映射要重做——范围分叉已列入 §十一 等用户拍板。
7. 微信小游戏不在本期（类目资质 + 框架重写成本最高，用户已认可先小程序壳外形态——若审核坚持游戏类目，退路是 H5 内嵌 web-view 也过不了，那就必须软著，清单已备好）。
8. 显示字体 Rajdhani 子集化；小程序 WXSS 不能引本地字体，中文用系统字体（加粗+letter-spacing），仅拉丁数字走网络 `loadFontFace`（tokens 已标 fallback）。
9. **设计 token 权威 = §6.1 表（builder-check #7）**：Astryx 是 React 体系，给不了 Vue/WXML/Flutter——降级为出图确认工具；三端各从 §6.1 手写 token 文件（CSS 自定义属性 / WXSS 变量 / Dart const）。`themes/planeduel/` 仅作视觉参考存档。
10. **小程序广告信任模型与 App 不同（builder-check #2）**：微信流量主激励视频没有服务端验签回调——小程序腿用"客户端上报 + 服务端额度/频控/时序弱校验 + 日上限兜底"，App 腿用 challenge + S2S 核销。两套并列设计，不假装一套。
11. 广告平台默认**穿山甲（国内）优先、AdMob 海外可切**——用户市场以国内为主；SDK 适配层隔离，切换只改适配文件。
12. 服务器 nginx 的 `game-sspacee.conf` vhost 只存在于服务器（两 repo 无副本）——实施第一步把它抄回 `testserverV/deploy/nginx/` 再改，杜绝"repo 与现网漂移"。

## 十、验收

- 三端可跑通：登录 → 匹配 → 完整对局 → 结算 → 再来一局；好友房跨端互通（PC 开房小程序加入）。
- 规则用例表三端一致（shared TS / uni 复用 / Flutter Dart 对照测试全绿）。
- 广告：激励视频完整链路（模拟沙箱）+ 防刷验证（重放 challenge 不发币）。
- UI：按 §6.6 九屏，三端走查（Browser 面板截图 + 小程序模拟器截图 + Flutter 截图）；`prefers-reduced-motion` 降级验证。
- 现有测试基线：vvv-game/vvv-link mvn 测试、client vitest（127 例）+ shared vitest（约 120 例）全绿。

## 十一、需要你定的两件事（其余都已定）

1. **多端同时在线？** 现后端是"同账号顶号"（新登录踢掉旧连接）。三端共用一个账号意味着手机登录会踢掉 PC 对局。默认我按**单会话**设计（零后端改动，跨端好友房测试用两个账号）；若你要"手机 PC 同时在线"，GameHub 会话模型要重做——这是一块独立工作量（估 3–5 天含测试），你说了算。
2. **小程序 AppID 现在有没有？** 有（哪怕个人主体）我能真机联调 code2session/流量主；没有我就全部用 mock 网关把代码和测试做完，真 AppID 到手后填 secrets.properties 即切真。不影响开发完成度，只影响验证深度。
