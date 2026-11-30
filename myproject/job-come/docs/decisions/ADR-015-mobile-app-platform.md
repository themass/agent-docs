# ADR-015（方案）：Android / iOS 商店版采用 Expo + React Native，Web 保持独立

- **状态**：Accepted（2026-11-30：用户决定立即按 Expo + React Native 推进 Android/iOS 原生应用）
- **日期**：2026-11-30
- **相关**：[ADR-012（响应式 Web）](ADR-012-mobile-responsive-web.md)、[ADR-013（i18n）](ADR-013-i18n-next-intl-as-needed.md)、[ADR-014（英文面试试点）](ADR-014-english-interview-experience.md)

## 问题

JC 已有 Next.js 15 + React 的 Web 产品，当前手机版工作是把现有 HTML/CSS 页面调整到窄屏可用。目标新增 Google Play 与 Apple App Store 原生分发。需要确定：Web 是否直接封装成商店应用、用一套 React 代码编译两个平台，还是分别做 Android/iOS。

关键区别：React 是组件与状态模型；React DOM 输出浏览器 DOM，React Native 输出 Android/iOS 原生视图。**现有 Next.js 页面不能仅靠 React 自动转换成 APK 和 iOS 应用。**

## 推荐方案

**保留 Next.js 作为 Web/PWA；新增独立 Expo + React Native 手机应用工程。** 从同一 Expo 工程分别构建 Android 和 iOS 原生应用包。共享后端 API、账号/业务契约，以及可移植的 TypeScript 领域逻辑；移动端 UI 使用 React Native 原生组件，按手机交互重新实现。

「一套代码」适用于移动应用的跨平台层：一个 React Native/Expo 代码库可以生成 Android 和 iOS 构建产物；不代表当前 Web 页面不用改就能变成两端 App。

## 代码复用边界

| 可共享 | 需重写或适配 |
|---|---|
| Python 后端与现有 API；请求/响应 schema；业务状态转换、纯计算与校验逻辑（抽到无 DOM 依赖的 TypeScript 包后） | 页面布局和交互：DOM、CSS、Tailwind、Next.js App Router 页面不能直接作为 React Native UI |
| 通用文案 key、locale 列表、非平台特定常量 | `window`/`document`、`localStorage`、DOM portal、浏览器下载/文件选择等模块需使用原生替代 |
| 领域类型（优先由 API schema 生成或提取，避免复制两份类型） | 登录持久化、文件上传/导出、推送、语音/麦克风权限、深链等平台集成 |

共享层必须保持纯逻辑。当前 `frontend/web/lib/api/client.ts` 强制 `credentials: "include"` 且默认 `API_BASE="/api/v1"`；不能原样拿给原生应用用。移动端需要单独 transport adapter、API origin 配置和安全的认证凭据存储，并与后端确认移动端登录/刷新/撤销契约。不要把 refresh token 放入 AsyncStorage 或明文日志；优先使用 iOS Keychain / Android Keystore 封装的 SecureStore。

## 构建与发布

- Expo/EAS 从同一个移动端项目分别构建：Google Play 生产提交使用 **AAB**；Android 本地安装/内测可构建 APK。iOS 走 Apple 签名与 App Store Connect 分发，生成独立的 iOS 商店构建产物。每个平台有各自 bundle id、签名证书、权限声明、商店元数据和审核流程。
- Expo 的 `eas build --platform all` 可一次发起两个平台的构建，但产物、签名、商店上架仍然分别处理。React/Expo 不会消除 Apple/Google 的审核要求。
- 不把远程网站简单装入 WebView 当作商店版：Apple 要求超出重新包装网站的功能；Google Play 也要求足够的功能和实用性。TWA/PWA 可用于 Android 或主屏幕安装路径，但它不是 iOS App Store 的等价跨平台交付方案。

## JC 移动端建议范围

按用户核心任务排序，先做能独立完成一段闭环的原生体验：

1. **第一版（上架 MVP）**：登录/会话恢复、档案查看与轻量编辑、简历上传和预览、求职申请列表与状态更新、模拟面试文本会话、面试报告阅读、推送通知（用户显式授权）。
2. **后续**：移动端语音面试（先跑权限/音频路由/弱网验证）、离线草稿、系统分享与文件导出、平台支付（支付决策另立 ADR；当前已定海外暂不收费）。
3. **不做**：把桌面 Web 全部功能原样塞进手机、在没有原生价值时维护一层只有 WebView 的外壳。

## 目录与工程布局建议

