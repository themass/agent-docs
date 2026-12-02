# 运营层扩展（场地 / 规则 / 房间 / 闯关 / 留存）实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把场地（门票三档）、规则预设、打卡留存、闯关 PvE、房间运营态从写死常量变成数据库目录 + 管理接口，玩家侧行为上线时零变化。

**Architecture:** 一切运营实体进 `game_*` 表；`GameOpsCatalog` 内存快照由 Hub tick 定时刷新，Hub/结算只读快照；扣费瞬间把 fee/reward 快照进 Table（退款读快照不读活配置）；房间 TTL 回收是 tick 的新一步；管理面是 `/api/game/v1/admin/**` 一组 HTTP（单 `X-Admin-Token`，未配置整族关闭）。三端（H5/小程序/Dart）大厅改为 venues 数据驱动，失败回退打包常量。

**Tech Stack:** Java 17 + Spring Boot（vvv-game 库模块）+ MyBatis 注解 SQL + H2 测试镜像；Vue3（apps/client）、uni-app（apps/mini）、Flutter/Dart 手写端口（apps/mobile）；packages/shared TS 纯函数 + tool/cases 三端 parity。

**Spec:** `docs/superpowers/specs/2026-12-02-operations-layer-design.md`（含 §6.5 builder 裁决 R1–R5，必须同读）

## Global Constraints

- 线上协议信封仍 `v:1`，只做加法（R3：无存量客户端，但不做破坏性改动；`ticket` 可选的 v4 兼容腿保留）。
- `TicketId`/`PresetId` 是封闭枚举（Java / shared TS / Dart 三处）——admin **只能编辑/启停种子行，不能新建 id**（R2）。
- 迁移人工执行：`vvv-game/src/main/resources/db/game/V004__operations.sql`、`V005__campaign.sql`，文件尾追加 `INSERT INTO game_schema_version (version_no, description) VALUES (4,…)/(5,…)`；逐条禁 --force，只碰 `game_*`。**每个动 schema 的 backend 任务必须同步 `vvv-game/src/test/resources/db/game/h2-schema.sql`。**
- `vvv-game` 不反向依赖 `vvv-link`：admin token 经 vvv-game 定义的 `AdminTokenSource` 接口注入，vvv-link 侧读 `Secrets.get("game.admin.token")` 注册 bean；密钥绝不入仓、绝不 echo。
- 新发币一律走 `GameWalletService.grant` 幂等腿（`uk_game_coin_ledger_entry(user_id, entry_key)`）；`CHECKIN` 入净增封顶，`CAMPAIGN` 豁免（与 SEASON_GRANT 同理，每关只付一次）。
- 服务内不读墙钟（`nowMs` 从参数进）、rng 注入、`BotBrain` rng 调用序不可动（TS parity 钉死）。bot 难度档映射到现有 `PresetId` 难度（easy→BEGINNER / normal→STANDARD / hard→ADVANCED），不加 BotBrain 新参数。
- 每任务收口前：backend `mvn -pl vvv-game -DskipTests=false test` 0F/0E（基线 393，只增不减）；涉三端时 `pnpm -r test`、`pnpm cases`、`pnpm parity`、`flutter test`、`flutter analyze`（0 err）、mini `tsc --noEmit`。
- testserverV 提交逐 path（工作树里可能挂着别的会话的 `deploy/README.md`、`deploy/ssl/certbot.sh` 等，绝不 stage）；push `origin testjava_springboot`，非 ff 用 `git fetch -q origin testjava_springboot && git rebase --autostash -q origin/testjava_springboot`。agent-docs（/tmp/pd-wt）提交带 `-c user.name="gqli" -c user.email="gqli@local"`，push `origin HEAD:main`。
- commit message 尾行 `Co-Authored-By: Claude Code <noreply@anthropic.com>`。

## Review Focus

