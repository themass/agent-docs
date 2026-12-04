<script setup lang="ts">
/**
 * 对局页（§6.6 屏 6/7 合一）：routeView 的 play 覆盖 2人对决与 3–4 人混战，
 * 按 game.mode 分支。视觉层 canvas type="2d"（board-canvas.ts，共享 fx 数学），
 * 点击热区是叠在 canvas 上的透明 view 网格（几何常量与 painter 一致）。
 * H5 的 BoardGrid plain 占位在此就是 tapGrid：标签行 + 行号列 + boardSize² 格。
 */
import { computed, getCurrentInstance, ref, watch } from 'vue'
import { onReady, onUnload } from '@dcloudio/uni-app'
import { cellKey, serverClock, type Cell } from '@plane-duel/shared'
import { ensureSession } from '../../net/session'
import { getItem, setItem } from '../../net/storage-mp'
import { buildBoardCells, buildTargetCells, duelHintKeys, SEAT_COLORS } from '../../board-model'
import { createBoardPainter, LABEL_COL_H, LABEL_ROW_W, PAD, CELL_GAP, type PaintCell, type BoardPainter } from '../../board-canvas'
import { needsTwoStep } from '../../place-model'
import { peerStatus, seatLabel } from '../../lobby-model'
import { useRouteGuard } from '../../use-route-guard'
import { t } from '../../i18n/locale'

const { store, socket } = ensureSession()
const s = store.state
useRouteGuard('play')

const table = computed(() => s.table!)
const rules = computed(() => table.value.rules)
const game = computed(() => s.game!)
const isDuel = computed(() => game.value.mode === 'duel')

// ---------- 共用状态 ----------
const paused = computed(() => game.value.phase === 'paused')
const selected = ref<Cell | null>(null)
const selectedKey = computed(() => (selected.value ? cellKey(selected.value) : null))
const pendingKey = ref<string | null>(null) // 对决乐观禁用（Review Focus #1）
watch(
  () => [game.value.you.shots.length, s.error] as const,
  () => (pendingKey.value = null),
)
watch(() => game.value.round, () => (selected.value = null))

// 推理提示开关（存储走 uni storage，口径同 H5 localStorage）
const HINT_KEY = 'plane-duel:hint'
const hintOn = ref(getItem(HINT_KEY) === '1' && rules.value.hintAllowed)
watch(hintOn, (v) => setItem(HINT_KEY, v ? '1' : '0'))

// ---------- 对决 ----------
const opponent = computed(() => game.value.others[0])
const opponentSeat = computed(() =>
  opponent.value === undefined ? null : (table.value.seats.find((x) => x?.playerId === opponent.value!.playerId) ?? null),
)
const opponentNick = computed(() => (opponentSeat.value === null ? t('versus') : seatLabel(opponentSeat.value)))
const withBots = computed(() => table.value.seats.some((x) => x !== null && x.bot))
const myTurn = computed(() => game.value.phase === 'playing' && game.value.turn === s.playerId)
const twoStep = computed(() => needsTwoStep(rules.value, 'duel'))
const duelHints = computed(() =>
  hintOn.value && rules.value.hintAllowed ? duelHintKeys(game.value.you.shots, rules.value.boardSize) : undefined,
)

// ---------- 混战 ----------
const seatOf = (playerId: string): number => table.value.seats.findIndex((x) => x?.playerId === playerId)
const nickOf = (playerId: string): string => table.value.seats.find((x) => x?.playerId === playerId)?.nickname ?? t('common.player')
const isBot = (playerId: string): boolean => {
  const seat = table.value.seats.find((x) => x?.playerId === playerId)
  return seat !== undefined && seat !== null && seat.bot
}
const opponents = computed(() =>
  game.value.others.map((o) => ({
    playerId: o.playerId,
    color: SEAT_COLORS[seatOf(o.playerId) >= 0 ? seatOf(o.playerId) : 0]!,
    alive: o.alive,
    nickname: isBot(o.playerId) ? `🤖 ${nickOf(o.playerId)}` : nickOf(o.playerId),
    planesDestroyed: o.planesDestroyed,
    status: peerStatus(o),
  })),
)
const focus = ref<string | null>(null)
watch(opponents, (list) => {
  if (focus.value !== null && !list.some((o) => o.playerId === focus.value)) focus.value = null
})
const playing = computed(() => game.value.phase === 'playing')
const iAmAlive = computed(() => game.value.you.alive)
const submitted = computed(() => game.value.you.submitted)
const canFire = computed(() => playing.value && iAmAlive.value && !submitted.value)

