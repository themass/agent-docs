# 角色×形象卡在册目录与生产写入 runbook（2026-11-30）

状态：**内容已入库（main），生产写入未执行**。生产写最后一步按纪律交回协调会话执行；
本文给出可复制的命令序列 + 备份/回滚。104 演练（隔离 sqlite 库 + 真 TOS qa 前缀）已跑通，
结果见 §5。

用户实机投诉「角色列表就一个人、model 列表不见了」的服务端根因与修复：

- 「她是谁」= `/v1/characters`：库里只有 linche/sudai 两行（现网 PG 盘点见 §1）。
- 「她长什么样」= `/v1/hers`：卡播种只给每角色**一张**默认 her（`seed_from_cards`），
  且端上列表按 **命名桥** `<renderer>-<role>-vN` 反推角色
  （Android `HerEngineChoice.roleKeyFromHerId`，weifu-refactor tip 85d2c2bc）。
  OpenDesign 稿里的 `linche-live-v2` / `sudai-simple-v1` 这类 id 会让角色段解析成
  `linche-live` → 卡被静默丢掉。**在册命名按端上代码，不按稿。**

## 1. 现网只读盘点（2026-11-30，104 生产 PG，只读查询）

```
ca_alembic_version          0005_her_pack
ca_character_pack           linche（source=file→已播种）, sudai —— 共 2 行
ca_her_pack published       simple-linche-v1, simple-sudai-v1（source=card, 0fx/0贴/0区）
ca_her_pack 其它            simple-drill-demo-her / simple-drill-postdeploy（retired）,
                            simple-prod-verify-20261130（draft，发布链样本，保留不动）
ca_character_her            linche→simple-linche-v1, sudai→simple-sudai-v1（各 1 条默认）
```

端上「她是谁」网格无过滤（`CharacterListViewModel` 原样渲染 items，limit=50）；
「她长什么样」按命名桥过滤（上面那段 Kotlin）。所以服务端修数据即可，端上不用改。

## 2. 本次在册内容（tools/her_presentations.py，CI 钉死）

4 角色 × 2 形象卡 = 8 行（每角色恰好一个默认）：

| role_id | 简单（默认） | 动态 live2d | fx / 贴纸（live2d 卡） |
|---|---|---|---|
| linche 林澈 | simple-linche-v1 | live2d-linche-v1 | 3 / 2 |
| sudai 苏黛 | simple-sudai-v1 | live2d-sudai-v1 | 3 / 2 |
| shenzhiwei 沈知微（新） | simple-shenzhiwei-v1 | live2d-shenzhiwei-v1 | 3 / 3 |
| taotao 陶陶（新） | simple-taotao-v1 | live2d-taotao-v1 | 4 / 3 |

计数诚实性（这是「卡上 FX/贴纸计数正确」的定义）：

- `effects[].id` ⊆ 端上 `StageEffect.FxAssets` 白名单（tip=24 条）；
  `stickers[].id` ⊆ 端上 `StickerAssetIds`（6 条 sticker_*；`fx_pat_head` 只作舞台特效计）。
- **simple（纸偶）卡声明 0 特效 0 贴纸**：`simple` 走 `LayeredAvatar`，没有 Lottie 特效层
  （`CompanionRoute.kt:841-851`），写非零就是谎。端上对 0 计数的行为是整行不显示
  （`HerListChoice.herMetaLine`），与现状一致。
- `touch_zones[]` 用语义 id head/hand/body/foot + 优先序 hand=0/body=1/head=2/foot=3
  （镜像 `TouchZoneRouter.builtIn`）。**诚实限制：端上目前不消费服务端 touch_zones**
  （触摸声明现读包内 `wardrobe-spec.json`；payload→端侧 mapper 是未开工的新工作，见
  persona/her 架构文档 §3.5）。这里声明是按 2026-11-30 裁决把台账登记进 payload，
  不代表设备行为立刻变化。