1. **场地禁用与在队玩家**：venue `enabled=false` 只拦新 `queue.join`（回 `VENUE_CLOSED`）；已排队者照常成局，扣费/退款用其付费时点快照——绝不重读活配置。（Task 5 测试钉住）
2. **跨日打卡**：day key 在 `GET /coins/checkin` 与 `POST` 之间翻日 → streak 按新日重算；同日重复 POST → `applied=0`（uk 幂等），`canCheckin=false`，UI 显示已打卡。（Task 4 测试钉住）
3. **闯关重放赛跑**：两设备同时通同一关 → ledger uk `campaign:{uid}:{seq}` 只付一次；progress upsert 幂等；`seq > highestWon+1` 的 start 回 `CAMPAIGN_LOCKED`。（Task 8 测试钉住）
4. **TTL 不杀在局**：回收只碰非 playing/placing 相位；空闲好友房关闭时在线成员收到 `table.closed`。（Task 6 测试钉住）
5. **新旧互打**：旧服务端收 `campaign.start` → `UNKNOWN_CMD` 错误帧（现路径天然覆盖）；新客户端 `GET /venues` 失败（旧 jar 404）→ 大厅回退打包常量，行为零变化。（Task 10/12 测试钉住）

---

### Task 1: V004 迁移 + H2 镜像（运营表 + game_match 快照列）

**Files:**
- Create: `vvv-game/src/main/resources/db/game/V004__operations.sql`
- Modify: `vvv-game/src/test/resources/db/game/h2-schema.sql`（追同形 DDL）

**Interfaces:**
- Produces: 表 `game_venue(capacity TINYINT, preset VARCHAR(12), ticket VARCHAR(12), label VARCHAR(32), fee INT, reward INT, enabled TINYINT DEFAULT 1, sort_order INT, updated_at DATETIME DEFAULT CURRENT_TIMESTAMP, UNIQUE uk_game_venue(capacity,preset,ticket))`；`game_rule_preset(id VARCHAR(12) PK, label VARCHAR(32), board_size SMALLINT, plane_count SMALLINT, turn_seconds SMALLINT, hint_allowed TINYINT, enabled TINYINT DEFAULT 1, updated_at DATETIME DEFAULT CURRENT_TIMESTAMP)`；`game_checkin(user_id BIGINT, day VARCHAR(10), streak INT, updated_at DATETIME, PRIMARY KEY(user_id, day))`；`game_admin_log(who VARCHAR(64), action VARCHAR(32), payload VARCHAR(512), at_ms BIGINT)`；`game_match` 增列 `ticket_fee INT NOT NULL DEFAULT 0, ticket_reward INT NOT NULL DEFAULT 0`（MySQL 用 `ALTER TABLE game_match ADD COLUMN …`；H2 镜像直接在 CREATE 里加列）。
- 种子：venue = TICKETS 全组合展开（capacity {2,3,4} × preset {beginner,standard,advanced,expert} × ticket {free 0/0, standard 50/80, advanced 100/160}，36 行，label 按 ticket：免费/标准/高级，sort_order 按 capacity→preset→ticket）；preset 4 行 = `Ruleset.PRESETS` 现值 + 中文 label。尾插 `(4, 'operations: venue/rule_preset/checkin/admin_log + match fee snapshot cols')`。

- [ ] Step 1: 写 V004（DDL + 种子 + 版本尾插；MySQL 语法，参照 V001 风格）。
- [ ] Step 2: h2-schema.sql 追同形（无 ALTER，直接列进 CREATE game_match；`MODE=MySQL` 下 DDL 复用）。
- [ ] Step 3: `mvn -pl vvv-game -DskipTests=false test` 全绿（现有 H2 测试跑新 schema）。
- [ ] Step 4: Commit + push（`feat(game): V004 运营表与 game_match 费用快照列`）。

### Task 2: GameOpsCatalog 快照目录

**Files:**
- Create: `vvv-game/src/main/java/com/timeline/game/persistence/GameOpsMapper.java`
- Create: `vvv-game/src/main/java/com/timeline/game/service/GameOpsCatalog.java`
- Test: `vvv-game/src/test/java/com/timeline/game/service/GameOpsCatalogTest.java`

**Interfaces:**
- Produces（后续所有任务消费，签名精确）:
```java
public final class GameOpsCatalog {
  public record Venue(int capacity, String presetId, String ticketId, String label,
                      int fee, int reward, boolean enabled, int sortOrder) {}
  public record Preset(String id, String label, int boardSize, int planeCount,
                       int turnSeconds, boolean hintAllowed, boolean enabled) {}
  public GameOpsCatalog(GameOpsMapper mapper, long refreshMs) {}
  public void refresh() {}                              // 全量重载
  public boolean maybeRefresh(long nowMs) {}            // 距上次重载 >= refreshMs 才刷，返回是否刷了
  public List<Venue> venues() {}                        // enabled，sortOrder 升序
  public Venue venue(int capacity, String presetId, String ticketId) {} // null = 无行或停用
  public List<Preset> presets() {}
}
```
（`CampaignLevel` record 与 `campaignLevels()/campaignLevel(seq)` 到 Task 8 才加——V005 表不存在时 select 会崩，Task 2 不读闯关表。）