// ---------- 棋盘数据 → painter ----------
type SrcCell = { row: number; col: number; state?: string; hint?: boolean; marks?: { result: string; color: string }[] }
const enemySrc = computed<SrcCell[]>(() =>
  isDuel.value
    ? buildBoardCells({ boardSize: rules.value.boardSize, shots: game.value.you.shots, planes: [], showPlane: false })
    : buildTargetCells({
        boardSize: rules.value.boardSize,
        shots: game.value.you.shots,
        opponents: opponents.value,
        focus: focus.value,
        hintFor: hintOn.value && rules.value.hintAllowed ? focus.value : null,
      }),
)
const ownSrc = computed(() =>
  buildBoardCells({
    boardSize: rules.value.boardSize,
    shots: game.value.you.incoming,
    planes: game.value.you.planes,
    showPlane: true,
  }),
)

/** 转 painter 输入：合并视图（混战"全部"）按座位序 2×2 小槽，偏移同 H5 BoardCanvas */
function toPaint(cells: SrcCell[]): PaintCell[] {
  const merged = !isDuel.value && focus.value === null
  return cells.map((c) => ({
    row: c.row,
    col: c.col,
    state: c.marks !== undefined && c.marks.length === 0 ? undefined : c.state,
    marks: (c.marks ?? []).map((m, i) =>
      merged
        ? { result: m.result, color: m.color, ox: (i % 2 === 0 ? -1 : 1) * 0.2, oy: (i < 2 ? -1 : 1) * 0.2, scale: 0.5 }
        : { result: m.result, color: m.color, ox: 0, oy: 0, scale: 1 },
    ),
    hint: c.hint === true || (isDuel.value && duelHints.value !== undefined && duelHints.value.has(cellKey(c))),
  }))
}

// ---------- canvas 装配 ----------
const instance = getCurrentInstance()
let enemyPainter: BoardPainter | null = null
let ownPainter: BoardPainter | null = null

/** 与 painter 同一套公式的格几何：点击热区网格要按它摆放 */
function boardGeom(): { s: number; h: number } {
  const win = uni.getWindowInfo ? uni.getWindowInfo() : uni.getSystemInfoSync()
  const w = (win.windowWidth ?? 375) - 24 // 页面左右 padding 12
  const n = rules.value.boardSize
  const s = (w - LABEL_ROW_W - 2 * PAD - (n - 1) * CELL_GAP) / n
  return { s, h: LABEL_COL_H + PAD + n * (s + CELL_GAP) - CELL_GAP + PAD }
}
const geom = ref(boardGeom())

function initBoards(): void {
  geom.value = boardGeom()
  const q = uni.createSelectorQuery().in(instance)
  q.select('#enemy-canvas').fields({ node: true, size: true })
  q.select('#own-canvas').fields({ node: true, size: true })
  q.exec((res) => {
    const [e, o] = (res ?? []) as ({ node: Parameters<typeof createBoardPainter>[0]; width: number; height: number } | null)[]
    if (e?.node) enemyPainter = createBoardPainter(e.node, { width: e.width, height: e.height }, rules.value.boardSize)
    if (o?.node) ownPainter = createBoardPainter(o.node, { width: o.width, height: o.height }, rules.value.boardSize)
    paint()
  })
}
function paint(): void {
  enemyPainter?.render(toPaint(enemySrc.value))
  ownPainter?.render(ownSrc.value.map((c) => ({ row: c.row, col: c.col, state: c.state })))
}
watch([enemySrc, ownSrc, focus, hintOn], paint)

onReady(initBoards)
onUnload(() => {
  enemyPainter?.destroy()
  ownPainter?.destroy()
})

// ---------- 震动与起爆（P6 手感移植；小程序不做音效包） ----------
const vibrate = (style: 'light' | 'heavy'): void => uni.vibrateShort({ style, fail: () => {} })
watch(
  () => game.value.you.shots.length,
  (n, old) => {
    if (n <= old) return
    const shot = game.value.you.shots[n - 1]
    if (shot === undefined) return
    vibrate(shot.result === 'miss' ? 'light' : 'heavy')
    enemyPainter?.burst({ row: shot.row, col: shot.col }, shot.result)
  },
)
watch(
  () => game.value.you.incoming.length,
  (n, old) => {
    if (n <= old) return
    const recent = game.value.you.incoming.slice(old).filter((x) => x.result !== 'miss')
    if (recent.length === 0) return
    const heaviest = recent.some((x) => x.result === 'head') ? 'head' : 'body'
    vibrate('heavy')
    const last = recent[recent.length - 1]!
    ownPainter?.burst({ row: last.row, col: last.col }, heaviest)
  },
)

// ---------- 开炮 ----------
function send(cell: Cell): void {
  pendingKey.value = cellKey(cell)
  vibrate('light')
  socket.send({ type: 'fire', row: cell.row, col: cell.col })
}
function tapEnemy(cell: Cell): void {
  if (isDuel.value) {
    if (!myTurn.value || pendingKey.value !== null) return
    if (!twoStep.value) {
      send(cell)
      return
    }
    selected.value = cell
    return
  }
  if (!canFire.value) return
  selected.value = cell
}
function confirmFire(): void {
  if (!selected.value) return
  send(selected.value)
  selected.value = null
}

