# 运营层扩展设计（房间 / 场地 / 规则 / 闯关 / 留存）

日期：2026-12-02　状态：**已定案（用户"继续开发"，设计由我拍板，标 ⚖ 处可回改）**

## 1. 意图与为什么

玩家侧要留得住（每天回来、有单人可玩的内容）、运营侧要调得动（场地、规则、
赠送数值不重新发版）。参考腾讯天天象棋 / 欢乐斗地主的经典结构：场馆目录 +
关卡闯关 + 每日/连续打卡赠送。上线在即，这层决定留存曲线，但不改变对局引擎。

## 2. 目标 / 非目标 / 反目标

**目标**
- 场地（原"门票场"三档）与规则预设从 Java/TS 写死常量改为数据库目录，运营可增删停用。
- 每日登录赠送（常量 50 早已定义但**服务端从未接线**——本次补上）+ 7 天连续打卡递增赠送。
- 闯关（单人 PvE 打 bot，关卡递进解锁），复用现有 duel 引擎与 bot。
- 好友房补运营态：空闲 TTL 回收 + 管理面可查/强关。
- 管理面：`/api/game/v1/admin/**` 一组 HTTP 接口（现状是零管理接口）。

**非目标**
- 不做管理台 Web UI（v1 只出 HTTP API + curl 文档；控制台页面是后续独立任务）。
- 不做第二套"积分"货币（⚖ 单币制：金币账本 + 段位系统已覆盖竞技积分语义；双币会击穿
  NET_GAIN_MAX 审计）。
- 不做内购/支付（审核红线不变：金币只来自系统赠送 + 广告 + 对局）。
- 不动段位/MMR/赛季算法。

**反目标**
- 任何可无限刷的产出路径（新发放必须走 `GameWalletService.grant` 幂等腿并入净增封顶体系）。
- 页面挂 api 域 / token 进 URL（既有设计红线）。

## 3. 约束（沿用的既有事实）

- 金币三条铁律（coins.ts 注释）：只玩家↔系统流动；固定额非奖池；每日净增封顶 500。
- `validateRuleSet` 已接受任意合法规则：边长 6–16、密度≤0.3、时限 {10,15,20,30,45,60}、
  hint 开关——引擎天然跑自定义规则，无需动 Engine。
- 发放幂等：`game_coin_ledger(user_id, entry_key)` UNIQUE；日计数器 `game_wallet.day_key` CAS。
- 迁移纪律：人工 V00x__*.sql，尾插 `game_schema_version`，逐条禁 --force，只碰 `game_*`。
- 密钥类（admin token）只进服务器 secrets.properties（`Secrets.get`），绝不入仓。
- 三端共用 `packages/shared` 纯函数；改协议须过 tool/cases 64 例 parity。

## 4. 方案对比（怎么建）

| 方案 | 内容 | 取舍 |
|---|---|---|
| **A 目录表 + 内存缓存（选定）** | venue/preset/checkin/campaign 四组新表，Hub 启动载入+TTL 刷新，改配置下轮匹配生效 | 与现有 Hub 单线程 tick 模型吻合；无新增中间件；改动集中 |
| B 配置文件热加载 | bootstrap yml 里配场地/规则 | 房间运营态（强关）没法做；改数要重启；否决 |
| C 独立运营微服务 | admin 服务+消息同步 | 无 Nacos/无 docker 环境，过度设计；否决 |

**选定 A**：一切运营实体进 `game_*` 表，Hub 只读快照，tick 驱动刷新与回收。

## 5. 设计

### 5.1 积分与留存（每日赠送 + 打卡）

- **登录礼**：`login` reason，+50，`entry_key=login:{uid}:{day}`，挂 HTTP `GET /profile`
  首访触发（Hub 建档腿），沿用 `game_wallet.login_done/day_key`。⚖ 现状缺口的补法。
- **打卡**：新表 `game_checkin(user_id, day, streak)`，`UNIQUE(user_id, day)`。
  - HTTP `POST /coins/checkin`：day 连续则 streak+1 否则 1；奖励表
    ⚖ `REWARDS=[20,30,40,50,60,80,120]`（第 7 天封顶后循环回 day1）。
  - 走 `grant(reason='checkin', entry_key='checkin:{uid}:{day}')`，**入**净增封顶。
  - `GET /coins` 响应加 `checkin: {streak, canCheckin, nextReward}`。
- 客户端：大厅顶部一条打卡条（"今日已打卡 · 连击 3 天 · 明日 +50"），点击即打卡。

### 5.2 场地管理（venue）

- 新表 `game_venue(id, label, capacity, preset_id, ticket_fee, ticket_reward, enabled,
  sort_order, updated_at)`。种子 = 现状三档（免费/标准50→80/高级100→160），行为不变。
- 匹配队列键从 `capacity:preset:ticket` 换为 `venueId`；Matchmaking 读 venue 快照。
- 大厅专区列表从接口 `GET /venues` 来（三端渲染改数据驱动，UI 结构不变）。
- admin：GET/POST/PATCH `/admin/venues`（含 enabled 开关；改后下一轮匹配生效）。

### 5.3 游戏规则管理（preset 目录）

- 新表 `game_rule_preset(id, label, board_size, plane_count, turn_seconds, hint_allowed,
  enabled, updated_at)`。种子 = 现有四预设（入门/标准/进阶/高手），id 与旧 PresetId 字符串一致
  （`beginner`…），兼容既有协议字段。
- 写路径服务端跑 `validateRuleSet` 等价校验（Java 已有 `Ruleset.validateRuleSet`）。
- admin：GET/POST/PATCH `/admin/rule-presets`。venue 引用 preset，preset 被引用时禁删只停。
- 好友房房主改规则仍走 WS（现状不变），可选列表改从 preset 目录来。