```java
```
- `GameOpsMapper`：`@Select` 四表读取 + `GameCheckinMapper` 不在此（Task 4 另建）。

- [ ] Step 1: 失败测试：H2 种子下 `venue(2,"standard","standard").fee()==50`、`venue(4,"expert","advanced").reward()==160`；SQL 把该行 `enabled=0` 后 `refresh()` → `venue(...)==null`；`maybeRefresh(now)` 连续两次第二次 mapper 调用计数不动。
- [ ] Step 2: 确认 FAIL。
- [ ] Step 3: 实现 mapper + catalog（构造即 `refresh()`；`AtomicLong lastRefresh`）。
- [ ] Step 4: 全绿。Commit（`feat(game): GameOpsCatalog 运营快照目录`）。

### Task 3: 登录礼接线（spec §7.3 补缺口）

**Files:**
- Modify: `service/GameProfileService.java`（+`loginGrant(long userId, long nowMs)`）
- Modify: `api/GameApiController.java:65-70`（GET /profile 在 `profiles.profile(...)` 后调 `profiles.loginGrant(user.userId(), nowMs())`）
- Modify: `service/GameHub.java` PROFILE_GET 分支（306）与连接即推路径同样调 `loginGrant`（幂等键兜底）
- Test: `vvv-game/src/test/java/com/timeline/game/service/LoginGrantWiringTest.java`

**Interfaces:**
- Consumes: `GameWalletService.grant(userId, CoinOp, zone)`；`Coins.LOGIN_GRANT=50`。
- Produces: `void loginGrant(long userId, long nowMs)` — `CoinOp(LOGIN, "login:"+userId+":"+Coins.dayKey(nowMs, zone), "login", nowMs, Coins.LOGIN_GRANT)`；仅当钱包行存在时调用（不建档）。

- [ ] Step 1: 失败测试：GET /profile 腿（controller 层直调 service）→ 账本出现 reason=login +50、`daily.loginDone=true`；同日再调 → applied=0 不重复入账；跨日 → 再入账 50。
- [ ] Step 2: FAIL 确认 → Step 3 实现 → Step 4 全绿（393+N）。Commit（`feat(game): 登录赠币接线（GET /profile + WS profile.get，幂等键日一次）`）。

### Task 4: 打卡（服务 + HTTP + CoinReason.CHECKIN）

**Files:**
- Create: `persistence/GameCheckinMapper.java`、`service/GameCheckinService.java`
- Modify: `domain/Coins.java`（`CoinReason` 增 `CHECKIN("每日打卡")`）
- Modify: `api/GameApiController.java`（+`POST /coins/checkin`、+`GET /coins/checkin`）
- Modify: h2-schema.sql（已含表，无需再动——若 Task 1 遗漏补上）
- Test: `service/GameCheckinServiceTest.java`、`api/GameApiControllerCheckinTest.java`

**Interfaces:**
- Produces:
```java
public final class GameCheckinService {
  public static final int[] REWARDS = {20,30,40,50,60,80,120};
  public GameCheckinService(GameCheckinMapper mapper, GameWalletService wallet, ZoneId zone) {}
  public record CheckinView(int streak, boolean canCheckin, int nextReward) {}
  public record CheckinOutcome(GameErrorCode error, int granted, int balance, CheckinView view) {}
  public CheckinOutcome checkin(long userId, long nowMs) {}  // entry_key "checkin:{uid}:{day}"
  public CheckinView state(long userId, long nowMs) {}
}
```
- streak：昨行存在 → 昨streak+1 否则 1；`upsertWin` 语义见 mapper `upsert(userId, day, streak, atMs)`（`INSERT … ON DUPLICATE KEY UPDATE streak=VALUES(streak)`——同日重复由 ledger uk 挡发币，行更新无害）；`row(userId)` 按 `updated_at DESC LIMIT 1`。`nextReward = REWARDS[streakToday % 7]`（已打卡 → 明日档；未打卡 → 今日应得档）。
- reasonKey 落 `checkin`（reasonKey 自动 kebab）。ledger `reason VARCHAR(16)` 装得下。