function leave(): void {
  if (!s.roomClosed) socket.send({ type: 'leaveRoom' })
  store.resetToLobby()
}

// 倒计时走表
const remain = ref(0)
let clock: ReturnType<typeof setInterval> | undefined
watch(
  () => game.value?.deadlineAt,
  () => {
    if (clock !== undefined) clearInterval(clock)
    const tick = () => (remain.value = Math.max(0, Math.ceil(((game.value?.deadlineAt ?? 0) - serverClock.now(Date.now())) / 1000)))
    tick()
    clock = setInterval(tick, 1000)
  },
  { immediate: true },
)
onUnload(() => clock !== undefined && clearInterval(clock))

const statusText = computed(() => (paused.value ? t('duel.reconnecting') : myTurn.value ? t('duel.yourTurn') : t('duel.aiming')))
function colLabel(c: number): string {
  return 'ABCDEFGHIJKLMNOP'[c] ?? String(c + 1)
}
function pickFocus(id: string | null): void {
  focus.value = id
}
</script>

<template>
  <view class="play">
    <!-- 顶栏：对决显示回合状态，混战显示轮次 -->
    <view class="bar" :class="{ mine: isDuel && myTurn }">
      <text class="status">{{ isDuel ? statusText : t('melee.roundN', { n: game.round ?? 1 }) }}</text>
      <text v-if="!paused" class="count" :class="{ warn: remain <= 5 }">{{ remain }}s</text>
      <text v-else class="muted">{{ t('duel.paused') }}</text>
    </view>

    <text v-if="withBots" class="bots-note">
      {{ table.kind === 'practice' ? t('zone.practiceNote') : t('duel.botsMatch') }}
    </text>

    <!-- 混战：对手切换 -->
    <scroll-view v-if="!isDuel" scroll-x class="tabs">
      <view class="tab" :class="{ on: focus === null }" @tap="pickFocus(null)">{{ t('melee.all') }}</view>
      <view
        v-for="o in opponents"
        :key="o.playerId"
        class="tab"
        :class="{ on: focus === o.playerId, dead: !o.alive }"
        @tap="pickFocus(o.playerId)"
      >
        <view class="dot" :style="{ background: o.color }" />
        <text>{{ o.nickname }}</text>
        <text class="meta muted">{{ o.alive ? `${o.planesDestroyed}/${rules.planeCount}` : t('melee.out') }}</text>
      </view>
    </scroll-view>

    <!-- 敌方 / 目标棋盘：canvas 视觉 + 透明点击网格 -->
    <view class="block">
      <view class="title-row">
        <text class="board-title">
          {{
            isDuel
              ? t('duel.enemyBoard', { nick: opponentNick, destroyed: opponent?.planesDestroyed ?? 0, total: rules.planeCount })
              : focus === null
                ? t('melee.boardMerged')
                : t('melee.boardFocus', { nick: nickOf(focus) })
          }}
        </text>
        <view v-if="rules.hintAllowed" class="hint-toggle" @tap="hintOn = !hintOn">
          <view class="check" :class="{ on: hintOn }" />
          <text>{{ t('duel.hintToggle') }}</text>
        </view>
      </view>
      <view class="stage" :style="{ height: Math.ceil(geom.h) + 'px' }">
        <canvas id="enemy-canvas" type="2d" class="canvas" />
        <view
          class="grid"
          :style="{
            gridTemplateColumns: `18px repeat(${rules.boardSize}, ${geom.s}px)`,
            gridTemplateRows: `13px repeat(${rules.boardSize}, ${geom.s}px)`,
            gap: '2px',
          }"
        >
          <view class="corner" />
          <view v-for="c in rules.boardSize" :key="'h' + c" class="hlabel" />
          <template v-for="r in rules.boardSize" :key="'r' + r">
            <view class="vlabel" />
            <view
              v-for="c in rules.boardSize"
              :key="'c' + r + '-' + c"
              class="hit-cell"
              :class="{ sel: selectedKey === (r - 1) + ':' + (c - 1), pend: pendingKey === (r - 1) + ':' + (c - 1) }"
              @tap="tapEnemy({ row: r - 1, col: c - 1 })"
            />
          </template>
        </view>
      </view>
    </view>

    <button v-if="selected" class="btn primary fire" @tap="confirmFire">
      {{ t('duel.fireAt', { cell: colLabel(selected.col) + (selected.row + 1) }) }}
    </button>
    <text v-else-if="!isDuel && submitted" class="muted center">{{ t('duel.firedWait') }}</text>
    <text v-else-if="!isDuel && iAmAlive" class="muted center">{{ t('duel.tapThenFire') }}</text>

    <view v-if="!isDuel" class="peers">
      <view v-for="o in opponents.filter((x) => x.alive)" :key="o.playerId" class="peer">
        <view class="dot" :style="{ background: o.color }" />
        <text class="muted">{{ o.status }}</text>
      </view>
    </view>

    <!-- 我方海域 -->
    <view class="block own">
      <view class="title-row">
        <text class="board-title">{{ t('duel.ownBoard', { left: rules.planeCount - game.you.planesDestroyed }) }}</text>
        <text v-if="isDuel && game.you.incoming.length" class="muted">
          {{ t('duel.lastShot', { cell: colLabel(game.you.incoming.at(-1)!.col) + (game.you.incoming.at(-1)!.row + 1) }) }}
        </text>
      </view>
      <view class="stage small" :style="{ height: Math.ceil(geom.h * 0.72) + 'px' }">
        <canvas id="own-canvas" type="2d" class="canvas" />
      </view>
    </view>

    <view v-if="!isDuel && !iAmAlive" class="out">
      <text>{{ t('duel.youOut') }}</text>
      <button class="btn ghost" @tap="leave">{{ t('result.toLobby') }}</button>
    </view>
  </view>