- `rights`（裁决 1d）必填并已进 `/v1/hers` detail 透传（`HerDetail.rights` +
  `HerDetailResponse.rights` 两边同时声明——voice_ref/renderer 各栽过一次）。

形象字节现状（占位美术，`scope_note` 已逐卡写明，不假装四个角色四套立绘）：

- `simple-*`：现网已有行（卡桥接，随 APK 资产链的 `demo-avatar-v1` 骨架）。
- `live2d-*`：自家 PSD 经 psd2live 编译的机器人（Android 仓库
  `demos/avatar-lab/app/src/main/assets/original-robot-blindtest/live2d/`，license=own），
  四个角色共用同一套字节（不同 pack_id）。**`live2dcubismcore.min.js` 绝不进包**
  （裁决 1e：专有 Core 走分离通道）。

新增 persona（`agent/characters/`，MIT 出处已在 creator_notes）：
沈知微（心理学家方向）、陶陶（趣味注入师方向）。音色全部经 104 实测可用：
linche=bingjiaojiejie、sudai=tiexinnvyou、shenzhiwei=**cancan**、taotao=**keainvsheng**
（生产火山账号只开通了这 4 个 speaker——其余候选全部
`resource ID mismatch`，加角色前先跑 `tools/probe_voices.py`）。

## 3. 代码改动（已在 main）

1. `agent/characters/shenzhiwei.v2.json`、`taotao.v2.json` —— 两张新 V2 卡。
2. `server/tools/her_presentations.py` —— 在册目录 + 词表/命名桥/rights 校验（纯数据，CI 钉）。
3. `server/tools/seed_her_presentations.py` —— 落库工具：合并式写入（不抹字节）、
   上架闸（无字节拒上架并打印该跑的 publish 命令）、验收自查用**端上判据**。
4. `server/tools/drill_hers_api.py` —— 演练专用最小 HTTP 宿主（allow_all 鉴权，只跑回环）。
5. `service/roles/hers.py::seed_from_cards` —— **播种不再顶掉富 payload**（行已存在时
   字节与呈现字段以库里为准，卡只对 voice_ref 权威）；`test_her_pack_store.py` 钉住。
6. `api/http/routers/hers.py` —— detail 出 `rights`（dataclass + pydantic 两边声明）。
7. `agent/roles/builtin.py` —— 内置人格 id 唯一出处（platform 与 catalog_cache 原先各写一份，
   已合并；加卡不更会在 `test_builtin_personas.py` 红）。

## 4. 生产写入 runbook（交回协调会话执行；最后一步不在本文执行）

前提：main 已部署（`publish.sh --deploy` 会带上 agent/ 与 server/）。生产 PG 已是
0005，**不需要新迁移**。TOS 前缀保持生产 `companion/`。

### 4.0 备份（写前必做）

```bash
ssh 104
sudo -u web bash -lc 'cd /home/web/webroot/companion-agent/server && .venv/bin/python - <<PY
import os, json
from dotenv import load_dotenv; load_dotenv(".env")
import psycopg
rows = {}
with psycopg.connect(host=os.environ["COMPANION_DB_HOST"], port=int(os.environ.get("COMPANION_DB_PORT",5432)),
                     dbname=os.environ["COMPANION_DB_NAME"], user=os.environ["COMPANION_DB_USER"],
                     password=os.environ["COMPANION_DB_PASSWORD"]) as cur:
    for t in ("ca_character_pack","ca_her_pack","ca_character_her"):
        cur.execute(f"select * from {t}")
        cols = [d[0] for d in cur.description]
        rows[t] = [dict(zip(cols, r)) for r in cur.fetchall()]
open("/root/her_seed_backup_20261130.json","w").write(json.dumps(rows, ensure_ascii=False, default=str))
print({k: len(v) for k, v in rows.items()})
PY'
```

### 4.1 播种 persona（幂等，可重跑）