- [ ] Step 1: 失败测试：首日打卡 streak=1 +20、次日连续 streak=2 +30、断日 streak 回 1 +20；同日二打 `granted==0`（Review Focus #2 跨日：clock 从 day 边界挪 1ms → 可再打卡且 streak+1）；REWARDS 第 7 天 120、第 8 天回 20。
- [ ] Step 2: FAIL → Step 3 实现（controller：POST 走 `checkin()`，`error` 非 null → fail；GET 走 `state()`）。
- [ ] Step 4: 全绿。Commit（`feat(game): 7 天连续打卡（幂等发币入净增封顶）`）。

### Task 5: venue 驱动门票 + Table 费用快照 + 结算读快照（R4）

**Files:**
- Modify: `service/GameHub.java`（queueJoin 1004-1028、settleQueueIntoTable 588-606、ctor 注入 `GameOpsCatalog ops`）
- Modify: `service/Table.java`（+`ticketFee/ticketReward` 字段 + `setTicketSnapshot(int,int)` + accessors；字段区 96-133 附近）
- Modify: `service/GameSettlementService.java`（`GameContext` +`int ticketFee,int ticketReward`；reward 202-208 与 `refundTicket` 227-232 改读 ctx；`recordStart` 签名 +两 int 透传）
- Modify: `persistence/GameMatchMapper.java`（INSERT 列 + `ticket_fee, ticket_reward`）
- Modify: `protocol/GameErrorCode.java`（+`VENUE_CLOSED`）
- Modify: `api/GameApiController.java`（+`GET /venues` → enabled 行 `[{capacity,preset,ticket,label,fee,reward}]`，鉴权同其余 game 路由）
- Test: 现有 `GameHubTest` 增例 + `GameSettlementServiceTest` 增例 + controller 增例（`GET /venues` 36 行）

**Interfaces:**
- Consumes: `GameOpsCatalog.venue(capacity, presetId, ticketId)`（Task 2）；`GameAutoConfiguration` 给 Hub 传入 catalog bean（`@Value("${game.ops.refreshMs:30000}")`）。
- Produces: `Table.ticketFee()/ticketReward()`（0 = 无门票态）；`GameContext(..., int ticketFee, int ticketReward, ...)`——既有构造点全为测试，一并改。

- [ ] Step 1: 失败测试三例：① `venue.enabled=false` → `queue.join` 回 `VENUE_CLOSED`，钱包不动、不入队（Review Focus #1 前半）；② 成局后 `table.ticketFee()==50`（付费时点快照）；③ 把目录行 fee 改成 80 后退款仍按 50（`creditTicketRefund` → ledger `ticket-refund` delta=+50），胜利奖励按付费时点 reward。
- [ ] Step 2: FAIL → Step 3 实现：queueJoin 读 `ops.venue(...)`（null→`VENUE_CLOSED`），fee 从 VenueRow；`ticketQueue` 值换存 `GameOpsCatalog.Venue`；settle 时 `table.setTicketSnapshot(v.fee(), v.reward())`；settlement 两处读 ctx；recordStart INSERT 加列（Hub `recordStartIfNeeded` 886-891 传 `table.ticketFee(), table.ticketReward()`）。
- [ ] Step 4: 全绿（Coins.TICKETS 保留仅作 seed 参照，生产读路径清零——grep `Coins.TICKETS` 生产代码应只剩注释）。Commit（`feat(game): 门票数值入 game_venue，扣费快照进 Table，退款/奖励读快照`）。

### Task 6: 房间 TTL 回收 + Hub 房间可见/强关

**Files:**
- Modify: `service/Table.java`（+`lastActivityAt`，join/leave/handleGame/kick 处刷新；`lastActivity()` accessor）
- Modify: `service/GameHub.java`（tick 1114-1123 第 5 步 `recycleRooms(now)`；+`List<RoomBrief> roomsSnapshot(long now)`、+`boolean adminCloseRoom(String roomCode, long now)`；ctor +`@Nullable RoomTtl`）
- Modify: `config/GameAutoConfiguration.java`（`@Value("${game.room.idleTtlMs:600000}")`、`@Value("${game.room.activeTtlMs:14400000}")` → `new GameHub.RoomTtl(idle, active)`）
- Test: `GameHubTest` 增例