</template>

<style lang="scss" scoped>
@import '../../styles/tokens.scss';
.play {
  padding: 12px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 14px;
  border-radius: $pd-radius-card;
  background: $pd-bg-raised;
  border: 1px solid $pd-grid-line;
}
.bar.mine {
  border-color: $pd-accent;
  background: rgba(34, 211, 238, 0.14);
}
.status {
  color: $pd-ink;
  font-weight: 700;
  letter-spacing: 0.04em;
}
.count {
  color: $pd-accent;
  font-variant-numeric: tabular-nums;
}
.count.warn {
  color: $pd-warn;
}
.bots-note {
  text-align: center;
  font-size: $pd-font-caption;
  color: $pd-accent;
}
.tabs {
  white-space: nowrap;
}
.tab {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 10px;
  margin-right: 6px;
  border-radius: $pd-radius-chip;
  border: 1px solid $pd-grid-line;
  color: $pd-ink;
  font-size: 13px;
}
.tab.on {
  border-color: $pd-accent;
  background: rgba(34, 211, 238, 0.12);
}
.tab.dead {
  opacity: 0.45;
}
.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}
.meta {
  font-size: 11px;
  font-variant-numeric: tabular-nums;
}
.block {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.title-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.board-title {
  font-size: $pd-font-caption;
  letter-spacing: 0.1em;
  color: $pd-ink-soft;
}
.hint-toggle {
  display: flex;
  align-items: center;
  gap: 6px;
  color: $pd-ink-soft;
  font-size: $pd-font-caption;
}
.check {
  width: 16px;
  height: 16px;
  border-radius: 4px;
  border: 1px solid $pd-ink-soft;
}
.check.on {
  background: $pd-accent;
  border-color: $pd-accent;
}
.stage {
  position: relative;
  width: 100%;
}
.stage.small {
  width: 72%;
}
.canvas {
  position: absolute;
  left: 0;
  top: 0;
  width: 100%;
  height: 100%;
}
/* 点击热区：几何同 board-canvas（行标签 18px、列标签 13px、格间隙 2） */
.grid {
  position: absolute;
  left: 0;
  top: 0;
  display: grid;
}
.corner,
.hlabel,
.vlabel {
  height: 13px;
}
.vlabel {
  width: 18px;
  height: auto;
}
.hit-cell {
  height: 13px;
  border-radius: $pd-radius-cell;
}
.hit-cell.sel {
  background: rgba(34, 211, 238, 0.25);
  outline: 1px solid $pd-accent;
}
.hit-cell.pend {
  opacity: 0.5;
}
.fire {
  border-radius: $pd-radius-button;
  background: $pd-accent;
  color: $pd-on-accent;
  border: none;
  font-size: $pd-font-body;
}
.peers {
  display: flex;
  gap: 12px;
  justify-content: center;
}
.peer {
  display: flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
}
.center {
  text-align: center;
}
.out {
  display: flex;
  flex-direction: column;
  gap: 10px;
  align-items: center;
  padding: 12px;
  border-radius: $pd-radius-card;
  border: 1px solid $pd-grid-line;
  background: $pd-bg-card;
  color: $pd-ink;
}
.btn {
  border-radius: $pd-radius-button;
  background: $pd-bg-card;
  color: $pd-ink;
  border: 1px solid $pd-hairline;
  font-size: $pd-font-body;
}
.btn.ghost {
  background: transparent;
}
.muted {
  color: $pd-ink-soft;
}
</style>
