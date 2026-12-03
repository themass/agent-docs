<script setup lang="ts">
/**
 * 摆放（§6.6 屏 5）：点格子放/移飞机（togglePlane 同一手势两语义），
 * 放满点「就绪」提交。棋盘用 view 网格（10×10=100 格，WXSS 够用；
 * 对局页才上 canvas）。倒计时与 H5 Countdown 同款走表。
 */
import { computed, ref, watch } from 'vue'
import { onUnload } from '@dcloudio/uni-app'
import { serverClock, type Cell } from '@plane-duel/shared'
import { ensureSession } from '../../net/session'
import { buildBoardCells } from '../../board-model'
import { togglePlane } from '../../place-model'
import { useRouteGuard } from '../../use-route-guard'
import { t } from '../../i18n/locale'

const { store, socket } = ensureSession()
const s = store.state
useRouteGuard('place')

const rules = computed(() => s.table!.rules)
const game = computed(() => s.game)

/** 本地草稿：点格子即时反馈，放满后点「就绪」才提交 */
const heads = ref<Cell[]>([])
const accepted = ref(false)

// 重开一局（新对局视图）时清空草稿
watch(
  () => game.value?.you.planes,
  (planes) => {
    if (planes && planes.length > 0) {
      accepted.value = true
      heads.value = planes
    }
  },
)

const cells = computed(() =>
  buildBoardCells({ boardSize: rules.value.boardSize, shots: [], planes: heads.value, showPlane: true }),
)

const full = computed(() => heads.value.length >= rules.value.planeCount)
const paused = computed(() => game.value?.phase === 'paused')

const ERRORS = {
  edge: 'place.headEdgeRule',
  overlap: 'place.overlap',
  full: 'place.tapToRemove',
} as const

function place(cell: Cell) {
  if (paused.value) return
  const r = togglePlane(heads.value, cell, rules.value)
  heads.value = r.heads
  accepted.value = false
  if (r.error) s.error = ERRORS[r.error]
}

function submit() {
  if (!full.value) return
  socket.send({ type: 'placePlane', planes: heads.value })
}

const hintText = computed(() => {
  if (accepted.value) return t('common.readyWait')
  if (full.value) return t('place.howto')
  return t('place.tapToPlace', { used: heads.value.length, total: rules.value.planeCount })
})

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

function leave() {
  socket.send({ type: 'leaveRoom' })
  store.resetToLobby()
}
</script>

<template>
  <view class="place">
    <view class="bar">
      <view class="col">
        <text class="label">{{ t('lobby.roomCode') }}</text>
        <text class="code">{{ s.table?.roomCode }}</text>
      </view>
      <view class="col right">
        <text class="label">{{ t('place.placingLabel') }}</text>
        <text v-if="!paused" class="count" :class="{ warn: remain <= 5 }">{{ remain }}s</text>
        <text v-else class="muted">{{ t('place.paused') }}</text>
      </view>
    </view>

    <view class="board">
      <view
        v-for="c in cells"
        :key="c.row + '-' + c.col"
        class="cell"
        :class="c.state"
        @tap="place({ row: c.row, col: c.col })"
      >
        <text v-if="c.state === 'head'" class="mark">▲</text>
        <text v-else-if="c.state === 'body'" class="mark body">■</text>
      </view>
    </view>

    <text class="hint" :class="{ ok: accepted }">{{ hintText }}</text>

    <button class="btn primary" :disabled="!full || accepted" @tap="submit">{{ t('place.ready') }}</button>
    <button class="btn ghost" @tap="leave">{{ t('common.leaveRoom') }}</button>

    <view v-if="s.error" class="toast">{{ t(s.error) }}</view>
  </view>
</template>

<style lang="scss" scoped>
@import '../../styles/tokens.scss';
.place {
  padding: $pd-space-3;
  display: flex;
  flex-direction: column;
  gap: $pd-space-3;
}
.bar {
  display: flex;
  justify-content: space-between;
}
.col {
  display: flex;
  flex-direction: column;
  gap: 4rpx;
}
.right {
  align-items: flex-end;
}
.label {
  font-size: $pd-font-caption;
  color: $pd-ink-soft;
}
.code {
  font-size: 20px;
  color: $pd-ink;
  letter-spacing: 0.15em;
  font-variant-numeric: tabular-nums;
}
.count {
  font-size: 20px;
  color: $pd-accent;
  font-variant-numeric: tabular-nums;
}
.count.warn {
  color: $pd-warn;
}
.board {
  display: grid;
  grid-template-columns: repeat(10, 1fr);
  gap: 2px;
  padding: $pd-space-2;
  border-radius: $pd-radius-card;
  /* §6.1 海面微渐变 + 网格线色由格子边框承担 */
  background: linear-gradient(180deg, $pd-sea-top, $pd-sea-bottom);
  border: 1px solid $pd-grid-line;
}
.cell {
  position: relative;
  aspect-ratio: 1;
  border-radius: $pd-radius-cell;
  border: 1px solid $pd-grid-line;
  background: transparent;
  display: flex;
  align-items: center;
  justify-content: center;
}
/* 语义双编码（§6.1）：机头=▲、机身=■、未中=点、命中=环、击沉=X */
.cell.body {
  background: rgba(34, 211, 238, 0.18);
}
.cell.head {
  background: rgba(34, 211, 238, 0.4);
}
.mark {
  color: $pd-accent;
  font-size: 14px;
}
.mark.body {
  color: rgba(244, 247, 251, 0.7);
  font-size: 10px;
}
.hint {
  text-align: center;
  color: $pd-ink-soft;
  font-size: $pd-font-body;
}
.hint.ok {
  color: $pd-accent;
}
.btn {
  border-radius: $pd-radius-button;
  background: $pd-bg-card;
  color: $pd-ink;
  border: 1px solid $pd-hairline;
  font-size: $pd-font-body;
}
.btn.primary {
  background: $pd-accent;
  color: $pd-on-accent;
  border: none;
}
.btn[disabled] {
  opacity: 0.5;
}
.muted {
  color: $pd-ink-soft;
}
.toast {
  position: fixed;
  left: 50%;
  bottom: 64rpx;
  transform: translateX(-50%);
  padding: $pd-space-2 $pd-space-4;
  border-radius: $pd-radius-chip;
  background: $pd-bg-raised;
  color: $pd-kill;
  font-size: $pd-font-caption;
}
</style>