```bash
sudo -u web bash -lc 'cd /home/web/webroot/companion-agent/server && \
  PYTHONPATH=src .venv/bin/python -m tools.seed_character_packs'
# 期望：seeded 4 pack(s): linche, shenzhiwei, sudai, taotao
```

### 4.2 播种卡桥接默认 her（现状两行不变，新角色两行新增）

**先决条件：存量归一（4.2.0）**。2026-11-30 上线实测：生产两条 simple-* 行的
payload 是 1b/1d 之前的旧契约形态——``touch_zones`` 裸区（无 reactions）、
``rights.provenance_url`` 空。写入口（``validate_payload``/``_validate_rights``）
此后对**任何**再 upsert 都拒，而 ``seed_her_packs`` 每次部署都跑、且合并库里现有行
→ 整条 §4.2 卡死。归一按内容真值，不是让校验闭嘴：

```bash
# 先部署含 tools/repair_her_payloads 的 main（webroot git merge --ff-only，工具不用重启 api）
sudo -u web bash -lc 'cd /home/web/webroot/companion-agent/server && \
  PYTHONPATH=src .venv/bin/python -m tools.repair_her_payloads --check'
# 报告形如：[DRY] simple-linche-v1 (simple, published v2) — touch_zones → []、rights.provenance_url → 名册文档
sudo -u web bash -lc 'cd /home/web/webroot/companion-agent/server && \
  PYTHONPATH=src .venv/bin/python -m tools.repair_her_payloads --apply'
# 期望：2 行 WRITTEN（pack_version 各 +1，可接受）；再跑一次 → 「没有旧契约行——全部合规」
```

simple（纸偶）的 zones 归一为**空**：它没有 motion 资产、也没有内置 per-zone slot
词表可引用——给它编 motion_id/cue 就是假装会响。1b 对空 zones 不设义务，
``touch_zones=[]`` 是纸偶唯一合规形态；触摸区登记等端上 wardrobe/mapper 落地再做。
（非 simple 行若带裸区，工具**只报告不自动编**——motion_id 必须引用包里真实存在的
motion group，人工对账修。）

然后：

```bash
sudo -u web bash -lc 'cd /home/web/webroot/companion-agent/server && \
  PYTHONPATH=src .venv/bin/python -m tools.seed_her_packs'
# 归一后期望：seeded 4 her binding(s): linche->simple-linche-v1, shenzhiwei->…, sudai->…, taotao->…
#（旧两行内容未变则不顶 pack_version；新两行 v1）
```

### 4.3 发布四张 live2d 包（真 TOS + 注册；`--pack-id` 决定 her_id）

> **renderer 硬约束（2026-11-30 协调会话，实机取证 HerEngineChoice.kt:18-19）**：只发
> ``renderer ∈ {simple, live2d}``。端上 release 的 ``resolveCallStage``/
> ``engineIdForRenderer`` 把服务端 renderer 直接映射舞台引擎（vrm→VRM、spine→SPINE）
> **没有闸**——发一个 renderer=vrm/spine 的 pack，release 通话页就走 WebView 渲染形象
> （事故面 + spine-webgl 专有运行时许可风险）。talkinghead/rive/duix/tao 同样不发。
> 代码闸有三道，共用同一判据：①写入口 ``upsert→publish_gates``
> （``companion/service/roles/renderer_policy.PUBLISHABLE_RENDERERS``——所有写路径的底线，
> draft 不受限）；②``tools/publish_her_pack``（CLI 早报错）；③名册
> ``her_presentations.validate_presentation``。publish 前自查：
> ``PYTHONPATH=src .venv/bin/python -m tools.seed_her_presentations --check``
> 输出里 renderer 前缀只允许 simple-/live2d-。

> 注意：`publish_her_pack` 顶层 `from tools.` —— **必须 `-m tools.publish_her_pack` 跑**
> （直跑 `tools/publish_her_pack.py` 会 ModuleNotFoundError，memory 已录）。

