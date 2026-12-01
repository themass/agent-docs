# 小程序上架检查表（微信）

> spec §八逐行展开。本期代码全部完成，以下项全部是**资质/账号侧**动作；
> 勾选框 = 需人工完成。代码侧已备好的用 ✅ 标出。

## 主体 / 账号
- [ ] 企业主体小程序（个人号放玩法大概率驳回——spec §八）
- [ ] 小程序 AppID 到手后填入两处：
  - `apps/mini/src/config.ts` 的 `MP_APP_ID`（若有）与 manifest.json `mp-weixin.appid`
  - 服务器 `testserverV` secrets.properties 的微信 AppID/AppSecret（code2session 用）
  - ✅ 代码路径已通：wxlogin 契约（M1 Task 4）+ 联调用 mock 网关已在

## 资质
- [ ] 软著（游戏类目）
- [ ] 版号：视商店/类目要求（休闲对弈无虚拟支付，先按类目审核反馈处理）

## 合规
- [ ] 小程序后台 → 开发设置 → 服务器域名白名单（备案主体须与小程序主体一致）：
  - request 合法域名：`https://game.sspacee.com`
  - socket 合法域名：`wss://game.sspacee.com`
  - （域名/证书就绪见 deploy/README；上线前跑一次真机连通）
- [ ] 隐私协议页（小程序内可达入口；模板见 `privacy-policy-zh.md`）
- [ ] 用户信息授权弹窗文案（昵称头像仅游戏内展示，不采集其他）

## 广告（流量主，弱信任腿）
- [ ] 开通流量主 → 新建激励视频 + 插屏广告位
- [ ] 替换占位：`apps/mini/src/config.ts`
  `REWARDED_AD_UNIT_ID = 'adunit-mock'` → 真实 adunit
  `INTERSTITIAL_AD_UNIT_ID = 'adunit-mock-interstitial'` → 真实 adunit
- ✅ 两段式弱信任腿已实现（ad.start challenge + 时序/频控门），服务端
  `game.ad.requireCallback=false`（小程序腿）由后端 bootstrap.yml 控制
- [ ] 沙箱/灰度验证：未看完不发币；重放 challenge 服务端拒绝

## 素材（规格见 assets-spec.md）
- [ ] 小程序图标 108×108 / 144×144（本期无美术授权，先占位）
- [ ] 截图 6 张（九屏里选：登录/大厅/摆放/对决/结算/档案）
- [ ] 简介文案

## 审核话术（spec §八）
- "休闲对弈，无虚拟支付，广告变现"
- [ ] 若审核坚持游戏类目 → 退路见 spec §九.7（必须软著，清单已备好）

## 真机验收（AppID 到手后）
- [ ] 登录 → 匹配 → 完整对局 → 结算 → 再来一局
- [ ] 好友房跨端互通（PC 开房、小程序加入——两账号，单会话语义）
- [ ] 看广告完整链路（沙箱广告位）+ 日上限兜底验证
