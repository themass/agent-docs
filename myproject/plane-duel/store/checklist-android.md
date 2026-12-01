# Android 上架检查表（Flutter App）

> spec §八逐行展开。代码本期完成，勾选框 = 资质/账号/市场侧动作；✅ = 代码已备好。

## 主体 / 账号
- [ ] 企业开发者账号（国内商店：华为/小米/OPPO/vivo 各开）
- [ ] 包名 `com.sspacee.planeduel`（已在 apps/mobile）——签名 keystore 自备，**不入仓**

## 构建（本期交用户在有 Android SDK 的机器上完成）
- [ ] `cd apps/mobile && flutter build apk --release --dart-define=AD_PANGLE_APP_ID=<穿山甲代码位appId>`
- [ ] 签名：key.properties（不提交）→ `flutter build appbundle`
- ✅ dart-define 口径写死在 `lib/ads/ad_service.dart`（appId 为空走 Mock，仓库零真实 id）

## 资质
- [ ] 软著必备（国内商店）
- [ ] 版号：视商店要求（休闲对弈、无虚拟支付——先按各商店反馈处理）

## 合规
- [ ] 隐私政策（模板 `privacy-policy-zh.md`）；商店提审需要可达 URL——建议挂
  `https://game.sspacee.com/privacy.html`（H5 站点加一路径即可）
- [ ] 权限清单申报：INTERNET（已声明）；VIBRATE（HapticFeedback 走系统通道，
  Flutter 默认不声明——若商店要求震动声明，manifest 加 `android.permission.VIBRATE`）
- [ ] OAID 声明：穿山甲 SDK 采集设备标识（OAID/Android ID）——隐私政策
  "三方 SDK" 章节已列穿山甲，提审时按 SDK 版本核对清单
- [ ] 广告合规：激励视频仅在金币页入口、插屏仅结算→大厅（代码已按 spec §廿二.4 门控）

## 广告接入（App 腿 = challenge + S2S）
- [ ] 穿山甲媒体注册 → 代码位（激励视频/插屏）
- [ ] `--dart-define=AD_PANGLE_APP_ID=...` 注入构建
- [ ] 宿主 MethodChannel `com.sspacee.planeduel/ads` 实现
  `showRewarded{adRef, challenge, appId}` / `showInterstitial`（PangleAdProvider 占位已定义契约）
- [ ] 平台后台配置 S2S 回调：`GET https://game.sspacee.com/vvv/api/game/v1/ad/callback`
  + 密钥与服务端 `AdSignVerifier` secret（secrets.properties）一致
- ✅ 服务端核销链已上线代码（challenge 一次性、重放幂等 ack 不发币）
- [ ] 沙箱验证：看完 → coins.now 到余额；没看完 → 不发

## 素材（规格见 assets-spec.md）
- [ ] 图标 512×512（本期无美术授权，先占位）
- [ ] 手机截图 8 张、feature graphic 1024×500

## 真机验收
- [ ] 登录 → 匹配 → 完整对局 → 结算 → 再来一局
- [ ] 好友房跨端互通（与 PC/小程序两账号互测）
- [ ] `prefers-reduced-motion`：系统"减弱动画"开 → 棋盘不起爆散粒子