资产从 Android 仓库取（**排除 live2dcubismcore.min.js**）：

```bash
# Mac：
cd /Users/gqli/work/myandroidTest
git archive origin/weifu-refactor demos/avatar-lab/app/src/main/assets/original-robot-blindtest/live2d \
  | ssh 104 'install -d /home/web/her-assets && tar -x -C /home/web/her-assets'
ssh 104 'rm /home/web/her-assets/demos/avatar-lab/app/src/main/assets/original-robot-blindtest/live2d/live2dcubismcore.min.js'
# 包体只留 model3/moc3/cdi3/physics3/exp3/motion3/texture_00.png；runner/index 不进包
```

每台（pack-id 必须 = `<role>-v1`，her_id 由它拼出）：

```bash
sudo -u web bash -lc 'cd /home/web/webroot/companion-agent/server && \
  PYTHONPATH=src .venv/bin/python -m tools.publish_her_pack \
    --assets-dir /home/web/her-assets/demos/avatar-lab/app/src/main/assets/original-robot-blindtest/live2d \
    --pack-id linche-v1 --renderer live2d --entry-point layout.model3.json \
    --name "林澈 · 动态" --tagline "会动的动态形象，说话有动作" \
    --source hermes --accept --license own'
# 重复同一条，pack-id 换 sudai-v1 / shenzhiwei-v1 / taotao-v1（不带 --role-id：
# 绑定归 seed_her_presentations，publish 带 --role-id 会顶掉默认）
```

### 4.4 落呈现目录（fx/贴纸/触摸区/rights + 绑定；含验收自查）

```bash
sudo -u web bash -lc 'cd /home/web/webroot/companion-agent/server && \
  PYTHONPATH=src .venv/bin/python -m tools.seed_her_presentations'
# 期望结尾：端上可显示卡数/角色：linche=2, shenzhiwei=2, sudai=2, taotao=2 → exit 0
# 注意必须 -m 跑（顶层 from tools. 直跑会 ModuleNotFoundError，口径同 publish_her_pack.py）。
```

已有 simple-* 行会被合并（补 touch_zones/rights → 顶一次 pack_version，这是对账要的）。

### 4.5 验收（分级；端上缓存 5 分钟）

> **smoke token 缺口（2026-11-30 上线实测）**：本仓**没有** smoke token 基础设施——
> `~/.config/ca-smoke/token` 在 104 与 Mac 上都不存在，此前命令照抄会卡死。
> 生产鉴权是 `redis_token`（Java 登录真 token），**不得**为了验收从别处掏用户 token
> （凭据纪律）。所以下面按可得性分三级，任一级绿即算验收面成立：
>
> - **L1 库面盘点（默认，无凭据）**：`tools/repair_her_payloads --check` 之外，
>   用部署自带 env 直接查 `ca_her_pack`/`ca_character_her`（§终态盘点口径：
>   published=8、每角色绑定含 default=simple）。这与 `/v1/hers` 的
>   published-only 代码口径一致，是最强可得证据。
> - **L2 回环 HTTP（无公网鉴权）**：`tools/drill_hers_api.py`（127.0.0.1，allow_all）
>   挂真路由跑一遍 curl——证明路由/分页/签名 URL/persona join 活着。
> - **L3 公网带真 token**：有真 token 时才跑；没有就只跑「无 token 应 401」
>   这一条（证明路由活着，不算内容验收）。
> - **最终 E2E = App 列表**（用户真机）：「她是谁」4 人、「她长什么样」每人 2 张。
>
> **待决**：要不要建一个专用只读 smoke 账号 + token 落 `~/.config/ca-smoke/token`
> 归用户/协调裁决——不是本 runbook 能自造的东西。

