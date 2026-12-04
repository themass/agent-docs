<script setup lang="ts">
/**
 * 段位榜弹层（spec §21.5）：请求-响应 + 30 秒缓存自刷。
 * 打开即拉一次；缓存超过 30 秒再点刷新。榜单条目没有 playerId（隐私）。
 */
import { computed, onMounted } from 'vue'
import { TIERS } from '@plane-duel/shared'
import { t } from '../i18n/locale'
import type { GameStore } from '../net/store'
import type { SocketHandle } from '../net/socket'

const props = defineProps<{ store: GameStore; socket: SocketHandle }>()
const emit = defineEmits<{ close: [] }>()
const s = props.store.state

const RANK_LIST_TTL_MS = 30_000

const rl = computed(() => s.rankList)
const stale = computed(() => rl.value === null || Date.now() - rl.value.at >= RANK_LIST_TTL_MS)

function refresh() {
  props.socket.send({ type: 'rankListRequest' })
}

// 打开即拉一次；30 秒内的缓存直接展示（§21.5 客户端自刷）
onMounted(() => {
  if (stale.value) refresh()
})
</script>

<template>
  <div class="overlay" role="dialog" :aria-label="t('rank.list')">
    <div class="sheet">
      <div class="head">
        <h2>{{ t('rank.list') }} <span class="muted small">{{ rl ? t('rankList.season', { season: rl.season }) : '…' }}</span></h2>
        <button type="button" class="refresh" :disabled="!stale" @click="refresh">
          {{ rl === null ? t('common.loading') : stale ? t('common.refresh') : t('me.updatedJust') }}
        </button>
      </div>

      <ol v-if="rl && rl.entries.length" class="rows">
        <li v-for="e in rl.entries" :key="e.pos" :class="{ top: e.pos <= 3, me: e.nickname === s.nickname }">
          <span class="pos">{{ e.pos }}</span>
          <span class="nick">{{ e.nickname }}</span>
          <span class="tier">{{ t(`rank.tier.${e.tier}`) }} {{ e.stars }}★</span>
          <span class="wins muted">{{ t('rank.winsN', { n: e.wins }) }}</span>
        </li>
      </ol>
      <p v-else-if="rl" class="muted">{{ t('rankList.empty') }}</p>
      <p v-else class="muted">{{ t('rankList.loading') }}</p>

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
.refresh {
  background: none;
  border: 0;
  color: var(--pd-ink-soft);
  font-size: 13px;
  cursor: pointer;
}
.refresh:disabled {
  cursor: default;
  opacity: 0.6;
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
  grid-template-columns: 32px 1fr auto auto;
  gap: var(--pd-space-2);
  align-items: center;
  padding: var(--pd-space-2) 10px;
  border-radius: var(--pd-radius-btn);
  background: var(--pd-sea-bottom);
  border: 1px solid var(--pd-grid-line);
  font-size: 14px;
}
/* 前三甲：warn 暖金名次（色+位序双编码，榜单本身已按名次排） */
.rows li.top .pos {
  color: var(--pd-warn);
}
.rows li.me {
  outline: 1px solid var(--pd-accent);
}
.pos {
  font-family: var(--font-display);
  color: var(--pd-ink-soft);
  text-align: center;
  font-variant-numeric: tabular-nums;
}
.nick {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.tier {
  font-size: 12px;
  color: var(--pd-accent);
  font-variant-numeric: tabular-nums;
}
.wins {
  font-size: 12px;
  font-variant-numeric: tabular-nums;
}
</style>