### 5.4 房间管理

- **TTL 回收**（Hub tick 新增一步）：⚖ 空闲好友房（无对局且无人在线）超过
  `game.room.idleTtlMs=600000` 关闭；有在线成员但 4h 无操作（配置 `activeTtlMs`）提醒→关闭。
- admin：`GET /admin/rooms`（房号/房主/成员/空闲时长）、`POST /admin/rooms/{roomCode}/close`
  （走 Hub 的 kick/close 腿，在线成员收到关闭事件）。
- ⚖ 房间态仍纯内存（重启即失）——只做运营可见+回收，不做持久化重开，写进文档即可。

### 5.5 闯关（campaign）

- 模型：⚖ **4 章 × 5 关 = 20 关**（关卡数走表，运营可续加）。每关 = 一场 duel vs bot：
  规则内联在关卡行（复用 RuleSet 四元数），bot 难度档 `botTier ∈ {easy, normal, hard}`
  （映射 bot 思考抖动/误算概率，具体旋钮留给 engine 实现者）。
- 表：`game_campaign_level(seq, chapter, label, board_size, plane_count, turn_seconds,
  hint_allowed, bot_tier, reward_coins)`；`game_campaign_progress(user_id, level_seq,
  won, best_moves, updated_at)`。
- 解锁：严格顺序（天天象棋式），打赢下一关解锁；输不惩罚、可重打。
- 奖励：一次性 `reason='campaign'`，`entry_key='campaign:{uid}:{seq}'`，
  ⚖ **豁免净增封顶**（每关只付一次，不可刷，与 season-grant 同理）。
- 走现有 practice 桌管道：`TableKind.PRACTICE` + campaign 上下文（levelSeq, botTier），
  不计段位、不入 ticket 状态机。WS 新增 `campaignStart(seq)` cmd + `campaignState` 查询。
- 客户端：大厅新入口"闯关"，关卡地图列表（章 → 关，锁定/可打/已通三态）。

### 5.6 管理面（admin HTTP）

- 路由族 `/api/game/v1/admin/**`（venues、rule-presets、rooms、campaign/levels、economy/status）。
- 鉴权 ⚖：`X-Admin-Token` 头比对 secrets.properties 的 `game.admin.token`（未配置则整个
  admin 路由族 404 关闭）。不建用户角色体系。
- 所有写操作审计一行 log（表 `game_admin_log(who, action, payload, at_ms)`）。

## 6. 留给实现者的

- bot 难度具体旋钮（Engine bot 策略细节）；关卡地图美术；admin curl 文档细节；
  迁移脚本拆 V004/V005 的分界（按可独立上线单元拆）。

## 6.5 Builder-check 裁决（评审agent提出的5个开口，我拍板）

- **R1 venue 形状**：线上协议**不动**——queueJoin 仍是 capacity×preset×ticket 三元组。
  `game_venue` 一行 = 一个可排三元组（UNIQUE(capacity,preset,ticket)），列只放
  `fee/reward/enabled/label/sort`；种子 = 现 TICKETS 常量在全组合上的展开。
  "场地管理" = 调这些行的数值/开关 + GET /venues 驱动大厅展示。否决"venue 吞掉
  capacity/preset 选择"（会改三端大厅 UX，违背"行为零变化"）。
- **R2 词汇表封闭**：v1 admin 只能**编辑/启停种子行**，不能新建 id
  （TicketId/PresetId 在 Java、shared TS、Dart 手抄端口三处都是封闭枚举，
  开新 id = 三端字符串化重构 + 64 例 parity 重写，风险不值）。此重构列为显式非目标（v2 再说）。
- **R3 协议兼容**：小程序未上传、APK 未分发——**无存量客户端**，三端同批发版即可；
  但仍不做破坏性改动（ticket 可选的 v4 兼容腿保留；campaign 走新增 cmd，信封仍 v:1）。
- **R4 费用快照**：扣费瞬间把 fee/reward 快照进内存 Table；`game_match` 新增
  `ticket_fee/ticket_reward` 两列（迁移脚本内），结算与**退款腿读快照不读活配置**——
  修掉"改了 fee 后旧桌退款按新值"的暗坑。
- **R5 闯关审计**：闯关局进 `game_match`，`mode='campaign'`、`preset='campaign'`、
  `ticket='free'`、`capacity=2`、`scoring=0`、`human_count=1`；board_size/plane_count
  取关卡行现值。`audit_integrity_checks.sql` 补 campaign 分支；
  `GET /matches/recent` 正常展示（客户端 Mode 词表加 'campaign'，三端同步）。
- **事实修正**：§3"三端共用 packages/shared"仅 H5/小程序成立——**App 是手写 Dart 端口**
  （apps/mobile/lib/rules/ruleset.dart、coins.dart 各自硬编码常量）。任何 shared 常量/
  词表变更必须同步 Dart 端口并跑 parity；本 spec 的三端改动清单按此执行。

## 7. 我拍板的决策清单（回改点）

1. 单币制，不建第二积分（§2）。
2. 打卡奖励表 [20,30,40,50,60,80,120]，入净增封顶。
3. 登录礼补接线挂在 GET /profile。
4. 闯关 20 关、严格顺序解锁、豁免净增封顶、复用 practice 管道。
5. 房间不持久化，只做 TTL+可见+强关。
6. admin 用单 token（secrets.properties），不建角色体系，不做管理 UI。
7. venue/preset 种子数据 = 现状常量，上线时行为零变化，之后运营再调。
