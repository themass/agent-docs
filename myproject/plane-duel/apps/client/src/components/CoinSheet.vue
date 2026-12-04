<script setup lang="ts">
/**
 * 金币账本页（spec §廿二.7）：打开即 coinRequest 拉快照，流水倒序、收入绿/支出红。
 * 底部显示当日配额余量（§廿二.2），让玩家对"今天还能拿多少"有数。
 */
import { computed, onMounted } from 'vue'
import { COIN } from '@plane-duel/shared'
import { t } from '../i18n/locale'
import type { GameStore } from '../net/store'
import type { SocketHandle } from '../net/socket'

const props = defineProps<{ store: GameStore; socket: SocketHandle }>()
const emit = defineEmits<{ close: [] }>()
const s = props.store.state

const cl = computed(() => s.coinLedger)
const daily = computed(() => cl.value?.daily ?? null)

function refresh() {
  props.socket.send({ type: 'coinRequest' })
}

function hhmm(at: number): string {
  const d = new Date(at)
  return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

/** 明细图标三型（Task 15 账本约定）：登录/对局/广告各一型，其余归通用 */
function reasonIcon(reason: string): string {
  switch (reason) {
    case 'login':
      return '⌂'
    case 'game':
      return '✈'
    case 'ad':
      return '▶'
    default:
      return '◎'
  }
}

// 打开即拉（账本变动服务端只推余额，明细要靠快照）
onMounted(refresh)
</script>

<template>
  <div class="overlay" role="dialog" :aria-label="t('coins.title')">
    <div class="sheet">
      <div class="head">
        <h2>{{ t('coins.title2') }}</h2>
        <span class="bal">◎ {{ cl?.balance ?? s.coins }}</span>
      </div>

      <ul v-if="cl && cl.entries.length" class="rows">
        <li v-for="e in cl.entries" :key="e.id" :class="{ gain: e.delta > 0 }">
          <span class="icon" :class="e.reason" aria-hidden="true">{{ reasonIcon(e.reason) }}</span>
          <span class="why">{{ t(`coinReason.${e.reason}`) }}</span>
          <span class="when muted">{{ hhmm(e.at) }}</span>
          <span class="delta" :class="e.delta > 0 ? 'up' : 'down'">{{ e.delta > 0 ? `+${e.delta}` : e.delta }}</span>
        </li>
      </ul>
      <p v-else-if="cl" class="muted">{{ t('coins.noLedger') }}</p>
      <p v-else class="muted">{{ t('coins.loadingLedger') }}</p>

      <div v-if="daily" class="caps muted small">
        <span>{{ t('coins.capGame', { used: daily.gameGrants, max: COIN.DAILY_GAME_MAX }) }}</span>
        <span>{{ t('coins.capTicket', { used: daily.ticketPlays, max: COIN.DAILY_TICKET_MAX }) }}</span>
        <span>{{ t('coins.capNet', { used: Math.max(daily.netGain, 0), max: COIN.NET_GAIN_MAX }) }}</span>
      </div>

      <button type="button" class="btn ghost" @click="refresh">{{ t('common.refresh') }}</button>
      <button class="btn primary" @click="emit('close')">{{ t('common.close') }}</button>
    </div>
  </div>
</template>

<style scoped>
.overlay {
  position: fixed;
  inset: 0;
  z-index: 20;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: var(--pd-space-6);
  background: rgb(15 83 109 / 0.35);
  backdrop-filter: blur(3px);
}
.sheet {
  width: 100%;
  max-width: 360px;
  max-height: 82vh;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--pd-space-3);
  padding: var(--pd-space-6) var(--pd-space-4);
  border-radius: var(--pd-radius-card);
  background: var(--pd-card);
  border: 1px solid var(--pd-grid-line);
  box-shadow: var(--pd-shadow);
}
.head {
  width: 100%;
  display: flex;
  align-items: baseline;
  justify-content: space-between;
}
.head h2 {
  margin: 0;
  font-family: var(--font-display);
  font-size: 22px;
  letter-spacing: 0.12em;
}
.bal {
  font-family: var(--font-display);
  font-size: 18px;
  color: var(--pd-warn);   /* 余额=暖金（与 CoinBar/结算金币行同族） */
  font-variant-numeric: tabular-nums;
}
.rows {
  list-style: none;
  margin: 0;
  padding: 0;
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: var(--pd-space-2);
}
.rows li {
  display: grid;
  grid-template-columns: auto 1fr auto auto;
  gap: var(--pd-space-2);
  align-items: center;
  padding: var(--pd-space-2) 10px;
  border-radius: var(--pd-radius-btn);
  background: var(--pd-sea-bottom);
  border: 1px solid var(--pd-grid-line);
  font-size: 14px;
}
.icon {
  width: 22px;
  height: 22px;
  display: grid;
  place-items: center;
  border-radius: 50%;
  font-size: 12px;
  background: var(--pd-raised);
  color: var(--pd-ink-soft);
}
.icon.game {
  color: var(--pd-accent);
}
.icon.ad {
  color: var(--pd-warn);
}
.why {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.when {
  font-size: 12px;
  font-variant-numeric: tabular-nums;
}
.delta {
  font-family: var(--font-display);
  min-width: 44px;
  text-align: right;
  font-variant-numeric: tabular-nums;
}
.delta.up {
  color: var(--pd-ok);
}
.delta.down {
  color: var(--pd-kill);
}
.caps {
  width: 100%;
  display: flex;
  flex-wrap: wrap;
  gap: var(--pd-space-1) 14px;
  font-variant-numeric: tabular-nums;
}
.small {
  font-size: 12px;
}
</style>
