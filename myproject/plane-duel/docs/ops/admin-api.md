# 游戏运营后台 API（/api/game/v1/admin/**）

运营层 spec §5.3/§5.4/§5.6（2026-12-02）。实现：`GameAdminController`（testserverV `vvv-game`）。
本页只讲怎么调；字段语义以 `docs/game/protocol.md`（协议仓）为准。

## 0. 鉴权与红线

- 每个请求带 **`X-Admin-Token`** 头。token 在应用机 `secrets.properties` 的
  `game.admin.token` 一行（不入仓、不进 URL、不进 shell history —— 用 read 或文件现读）。
- **未配置即关闭**：`game.admin.token` 缺失/空串 ⇒ 整个路由族一律
  `errno.error = "ADMIN_DISABLED"`，没有默认 token、没有角色体系。
- 头缺失或值不符 ⇒ `NOT_AUTHED`（服务端定长比较，不泄露前缀）。
- nginx 的 `/vvv/api/game/v1/` location 会把 admin 路径也转发出去（`game-routes-sspacee.conf:42`），
  即 admin 面在公网可达、纯靠 token 守。**建议在应用机本机调**（下面示例走
  `127.0.0.1:8888`），token 不上公网链路。

下文所有示例都在**应用机 shell** 里跑（`ssh 104` 之后），token 从 secrets 文件现读、绝不 echo。
secrets 文件在 mboot 启动参数指定的位置（`-Dsecrets.file`，与服务器 checkout 同目录）：

```bash
cd /home/web/webroot/testserverV
# 从 secrets 文件现读，只进变量不进回显（grep+cut 不回显整行以外的内容）
ADMIN_TOKEN=*** -m1 '^game\.admin\.token=' secrets.properties | cut -d= -f2-)
API=http://127.0.0.1:8888/api/game/v1/admin
```

> 变量为空 = 未配置 ⇒ 一律 `ADMIN_DISABLED`。**2026-12-02 线上已配置**：secrets 里已有
> `game.admin.token` 行（当日按 runbook §5 生成），admin 面实测活着（economy 200、
> 错 token ⇒ `NOT_AUTHED`）。换机重建时才需要重新生成。
> **不要把 token 值打进命令回显、日志或 shell history**；curl 走本机 127.0.0.1。

响应统一是 v1 信封：`{"errno":0,"data":…}` / `{"errno":<非0>,"error":"…","data":null}`。

## 1. 场地目录（venue）

一行 = `(capacity, preset, ticket)` 三元组，与 `queue.join` 的 wire key 完全同形（R1）。
种子 36 行 = 3 容量 × 4 预设 × 3 门票，数值 = 现 TICKETS 常量 ⇒ 上线行为零变化。

### 1.1 读全量（含停用行）

```bash
curl -s -H "X-Admin-Token: $ADMIN_TOKEN" "$API/venues"
```

行形状：`{capacity, preset, ticket, label, fee, reward, enabled, sortOrder}`。
GET /venues（玩家面）只回 enabled 行、sort_order 升序；admin 面全量，能看到并恢复停用行。

### 1.2 改一行（只改种子行，无 INSERT/DELETE — R2）

键 = 必填的 `capacity/preset/ticket` 三元组；其余字段缺省 = 保持现值：

```bash
# 把 3 人区 expert 标准场门票从 50 调到 60（胜奖 80→90）
curl -s -X POST -H "X-Admin-Token: $ADMIN_TOKEN" -H 'Content-Type: application/json' \
  -d '{"capacity":3,"preset":"expert","ticket":"standard","fee":60,"reward":90}' \
  "$API/venues"

# 停用某档（queue.join 打进来回 VENUE_CLOSED；玩家面列表隐藏该行）
curl -s -X POST -H "X-Admin-Token: $ADMIN_TOKEN" -H 'Content-Type: application/json' \
  -d '{"capacity":4,"preset":"beginner","ticket":"advanced","enabled":0}' \
  "$API/venues"

# 改展示名 / 排序
curl -s -X POST -H "X-Admin-Token: $ADMIN_TOKEN" -H 'Content-Type: application/json' \
  -d '{"capacity":2,"preset":"standard","ticket":"free","label":"休闲对决","sortOrder":5}' \
  "$API/venues"
```

约束：`fee/reward ∈ [0,999]`（越界 `BAD_RULES`）；`label ≤32 且非空`、`enabled ∈ {0,1,true,false}`、
`sortOrder 任意 int`（形状错 `BAD_SHAPE`）；至少要改一个字段；三元组无行 ⇒ `VENUE_NOT_FOUND`。
成功：本进程 `catalog.refresh()` 立即生效 + 一行 `game_admin_log` 审计；多进程部署时
其它进程按 `refreshMs` 周期追平（等一个刷新周期再验收）。

已进场玩家不受影响：门票费/胜奖读的是 `game_match.ticket_fee/ticket_reward` 付费时点快照（R4）。

## 2. 规则预设（rule_preset）

id 封闭枚举 `beginner/standard/advanced/expert`，不可新增（R2）。

```bash
curl -s -H "X-Admin-Token: $ADMIN_TOKEN" "$API/rule-presets"

# 只改 standard 的回合时限 20s→25s（合并现值后整体过 Ruleset 校验，
# boardSize/planeCount 的密度耦合也一并校验）
curl -s -X POST -H "X-Admin-Token: $ADMIN_TOKEN" -H 'Content-Type: application/json' \
  -d '{"id":"standard","turnSeconds":25}' \
  "$API/rule-presets"

# 停用 beginner（大厅/排队不再出现该预设）
curl -s -X POST -H "X-Admin-Token: $ADMIN_TOKEN" -H 'Content-Type: application/json' \
  -d '{"id":"beginner","enabled":0}' \
  "$API/rule-presets"
```

合并结果不合法 ⇒ `BAD_RULES`；未知 id ⇒ `PRESET_NOT_FOUND`。

## 3. 房间（内存态，重启即失 — §5.4 决策）

```bash
# 开放好友房快照：{roomCode, hostId, memberIds, idleMs}
curl -s -H "X-Admin-Token: $ADMIN_TOKEN" "$API/rooms"

# 强关一间（成员收 table.closed）；不存在/已关 ⇒ ROOM_NOT_FOUND
curl -s -X POST -H "X-Admin-Token: $ADMIN_TOKEN" -H 'Content-Type: application/json' \
  -d '{"roomCode":"123456"}' \
  "$API/rooms"
```

Hub 未装配时这两条一律 `UNSUPPORTED`。

## 4. 经济总览（只读）

```bash
curl -s -H "X-Admin-Token: $ADMIN_TOKEN" "$API/economy/status"
```

`{venuesEnabled, presetsEnabled, roomsOpen, refreshMs}`；rooms 未装配记 `-1`。

## 5. 审计

每个成功写落一行 `game_admin_log`（who 固定 `admin`，action ∈
`venue.update/preset.update/room.close`，payload = 请求 body JSON 截 512）。核查：

```sql
SELECT at_ms, action, payload FROM vpn.game_admin_log ORDER BY id DESC LIMIT 20;
```

审计腿故障不回滚业务写（§5.6）；日志面另有兜底监控。

## 6. 闯关目录不在 admin 面（R5）

`game_campaign_level` 20 关是种子目录（V005），admin 不可编辑——关卡参数即玩法内容。
改目录走 SQL + 发版，见 runbook §5。