初始不迁移 `frontend/web`，避免扰动当前 Web 发布。新增 `frontend/mobile/` Expo app；等移动端的纯逻辑复用需求实际出现，再新增 `frontend/shared/`（或 workspace package）承载 API schema、纯领域逻辑和 locale 定义。先通过 API schema/合同测试避免移动端与 Web 各自臆造接口。

是否将 monorepo 引入 npm/pnpm workspace 是实施时的首个技术任务：先核实仓库 Node 版本、锁文件和 CI 部署约束，再选择 workspace 管理器；不为共享少量代码预先迁移 Next.js Web 工程。

## 分阶段计划

### 0. 原生技术探针（短周期）

- **进行中**：已建立 Expo app，并实现 Cookie 登录/会话恢复、SecureStore、原生简历选择上传和解析状态轮询、申请列表与阶段更新、文字模拟面试作答及报告阅读；档案编辑/简历预览、推送授权与真机验证仍待完成。
- 验证 iOS/Android 构建、开发设备运行、API 请求和深链。
- 以一条真实闭环为验收：登录 → 上传合成简历 → 展示解析状态/结果 → 退出并恢复登录。
- 明确 Apple Developer / Google Play Console 账号、签名、隐私政策、数据安全表单及商店素材责任人。

### 1. 商店 MVP

- 完成上述第一版闭环；按 375px/小屏安卓、平板及大字体检查可用性和无障碍标签。
- 使用真实设备测登录回跳、文件权限、推送、断网恢复和 API 错误；商店 build 使用独立 staging API，避免开发包误连生产。
- 对照 Apple/Google 上架政策检查原生价值、隐私披露、账号删除与数据删除路径。

### 2. 发布与迭代

- 先 TestFlight 与 Google Play internal testing；修复崩溃和关键任务失败，再分阶段公开发布。
- Web 与移动端独立版本节奏；API 保持向后兼容并有明确的最低支持版本策略。

## 替代方案

### 直接把 Next.js 网站包进 WebView

拒绝作为首选商店方案：可复用页面最多，但原生体验弱、网络依赖强，且 Apple 可能按「repackaged website」拒绝；登录、文件、语音、通知也仍需桥接原生能力。可用于内部原型验证，不作正式上架承诺。

### React Native Web / 单套 UI 同时跑 Web 与原生

暂不选：可共享一部分 React Native 组件，但现有 Next.js 页面基于 DOM/CSS/Next 运行时，迁移会触及大量页面和依赖；而 Web SEO、服务端渲染与 App Router 是现有产品资产，不应为了 UI 复用而放弃。若未来新功能确实需要三端共享，再按新模块评估。

### Flutter

不选作当前默认：性能与跨平台 UI 能力足够，但现有团队/代码的 React + TypeScript 资产复用较少；除非 React Native 的关键原生探针失败，否则不额外引入另一套语言与 UI 生态。

### Android TWA + iOS 原生或 PWA

可以作为 Android 轻量分发实验，但形成两种交付模式，iOS 商店仍需单独原生应用，长期能力与体验分叉。当前目标是两个商店一致的产品，故不作为主路线。

## 代价与风险

- 商店版不是零成本复用：页面 UI 和移动端状态流程要新建；需要维护 Web 与 native 两个 presentation layer。
- EAS 可以托管构建与签名流程，但商店开发者账号、签名归属、隐私合规、审核回复仍需 JC 团队掌控。
- API 当前以 Web cookie 会话为主，移动端认证契约是技术探针的先决项；不能用长期 bearer token 简单绕过。
- 开发前须核验 React Native/Expo 当前稳定版本、Next/React 兼容范围、原生模块支持和商店新规；本 ADR 选架构，不锁定未经探针验证的具体版本。

## 官方依据

- [React Native：Introduction](https://reactnative.dev/docs/tutorial/) — React Native UI 使用 Android/iOS 原生视图，不是浏览器 DOM。
- [Expo：EAS Build introduction](https://docs.expo.dev/build/introduction/) — 一个 Expo 项目可通过 EAS 分别构建 Android 与 iOS；`--platform all` 可同时发起。
- [Expo：Android build reference](https://docs.expo.dev/build-reference/apk/) — Google Play 分发使用 AAB；设备直装可生成 APK。
- [Apple App Review Guidelines 4.2](https://developer.apple.com/app-store/review/guidelines/) — App 必须提供超出重新包装网站的功能与体验。
- [Google Play: Functionality, Content, and User Experience](https://support.google.com/googleplay/android-developer/answer/9898783) — 要求应用有足够实用功能和内容。
- [Android Developers: Trusted Web Activities](https://developer.android.com/develop/ui/views/layout/webapps/trusted-web-activities) — TWA 可把已验证关联的 PWA 以全屏方式放入 Android app。