```bash
# L3（有真 token 时；TOKEN=... 由你 export，别写死文件路径）
curl -s -H "Authorization: Bearer $TOKEN" \
  "https://api.sspacee.com/v1/characters?limit=50" | jq '.total, [.items[].id]'
# 期望 total≥4；含 shenzhiwei / taotao
curl -s -H "Authorization: Bearer $TOKEN" \
  "https://api.sspacee.com/v1/hers?limit=50" \
  | jq '.total, (.items | group_by(.id | capture("^(?<r>[a-z]+)-(?<role>.+)-v\\d+$").role) | map({role: .[0].role, n: length}))'
# 无 token 的存活探针（不验内容）：
curl -s -o /dev/null -w '%{http_code}\n' "https://api.sspacee.com/v1/characters?limit=50"   # 期望 401
```

进程级 `HerCatalog` 缓存在播种进程外不失效——**API 进程要重启一次**（deploy.sh --restart
已含；单独播种后 `systemctl restart companion-api`）。

### 4.6 回滚

```bash
# 库：按 4.0 备份恢复三张表（先 DELETE 后 INSERT，备份文件就是恢复脚本的数据源）。
# 包：status→retired（不删 TOS 对象）：
#   update ca_her_pack set status='retired' where her_id in (...);
# 卡：新角色下架 = ca_character_pack 删行 + ca_character_her 删绑定 + ca_her_pack retired。
```

## 5. 104 演练结果（隔离 sqlite 库；2026-11-30 全链通过）

演练形态：`/home/web/charseed-drill`（本分支代码 tar 上机）+ sqlite 隔离库
（`COMPANION_DATABASE_URL=sqlite+aiosqlite:////home/web/charseed-drill/drill.db`）+
`tools/drill_hers_api.py` 起 **127.0.0.1:8099** 回环 HTTP（allow_all 鉴权，验收完即杀，
端口已确认关闭）。链 = §4 的 1→4，其中第 3 步用 `build_her_pack.py`（M0 演练形态：
G-A 门 + 确定性 hash，不连 TOS——演练不带对象存储凭据）。

结果摘要（脱敏）：

```text
seed_character_packs   -> seeded 4 pack(s): linche, shenzhiwei, sudai, taotao
seed_her_packs         -> 4 bindings（simple-*-v1 卡桥）
build_her_pack x4      -> G-A 门通过；4 包 hash 各异（linche-v1=6fa31ffa...）
seed_her_presentations -> 8 行 published；端上判据自查 linche=2 shenzhiwei=2 sudai=2 taotao=2
GET /v1/characters     -> total=4（shenzhiwei/taotao 在列，4 个不同 voice_id）
GET /v1/hers           -> total=8，每角色 2 张；simple 卡 0fx/0贴（计数行不渲染），
                          live2d 卡 3fx/2贴（taotao 4/3）
GET /v1/hers/live2d-linche-v1 -> detail 出 rights(own+scope_note)、touch_zones=
                          [hand,body,head,foot]、persona join 正常
```

演练现场发现并修掉的三个坑（已进代码）：

1. `tools/*.py` 顶层 `from tools.` —— 必须 `-m tools.xxx` 跑（本文全部命令已改）。
2. macOS `._*` AppleDouble 文件混进 `*.v2.json` glob（UnicodeDecodeError）→ 上机后先删。
3. `installable()` 卡桥判据曾用**呈现行自己的 renderer** 拼 her_id（见 §5.5 事故）——
   已改为只认卡声明的 `<card.renderer>-<card.asset>`，并加了回归测试。

## 5.5 生产事故（2026-11-30）：演练命令误落生产库

**发生了什么**：复跑幂等性时命令带了 fallback，落到生产 webroot 的 venv + 生产
`.env` 下执行 `seed_her_presentations`，写了**生产** `ca_her_pack` / `ca_character_her`。
这违反本任务「生产写入不自行执行」纪律。只读复核（`/home/web/char_seed_inventory.py`）
确定的改动范围：