**Interfaces:**
- Produces:
```java
public record RoomTtl(long idleMs, long activeMs) {}            // GameHub 嵌套
public record RoomBrief(String roomCode, String hostId, List<String> memberIds, long idleMs) {} // GameHub 嵌套
```
- 回收判据（仅 FRIEND 桌）：`phase==WAITING && 无在线成员 && now-createdAt>idleMs` → close(true)；`phase==WAITING && 有成员 && now-lastActivity>activeMs` → close(true)；playing/placing 永不收（Review Focus #4）。走既有 `table.close(true)` + `sync(table)` 清理腿。

- [ ] Step 1: 失败测试：空好友房 clock+600s → 成员 FakeConn 收到 `table.closed`、`tables` 移除；playing 桌 clock+4h 不收；`adminCloseRoom` 对不存在房 false、对存在房 true 且成员收关闭事件；`roomsSnapshot` 行数/字段。
- [ ] Step 2: FAIL → Step 3 实现 → Step 4 全绿。Commit（`feat(game): 好友房空闲 TTL 回收（tick 第 5 步）+ 房间快照/强关`）。

### Task 7: 管理面（admin 路由族 + 守卫 + 审计）

**Files:**
- Create: `vvv-game/src/main/java/com/timeline/game/config/AdminTokenSource.java`（`public interface AdminTokenSource { String adminToken(); }`）
- Create: `api/GameAdminController.java`、`persistence/GameAdminLogMapper.java`
- Modify: `config/GameAutoConfiguration.java`（catalog bean + `@Nullable AdminTokenSource` 进 controller 装配说明注释——controller 是 @RestController 组件扫描，构造注入即可）
- Modify（vvv-link）: `vvv-link/src/main/java/com/timeline/vpn/web/common/config/GameAdminLinkConfig.java`（新）：`@Bean AdminTokenSource adminTokenSource() { return () -> Secrets.get("game.admin.token"); }`
- Modify: `protocol/GameErrorCode.java`（+`ADMIN_DISABLED`）
- Test: `api/GameAdminControllerTest.java`

**Interfaces:**
- Produces（路由 base `/api/game/v1/admin`，全部 `GameResponse`）:
  - `GET /admin/venues` → `List<Venue>`（含停用行）
  - `POST /admin/venues` body `{capacity,preset,ticket, fee?,reward?,label?,enabled?,sortOrder?}` → 更新既有行（R2：无行 → `NOT_FOUND` 类错误；fee/reward ∈ [0,999]）
  - `GET /admin/rule-presets`；`POST /admin/rule-presets` body `{id, boardSize?,planeCount?,turnSeconds?,hintAllowed?,enabled?}`（数字过 `Ruleset.validateRuleSet` 等价校验；被 venue 引用的 preset 只许 enabled=false）
  - `GET /admin/rooms`（Task 6 的 `roomsSnapshot`）；`POST /admin/rooms` body `{roomCode}`（`adminCloseRoom`）
  - `GET /admin/economy/status` → `{venuesEnabled, presetsEnabled, roomsOpen, refreshMs}`
- 守卫（包内可测，仿 `adGate`）：`GameErrorCode adminGate(HttpServletRequest)` —— `tokenSource==null || tokenSource.adminToken().isEmpty()` → `ADMIN_DISABLED`；头 `X-Admin-Token` 不等 → `NOT_AUTHED`。每个 handler 先 gate。
- 审计：每个 POST 成功写 `game_admin_log(who=admin-token-holder, action="venue.update"…, payload=json 截 512, at_ms=now)`。

- [ ] Step 1: 失败测试：无 tokenSource → 全路由 `ADMIN_DISABLED`（Review Focus 的 404 关闭语义）；错 token → `NOT_AUTHED`；对 token → venues 列表 36 行；改 fee 后 `catalog.venue(...)` 下轮读到新值（controller 调 `catalog.refresh()`）；非法 fee（-1、1000）拒绝；POST 新 preset id 拒绝（R2）。
- [ ] Step 2: FAIL → Step 3 实现（mapper UPDATE 计数 → 0 行即拒绝）→ Step 4 全绿。Commit（`feat(game): /admin 路由族（单 token 守卫 + 审计行）`）。

### Task 8: 闯关（V005 + campaign 服务 + WS cmd + 结算分支）（R5）

