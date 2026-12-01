# 验收记录（Task 32，2026-12-01）

三端（PC H5 / 微信小程序 / Flutter App）实施完成后的总验收。
所有命令在开发机本机执行；**不含任何真实连接串/密钥**（凭据一律在服务器
`secrets.properties`，见 `deploy/README.md`）。

## 1. 五条命令门槛（2026-12-01 18:0x–18:1x，本机）

```
mvn -pl vvv-game,vvv-link -am test -DskipTests=false
→ BUILD SUCCESS（MVN_EXIT=0）
→ surefire：vvv-game tests=388 failures=0 errors=0；
            vvv-link  tests=171 failures=0 errors=0
```
> 根 pom 默认 `<skipTests>true</skipTests>`（pom.xml:83-84），门槛命令必须带
> `-DskipTests=false` 才真跑；报告时间戳 18:15 与本次运行核对一致。

```
pnpm -r test
→ shared  Test Files 12 passed / Tests 132 passed
  client  Test Files 11 passed / Tests 133 passed
  mini     Test Files  9 passed / Tests 111 passed

pnpm parity
→ 用例表（tool/cases/rules.json，64 例）三端逐例核对：
  TS 端全绿；Dart 端（apps/mobile test/rules_parity_test.dart）"All tests passed!"

flutter test
→ 46 passed（含 golden：test/golden_board_test.dart，基线
  test/goldens/board_grid_6x6.png，`--update-goldens` 生成并随本记录入库）

flutter analyze
→ 24 issues（全部 info：deprecated_member_use，material 迁移口径刻意保留）
  0 error / 0 warning
```

小程序侧：`pnpm --filter @plane-duel/mini build:mp-weixin` → `DONE Build complete.`
（dist/build/mp-weixin 产物就绪；本机无微信开发者工具，真机渲染交提审环节）。

## 2. 九屏走查证据

### H5（Browser 面板，dev server 5299 → vite 代理线上 api.sspacee.com）

真实登录（临时验收账号 accept1201，走查后应随运维清理），在线后端上逐屏通过：

| 屏 | 证据要点 |
|---|---|
| 登录 | 正式登录页（tab 登录/注册；"微信小程序/App 微信一键登录、账号互通"文案在位；token 不进 URL） |
| 大厅 | 顶部金币条 + 段位卡（列兵 0 星）+ 主按钮 + 四专区卡 + 好友房入口 |
| 专区+排队 | 门票三档（免费/50/100 带胜负额）、四规则档、人机练习区、公开房间、创建好友房 |
| 等候室 | 座位列表（你 未准备 / 🤖 已准备）、规则摘要、准备/离开 |
| 摆放 | 房间号 + 摆放剩余 31s + 8×8 棋盘点格放机头（0/1）+ 就绪 |
| 对决 | 双棋盘（敌我）、"轮到你开炮"节拍、推理提示开关、对手上一炮回显 |
| 结算 | 名次榜（第 2 名 · 机头被击中 · 命中数）、"本局有电脑参与，不计段位"、"金币 +5 · 完成对局"、再来一局/查看等候室/返回大厅 |
| 金币 | 账本弹层（余额 + 流水"+5 完成对局 18:29"）——练习奖励实时到账 |
| 档案 | 战绩弹层（胜/负/连胜/总命中 + 近期战绩含刚才练习局）+ 退出登录 |

走查中 WS 断线重连提示（"连接已断开，正在重连…"）与恢复路径同样被观察到（dev
server 切换瞬间），非缺陷。

### 小程序

按 plan 口径以 `build:mp-weixin` 成功 + 页面源码走查替代（本机无微信开发者工具）。
九屏页在 `apps/mini/src/pages/`（login/lobby/zone/waiting/place/duel/result/me/coins）
逐一核对存在且路由闭合；网络层与 H5 共用协议用例表（parity 覆盖）。

### Flutter App

- 九屏 widget 冒烟（test/smoke_test.dart 等）+ 规则 parity（64 例全绿）+
  fx 逐帧确定（17 例 + golden 基线随本记录入库）。
- `flutter analyze` 0 error/0 warning；APK/IPA 出包交有 SDK 的机器（见
  store/checklist-android.md / checklist-ios.md）。

## 3. 交运维/提审的待办（代码侧无阻塞）

1. 后端重发：prod 库先跑 V003 迁移再上新 jar；systemd 收编（deploy/README.md §1）。
2. `game.sspacee.com` DNS + certbot 证书 + nginx（H5 站点根 + /vvv/api + WS upgrade）；
   小程序后台白名单 request/socket（deploy/README.md §3）。
3. 微信 AppID（mini 与 App 微信登录）+ 真实广告位 ID（现为 adunit-mock 占位，
   替换点见 store/assets-spec.md）；S2S 回调地址配到穿山甲后台 + secret 进服务器
   secrets.properties。
4. APK/IPA 在带 SDK 的机器出包；商店素材按 store/assets-spec.md 替换。
5. 验收账号 accept1201 及其实战流水可在下次后端清理时删除（同 paneltest1201 先例）。

## 4. 本仓库相关提交链

- 2fec9295 T27 九屏屏组接线
- a396a290 T28 fx 用例表 + Dart 移植 + 画家 + 触感
- 544861b5 T29 广告两段式（App 腿 S2S）+ Pangle 桥 + 插屏门
- 9c7a2497 T30 商店三清单 + 隐私政策 + 素材规格
- bfe0b8a1 T31 deploy/README.md 运维增量
- 本次：golden 基线 + 验收记录入库（Task 32 收口）