| 行 | 事故前 | 事故后 |
|---|---|---|
| `live2d-linche-v1` | 不存在 | 新建 published v1（source=manual、**无 object_key/hash**） |
| `live2d-sudai-v1` | 不存在 | 同上 |
| `simple-linche-v1` | v1（裸卡 payload） | v2（name→「林澈 · 日常」+ zones/rights 合并） |
| `simple-sudai-v1` | v1（裸卡 payload） | v2（同上） |
| `ca_character_her` | 2 条绑定 | +2 条（live2d-*，is_default=False） |

新角色（shenzhiwei/taotao）行未受影响：生产 webroot 没有新卡，播种对它们正确拒绝。
生产 `HerCatalog` 进程级缓存未重启前列表仍是旧值——但两行 live2d 卡一旦被读到就是
「可选、装不上」的死卡（包字节从未发布），必须清掉。

**根因两条，都已修**：
① 命令写法允许 fallback 到生产 venv/.env（本 runbook §4 全部命令不带 fallback；
工具现在**开写前先打印 target db**，隐密码）；
② `installable()` 用 `p.renderer` 拼桥，使 `live2d-linche-v1` 能骑 simple 卡的
`asset=linche-v1` 误判「字节存在」（回归测试：`test_card_bridge_only_accepts_the_cards_own_renderer`）。

**回滚（交协调会话执行；本会话不做生产写）**——把生产 her 表恢复到事故前的 2 行状态，
然后按 §4 的正规序列重放（代码已 main，先部署再播种）：

```bash
ssh -i ~/.ssh/id_ed25519_104_deploy root@104.160.191.87
# 1) 备份三张表（§4.0 的脚本；文件即恢复数据源）
# 2) 精确回滚（单事务；只删/改事故涉及的行）：
sudo -u web bash -lc 'cd /home/web/webroot/companion-agent/server && \
  PGPASSWORD=... psql "$COMPANION_PG_URL" <<SQL
BEGIN;
DELETE FROM ca_character_her WHERE her_id IN ('\''live2d-linche-v1'\'','\''live2d-sudai-v1'\'');
DELETE FROM ca_her_pack      WHERE her_id IN ('\''live2d-linche-v1'\'','\''live2d-sudai-v1'\'');
COMMIT;
SQL'
# 3) simple-* 两行：事故后 v2 是旧契约形态（裸 zones/空 provenance），1b/1d 后
#    任何再 upsert 都拒——**别保留它等「以后自然修好」**。两条路：
#    a) 逐字节回 v1：用 §4.0 备份里这两行的原 payload UPDATE（干净但顶一次版本）；
#    b) 保留 v2 内容、归一契约：跑 §4.2.0 的 repair_her_payloads --apply
#       （zones→[]、provenance→名册文档；coordination 实测推荐这条，少一次手写 SQL）。
#    之后 §4.2 seed_her_packs 才能跑（它合并库里现有行，行不合契约就被写入口拒）。
# 4) systemctl restart companion-api（清 HerCatalog 缓存）后再跑 §4.5 验收 curl。
```

## 6. 交接与遗留（不在本刀）

- 端上第二刀：`HerEngineChoice` 过渡命名桥在绑定 API 出参后删除（架构文档 §3.5）；
  `touch_zones` 的 payload→端侧 mapper 是新增工作（当前端上不消费，见 §2 诚实限制）。
- 端上两处真缺陷（Android 审计取证，交客户端会话）：
  ① 两张 renderer 词表互相矛盾（`HerEngineChoice.engineIdForRenderer` 认 vrm/spine，
  `HerPackSync.herEngineForRenderer` 认 rive/duix/tao——vrm 卡可选但包装不上）；
  ② `simple` 舞台没有 fx 层，fx 白名单对它形同虚设（本刀按此诚实声明 0 计数）。
- 专属立绘/换装美术：`scope_note` 已标占位，出真图后走 publish 新版本（旧对象不覆盖）。
- 火山账号只有 4 个开通 speaker；**第 5 个角色前必须先 `probe_voices.py`**，
  否则新角色语音回合静音+400。