**Files:**
- Create: `vvv-game/src/main/resources/db/game/V005__campaign.sql`（`game_campaign_level(seq INT PK, chapter INT, label VARCHAR(32), board_size SMALLINT, plane_count SMALLINT, turn_seconds SMALLINT, hint_allowed TINYINT, bot_tier VARCHAR(8), reward_coins INT)` + `game_campaign_progress(user_id BIGINT, level_seq INT, won TINYINT, best_moves INT, updated_at DATETIME, PRIMARY KEY(user_id, level_seq))`；种子 20 关：ch1-4 各 5 关，quad 依次 8/1/30/hint → 10/1/20/hint → 12/2/20/0 → 14/3/15/0，bot_tier 关 1-5 easy、6-12 normal、13-20 hard，`reward_coins = 30 + 10*(seq-1)`；尾插 `(5, 'campaign levels & progress')`）
- Create: `persistence/GameCampaignMapper.java`、`service/GameCampaignService.java`
- Modify: `protocol/GameCmd.java`（+`CAMPAIGN_START("campaign.start")`、`CAMPAIGN_STATE("campaign.state")`）、`protocol/GameEvt.java`（+`CAMPAIGN_STATE("campaign.state")`）、`protocol/GameErrorCode.java`（+`CAMPAIGN_LOCKED`）
- Modify: `service/GameOpsCatalog.java` + `persistence/GameOpsMapper.java`（本任务首次加 `record CampaignLevel(int seq,int chapter,String label,int boardSize,int planeCount,int turnSeconds,boolean hintAllowed,String botTier,int rewardCoins)` 与 `campaignLevels()/campaignLevel(seq)`；`refresh()` 一并刷）
- Modify: `domain/Coins.java`（`CoinReason` +`CAMPAIGN("闯关奖励")`；`netExempt` += CAMPAIGN）
- Modify: `service/Table.java`（Options +`@Nullable Integer campaignSeq` with-copy；accessor）
- Modify: `service/GameHub.java`（route 增两分支；campaign 建桌走 `newTable(PRACTICE, 2, ruleSet(level), false, null)` + `Options.withCampaign(seq)`；bot 难度 `mapTier(botTier)`；scoreTable campaign 分支）
- Modify: `service/GameSettlementService.java`（GameContext +`@Nullable Integer campaignSeq`；settle 内 won && campaignSeq!=null → `grant(CoinReason.CAMPAIGN, "campaign:"+userId+":"+seq, …rewardCoins)` + `progressMapper.upsertWin(userId, seq, moves, atMs)`；rank/MMR 腿被 withBots=true 现有冻结覆盖，另在 campaign 分支显式跳过 GAME_GRANT）
- Modify: `recordStartIfNeeded`（campaign 桌：mode 传 `"campaign"`、preset 传 `"campaign"`、ticket `"free"`、capacity 2、human_count 1 —— R5 精确）
- Modify: `resources/db/game/audit_integrity_checks.sql`（campaign 分支注释 + 对应检查行）
- h2-schema.sql 同步两表
- Test: `GameCampaignServiceTest.java`、`GameHubTest` 增例、`GameSettlementServiceTest` 增 campaign 例

**Interfaces:**
```java
public final class GameCampaignService {
  public GameCampaignService(GameCampaignMapper mapper, GameOpsCatalog catalog) {}
  public int highestWon(long userId) {}                 // 无进度 0
  public boolean unlocked(long userId, int seq) {}      // seq == highestWon+1
  public record LevelState(int seq, boolean won, Integer bestMoves) {}
  public List<LevelState> states(long userId) {}
}
```
- `GameCampaignMapper`：`progress(userId)`、`upsertWin(userId, seq, moves, atMs)`（`ON DUPLICATE KEY UPDATE won=1, best_moves=LEAST(best_moves,VALUES(best_moves))`）、`bestMovesCount` 不需要——moves 由结算传入（该用户本局 `game_shot` 发数，`GameShotMapper` +`@Select COUNT(*)` `countByMatch(matchId, userId)`）。
- `campaign.state` 应答 evt data：`{levels:[{seq,won,bestMoves}], next:int}`；`campaign.start` 失败回 error 帧（`CAMPAIGN_LOCKED` / level 缺失回 `NOT_FOUND` 类）。

