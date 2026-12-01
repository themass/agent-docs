# 素材规格（图标 / 截图 / 广告位）

> 本期**不做美术本体**（无美术授权，spec §八"本期产出=规格与占位"）。
> 下列规格按 spec §八 各店要求逐条列出；替换文件后无需改代码（除标注处）。

## 应用图标

| 平台 | 尺寸 | 要求 | 现状占位 |
|---|---|---|---|
| 小程序 | 108×108、144×144 PNG | 圆角由平台裁 | 默认 uni logo，后台上传替换 |
| Android | 48/72/96/144/192（mipmap）+ 512×512 store 图 | 自适应图标前景/背景分层 | `apps/mobile/android/app/src/main/res/mipmap-*`（Flutter 默认），替换同名文件 |
| iOS | 1024×1024（App Store），无 alpha 无圆角；180/120/60 由 Xcode 生成 | Xcode Assets.xcassets AppIcon | `apps/mobile/ios/Runner/Assets.xcassets/AppIcon.appiconset`，替换 |

设计方向（沿用 §6.1 视觉）：深夜蓝底 `#0A0F1E` + 电光青 `#22D3EE` 机头符号；
图标里不放文字（各店缩图不同）。

## 截图

| 平台 | 数量/尺寸 | 取材（九屏） |
|---|---|---|
| 小程序 | 6 张 | 登录 / 大厅 / 摆放 / 对决 / 结算 / 档案 |
| Android | 手机 8 张（≥1080p 短边）+ feature graphic 1024×500 | 同上 + 对决特写横幅 |
| iOS | 6.7" 1290×2796（必填）/ 6.5" 1284×2778 / iPad 视勾选 | 同九屏取 5 屏 |

截图生成：H5 端 Browser 面板 1280×720 与 390×844 两套视口截图可复用
（`deploy-plane-h5.sh` 构建后本地 preview）；App 端 `flutter run` 真机截图。

## 广告位（代码占位 → 真实位替换点）

| 端 | 占位 | 替换位置 |
|---|---|---|
| 小程序激励视频 | `adunit-mock` | `apps/mini/src/config.ts REWARDED_AD_UNIT_ID` |
| 小程序插屏 | `adunit-mock-interstitial` | 同上 `INTERSTITIAL_AD_UNIT_ID` |
| App（穿山甲） | 无 appId → 走 MockAdProvider | 构建参数 `--dart-define=AD_PANGLE_APP_ID=…`（绝不写死进仓库） |

## 文案位

- 商店简介（中）："午夜海空，先发制人。摆好你的机队，在雷达亮起之前击沉对手的旗舰。"
- 一句话卖点：休闲对弈 · 无虚拟支付 · 跨端好友房
- 审核话术见各 checklist。

## 音效/字体（本期不产资产）

- 字体：Rajdhani 子集化（spec §九.8）——拉丁数字用，中文系统字体；
  上架前确认字体授权（OFL）。
- 音效占位：设置屏开关已留（L3），素材缺失不影响提审。
