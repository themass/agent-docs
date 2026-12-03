<script setup lang="ts">
/** 等候室座位表：座位色、昵称（电脑带 🤖）、准备 ✓、掉线、房主、空座、房主移出未准备者。 */
import { ref, watch } from 'vue'
import type { SeatView, TableView } from '@plane-duel/shared'
import { SEAT_COLORS } from '../board-model'
import { canKick, seatLabel } from '../lobby-model'
import { t } from '../i18n/locale'

const props = defineProps<{
  seats: (SeatView | null)[]
  hostId: string | null
  youId: string | null
  /** 当前完整牌桌视图；传入时才显示"移出"按钮 */
  table?: TableView | null
}>()
const emit = defineEmits<{ kick: [playerId: string] }>()

/** 两步确认（原生 confirm 在部分内嵌 webview 里会卡住，页面内自己做） */
const pendingKick = ref<string | null>(null)
watch(() => props.seats.map((x) => x?.playerId).join(','), () => (pendingKick.value = null))

function kickTap(playerId: string) {
  if (pendingKick.value === playerId) {
    pendingKick.value = null
    emit('kick', playerId)
  } else {
    pendingKick.value = playerId
  }
}
</script>

<template>
  <ul class="seats">
    <li
      v-for="(seat, i) in seats"
      :key="i"
      class="seat"
      :class="{ empty: !seat }"
      :style="{ '--seat': SEAT_COLORS[i % SEAT_COLORS.length] }"
    >
      <span class="dot" aria-hidden="true" />
      <template v-if="seat">
        <span class="nick">
          {{ seatLabel(seat) }}<span v-if="seat.playerId === youId" class="muted">{{ t('seat.you') }}</span>
        </span>
        <span v-if="seat.playerId === hostId" class="tag">{{ t('seat.hostTag') }}</span>
        <span v-if="!seat.connected" class="tag warn">{{ t('common.offline') }}</span>
        <span class="state" :class="{ ok: seat.ready }">{{ seat.ready ? t('seat.readyOk') : t('seat.notReady') }}</span>
        <button
          v-if="table && youId && canKick(table, youId, seat)"
          type="button"
          class="kick"
          :class="{ confirm: pendingKick === seat.playerId }"
          @click="kickTap(seat.playerId)"
        >
          {{ pendingKick === seat.playerId ? t('seat.kickConfirm') : t('seat.kick') }}
        </button>
      </template>
      <template v-else>
        <span class="nick muted">{{ t('seat.waitingJoin') }}</span>
      </template>
    </li>
  </ul>
</template>

<style scoped>
.seats {
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: var(--pd-space-2);
}
.seat {
  display: flex;
  align-items: center;
  gap: var(--pd-space-2);
  padding: 10px var(--pd-space-3);
  border-radius: var(--pd-radius-btn);
  background: var(--pd-card);
  border: 1px solid var(--pd-grid-line);
  box-shadow: var(--pd-ring);
  font-size: 15px;
}
.seat.empty {
  border-style: dashed;
  background: transparent;
  box-shadow: none;
}
.dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  background: var(--seat);
  flex: none;
  box-shadow: 0 0 0 3px rgb(25 59 80 / 0.08);  /* 座位色点带一圈 Halo，浅底可读 */
}
.seat.empty .dot {
  background: var(--pd-grid-line);
  box-shadow: none;
}
.nick {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.tag {
  flex: none;
  font-size: 11px;
  padding: 1px 6px;
  border-radius: var(--pd-radius-chip);
  border: 1px solid var(--pd-grid-line);
  color: var(--pd-ink-soft);
}
.tag.warn {
  color: var(--pd-kill);
  border-color: var(--pd-kill);
}
.state {
  flex: none;
  font-size: 12px;
  color: var(--pd-ink-soft);
  font-variant-numeric: tabular-nums;
}
.state.ok {
  color: var(--pd-ok);
}
.kick {
  flex: none;
  padding: 4px 10px;
  border-radius: var(--pd-radius-cell);
  border: 1px solid var(--pd-kill);
  background: transparent;
  color: var(--pd-kill);
  font-size: 12px;
  cursor: pointer;
}
.kick.confirm {
  background: var(--pd-kill);
  color: var(--pd-bg);
}
.muted {
  color: var(--pd-ink-soft);
}
</style>