- [ ] Step 1: 失败测试：① start(1) 成功 → 建 PRACTICE 桌（1 bot、规则=level quad）+ `table.campaignSeq()==1`；start(3)（未解锁）→ `CAMPAIGN_LOCKED`；② 打赢 → ledger `campaign:{uid}:1` +reward、`won=1`、start(2) 可进；重放同关第二次结算 → granted=0（uk）且 won 不劣化 best_moves 取小（Review Focus #3）；③ `game_match` 行 mode='campaign', preset='campaign', ticket='free', capacity=2, human_count=1；④ campaign 局不吃 GAME_GRANT、不动段位。
- [ ] Step 2: FAIL → Step 3 实现（botTier 映射：easy→BEGINNER/normal→STANDARD/hard→ADVANCED，一处 `static PresetId mapTier(String)`）→ Step 4 全绿。Commit（`feat(game): 闯关 PvE（practice 管道 + campaign 结算分支 + 严格解锁）`）。

### Task 9: shared 词表 + Dart 端口 + parity（三端常量同步）

**Files:**
- Modify: `packages/shared/src/coins.ts`（`CoinReason` +'checkin'|'campaign'；`COIN_REASON_LABELS` 每日打卡/闯关奖励；`NET_EXEMPT` +campaign）
- Modify: `packages/shared/src/types.ts:26`（`Mode` +'campaign'）
- Create: `packages/shared/src/ops.ts`（`VenueView`、`CheckinView {streak,canCheckin,nextReward}`、`checkinBarText(v)` 纯函数、`CampaignLevelView`、`campaignGroups(levels, states)` 纯函数——按章分组，locked/available/cleared 三态）+ `index.ts` re-export
- Modify: `tool/export-cases/index.mjs`（补 checkin/campaign reason 的 applyCoin 用例）→ 重新 `pnpm cases`
- Modify: `apps/mobile/lib/rules/coins.dart`（reason 词表注释 + label 映射处加 每日打卡/闯关奖励；`_netExempt` 集合 +campaign；新增 `checkinRewards = [20,30,40,50,60,80,120]`）
- Test: `packages/shared/test/ops.test.ts`（checkinBarText/campaignGroups）、`apps/mobile/test/rules_parity_test.dart` 经 cases 自动覆盖新 reason

- [ ] Step 1: TS 失败测试：`checkinBarText({streak:3,canCheckin:false,nextReward:50})=='今日已打卡 · 连击 3 天 · 明日 +50'`；未打卡 `… · 打卡 +40`（文案 spec §5.1）；`campaignGroups` 三态分组。
- [ ] Step 2: FAIL → Step 3 实现 + cases 重生成（用例数只增不减）→ Step 4 `pnpm -r test`、`pnpm cases`、`pnpm parity`、`flutter test` 全绿（Dart parity 读到新 reason 用例）。Commit（`feat(shared): 打卡/闯关词表 + Dart 端口同步（parity）`）。

### Task 10: H5（打卡条 + venues 数据驱动 + 闯关入口）

**Files:**
- Modify: `apps/client/src/net/http.ts`（+`fetchVenues(token)`、`fetchCheckin(token)`、`postCheckin(token)`——复用 auth.ts 的 postJson 口径）
- Modify: `apps/client/src/views/Lobby.vue`（topbar 与 RankCard 之间插打卡条；onMounted 拉 `fetchCheckin`，点击 → postCheckin → 更新条与 `s.coins`；拉取失败隐藏）
- Modify: `apps/client/src/views/Zone.vue`（onMounted `fetchVenues` → 门票 fee/reward 显示与 canAfford 用 venues 行；失败回退 `TICKETS` 常量——Review Focus #5）
- Modify: `apps/client/src/route.ts`（View +'campaign'）+ `AppShell.vue` 分支；Create `apps/client/src/views/Campaign.vue`（章→关列表，点可打 → `socket.send({type:'campaignStart', seq})`）
- Modify: `apps/client/src/net/socket.ts`（toCmd +`campaignStart`→`campaign.start`、`campaignStateRequest`→`campaign.state`；fromEvt +`campaign.state`）与 store（存 `campaign: {levels, next}`）
- Modify: `ProfileSheet.vue`/me 相关 `MODE_TEXT` +'campaign':'闯关'
- Test: `apps/client/test/lobby-model.test.ts` 或新增 `test/ops.test.ts`（fetch stub 按 auth.test.ts 模式：stub fetch 返回 errno0 → 打卡条状态更新；fetch 抛错 → venues 回退常量渲染不变）

