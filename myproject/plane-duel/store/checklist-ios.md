# iOS 上架检查表（Flutter App）

> spec §八逐行展开。代码本期完成，勾选框 = 资质/账号/市场侧动作；✅ = 代码已备好。

## 主体 / 账号
- [ ] Apple 开发者账号（企业/公司主体，$99/年）
- [ ] Bundle ID `com.sspacee.planeduel`（已在 apps/mobile）；证书/描述文件自备不入仓

## 构建
- [ ] `cd apps/mobile && flutter build ipa --release --dart-define=AD_PANGLE_APP_ID=<穿山甲appId>`
  （需 Xcode + 签名 Team）
- ✅ 穿山甲 iOS SDK 接入点在宿主 `MethodChannel com.sspacee.planeduel/ads`（契约同 Android）
- ⚠️ 海外可切 AdMob（spec §九.11）——适配层隔离，只换 PangleAdProvider 实现

## 资质
- [ ] 国内 App Store 上架游戏需版号；仅海外发行游戏类无需版号
- [ ] 软著（国内提审材料）

## 合规（iOS 特有，spec §八）
- [ ] **ATT 弹窗**：广告 SDK 读 IDFA 前必须 `ATTrackingManager` 授权弹窗——
  宿主侧实现（Flutter 无插件时接 `AppTrackingTransparency` 原生调用），
  Info.plist 加 `NSUserTrackingUsageDescription`（中文说明用于个性化广告）
- [ ] **隐私 nutrition labels**（App Store Connect 填报）：
  - 采集：设备标识（广告 IDFA/OAID 对应项）、游戏数据（对局/金币）
  - 用途：广告归因 / 游戏功能
  - 是否与身份关联：否（账号 ID 与广告 ID 不合并）
- [ ] 隐私政策 URL 提审填写（同 `privacy-policy-zh/en.md`，挂 game.sspacee.com）
- [ ] 登录：本期只有账号密码（**无 Sign in with Apple**）——若审核期收紧
  （提供三方登录才要求 Apple 登录），账号密码自有登录通常可过；预留接口见
  spec §6.5（`POST /applelogin` 占位）

## 广告
- [ ] 同 Android：穿山甲代码位 + `AD_PANGLE_APP_ID` 注入 + S2S 回调配置
  （`GET https://game.sspacee.com/vvv/api/game/v1/ad/callback`）
- [ ] 广告位年龄分级匹配（游戏 4+/9+）

## 素材（规格见 assets-spec.md）
- [ ] 图标 1024×1024（无 alpha、无圆角——本期占位）
- [ ] 6.7"（iPhone 15 Pro Max 1290×2796）截图优先，+6.5"/iPad 视勾选

## 真机验收
- [ ] 同 Android 全链路 + ATT 拒绝路径（拒绝后游戏可玩、广告仍出但不读 IDFA）
