<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import type { Cell } from '@plane-duel/shared'
import { cellKey } from '@plane-duel/shared'
import BoardGrid from '../components/BoardGrid.vue'
import Countdown from '../components/Countdown.vue'
import { buildBoardCells } from '../board-model'
import { togglePlane } from '../place-model'
import { t } from '../i18n/locale'
import type { GameStore } from '../net/store'
import type { SocketHandle } from '../net/socket'

const props = defineProps<{ store: GameStore; socket: SocketHandle }>()
const s = props.store.state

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
  buildBoardCells({
    boardSize: rules.value.boardSize,
    shots: [],
    planes: heads.value,
    showPlane: true,
  }),
)

const full = computed(() => heads.value.length >= rules.value.planeCount)
const paused = computed(() => game.value?.phase === 'paused')

const ERRORS = { edge: 'place.headEdgeRule', overlap: 'place.overlap', full: 'place.tapToRemove' } as const

function place(cell: Cell) {
  if (paused.value) return
  const r = togglePlane(heads.value, cell, rules.value)
  heads.value = r.heads
  accepted.value = false
  if (r.error) s.error = ERRORS[r.error]
}

function ready() {
  if (!full.value) return
  props.socket.send({ type: 'placePlane', planes: heads.value })
}

const hint = computed(() => {
  if (accepted.value) return { text: t('common.readyWait'), ok: true }
  if (full.value) return { text: t('place.howto'), ok: false }
  return {
    text: t('place.tapToPlace', { used: heads.value.length, total: rules.value.planeCount }),
    ok: false,
  }
})

function leave() {
  props.socket.send({ type: 'leaveRoom' })
  props.store.resetToLobby()
}
</script>

<template>
  <section class="place">
    <header class="bar">
      <div>
        <div class="label">{{ t('lobby.roomCode') }}</div>
        <div class="code">{{ s.table?.roomCode }}</div>
      </div>
      <div class="right">
        <div class="label">{{ t('place.placingLabel') }}</div>
        <Countdown v-if="!paused" :deadline-at="game?.deadlineAt ?? null" />
        <span v-else class="muted">{{ t('place.paused') }}</span>
      </div>
    </header>

    <p class="hint" :class="{ ok: hint.ok }">{{ hint.text }}</p>

    <BoardGrid
      :board-size="rules.boardSize"
      :cells="cells"
      :disabled="paused || accepted"
      @cell-tap="place"
    />

    <p v-if="paused" class="muted center">{{ t('place.pausedNote') }}</p>

    <button v-if="!accepted" class="btn primary" :disabled="!full" @click="ready">{{ t('place.ready') }}</button>
    <button class="btn ghost" @click="leave">{{ t('common.leaveRoom') }}</button>
  </section>
</template>

<style scoped>
.place {
  display: flex;
  flex-direction: column;
  gap: var(--pd-space-3);
}
.bar {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
}
.label {
  font-size: 11px;
  color: var(--pd-ink-soft);
  letter-spacing: 0.12em;
}
.code {
  font-family: var(--font-display);
  font-size: 26px;
  letter-spacing: 0.18em;
  font-variant-numeric: tabular-nums;
  color: var(--pd-accent);
}
.right {
  text-align: right;
}
.hint {
  margin: 0;
  text-align: center;
}
.hint.ok {
  color: var(--pd-ok);
}
.center {
  text-align: center;
}
/* 自己的飞机 = 主色机身（摆放是自己的资产，不是敌方战果，别用 kill 红） */
.place :deep(.cell.head) {
  background: var(--pd-accent);
}
.place :deep(.cell.head::after) {
  border-color: var(--pd-on-accent);
}
.place :deep(.cell.body) {
  background: var(--pd-hit);
}
</style>