- [ ] Step 1: 失败测试（fetch stub：checkin POST url/body；venues 失败回退）。
- [ ] Step 2: FAIL → Step 3 实现 → Step 4 `pnpm --filter client test` + `pnpm build:h5` 通过。Commit。

### Task 11: 小程序镜像（api-mp + lobby + pages/campaign）

**Files:**
- Modify: `apps/mini/src/net/api-mp.ts`（+`get()` helper、`fetchVenues/fetchCheckin/postCheckin`）
- Modify: `apps/mini/src/pages/lobby/lobby.vue`（打卡条：topbar 后、rank-card 前）
- Modify: `apps/mini/src/pages/zone/zone.vue`（venues 数据驱动 + 回退）
- Create: `apps/mini/src/pages/campaign/campaign.vue` + `apps/mini/src/pages.json` 登记 + `route.ts` ROUTES（如走 routeView）+ lobby 入口 navigateTo
- Modify: `apps/mini/src/net/socket-mp.ts`（cmd 映射两条 + evt）与 store
- Modify: `apps/mini/src/pages/me/me.vue` MODE 文案
- Test: `apps/mini/test/api-mp.test.ts` 增例（FakeReq 路由新 url）

- [ ] Step 1: 失败测试 → Step 2 FAIL → Step 3 实现 → Step 4 `pnpm --filter mini test` + `tsc --noEmit` + `pnpm --filter mini build:mp-weixin`（`DONE Build complete.`）。Commit。

### Task 12: Flutter 端口镜像（api + lobby 打卡条 + CampaignScreen）

**Files:**
- Modify: `apps/mobile/lib/net/api.dart`（+`fetchCheckin/postCheckin`（Dio 注入同款；移动端无门票 UI，不接 venues））
- Modify: `apps/mobile/lib/screens/lobby_screen.dart`（ListView 首子打卡条 widget；`_campaignEntry` 按钮 → Navigator push）
- Create: `apps/mobile/lib/screens/campaign_screen.dart`（章分组列表，locked/可打/已通；可打 → `app.send({'type':'campaignStart','seq':seq})`）
- Modify: `apps/mobile/lib/net/commands.dart`（或 cmd 映射处：`campaignStart/campaignState`）、`lib/net/store.dart`（campaign 状态 + mode 'campaign' label 处 `'闯关'`，`me_screen.dart:136` 三分支）
- Test: `apps/mobile/test/screens_test.dart` 增例（大厅找到打卡条文案/闯关入口；FakeAuth 离线打卡条隐藏）

- [ ] Step 1: 失败测试 → Step 2 FAIL → Step 3 实现 → Step 4 `flutter test`、`flutter analyze`（0 err，info 不增）。Commit。

### Task 13: 文档收口（协议词表 + admin curl + 上线单）

**Files:**
- Modify: testserverV 内 `docs/game/protocol.md`（GameCmd javadoc 引用的那份；先 find 定位）：19→21 命令表 + `campaign.state` 事件 + `VENUE_CLOSED/CAMPAIGN_LOCKED/ADMIN_DISABLED` 错误码
- Create: agent-docs `myproject/plane-duel/docs/ops/admin-api.md`（全部 admin 路由 curl 示例，token 用占位符 `<from secrets.properties game.admin.token>`）
- Modify: agent-docs `myproject/plane-duel/deploy/launch-runbook-2026-12-02.md`：§5 jar 重发补 V004/V005 手工迁移步骤（逐条、禁 --force）+ 应用机 secrets.properties 需加 `game.admin.token` 一行（不含真实值）
- 校验：`pnpm -r test`、`pnpm cases`、`pnpm parity`、`mvn -pl vvv-game -am -DskipTests=false test`、`flutter test`/`analyze`、mini `tsc --noEmit`+`build:mp-weixin` —— 全部贴进收口汇报。

- [ ] Step 1–3: 写文档 → 门禁复跑 → Commit（两仓各一）。

---

**执行顺序即任务编号**；1–8 在 testserverV，9–12 在 agent-docs monorepo，13 两仓。每任务独立可上线：Task 3/4 上线即补留存缺口，5–8 行为零变化（种子=现常量），9–12 三端同批发版（R3）。
