<script setup lang="ts">
/**
 * 段位卡（spec §21.2）：大厅入口。显示段位名 + 星数 + 赛季号，
 * 点开进个人战绩页；旁边带段位榜入口。v3 服务端不下发 profile 时整卡隐藏。
 */
import { computed } from 'vue'
import { starCap, TIERS } from '@plane-duel/shared'
import { t } from '../i18n/locale'
import type { GameStore } from '../net/store'

const props = defineProps<{ store: GameStore }>()
const s = props.store.state

const p = computed(() => s.profile)
const tierText = computed(() => (p.value ? t(`rank.tier.${p.value.rank.tier}`) : ''))
const isMarshal = computed(() => (p.value?.rank.tier ?? 0) >= TIERS.length - 1)
const cap = computed(() => (p.value ? starCap(p.value.rank.tier) : 0))

const emit = defineEmits<{ open: []; rankList: [] }>()
</script>

<template>
  <div v-if="p" class="rank-card">
    <button type="button" class="card-main" @click="emit('open')">
      <span class="tier">{{ tierText }}</span>
      <span v-if="!isMarshal" class="stars" :aria-label="t('rank.stars', { stars: p.rank.stars })">
        <span v-for="i in cap" :key="i" class="star" :class="{ on: i <= p.rank.stars }" aria-hidden="true" />
      </span>
      <span v-else class="stars marshal">{{ t('rank.stars', { stars: p.rank.stars }) }}</span>
      <span class="meta muted">{{ t('rank.seasonN', { n: p.season }) }} · {{ t('rank.winsN', { n: p.stats.wins }) }}</span>
      <span class="go" aria-hidden="true">›</span>
    </button>
    <button type="button" class="board-btn" @click="emit('rankList')">{{ t('rank.list') }}</button>
  </div>
</template>

<style scoped>
.rank-card {
  display: flex;
  gap: var(--pd-space-2);
  align-items: stretch;
}
.card-main {
  position: relative;
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: var(--pd-space-1);
  align-items: flex-start;
  padding: var(--pd-space-3) 36px var(--pd-space-3) var(--pd-space-4);
  border-radius: var(--pd-radius-card);
  border: 1px solid var(--pd-grid-line);
  background: var(--pd-card);
  color: var(--pd-ink);
  box-shadow: var(--pd-shadow);
  cursor: pointer;
  transition: border-color 120ms ease, background-color 120ms ease;
}
@media (hover: hover) {
  .card-main:hover {
    border-color: var(--pd-accent);
    background: var(--pd-raised);
  }
}
.tier {
  font-family: var(--font-display);
  font-size: 18px;
  letter-spacing: 0.1em;
  color: var(--pd-accent);
  font-variant-numeric: tabular-nums;   /* §6.2 Rajdhani 数字 tabular */
}
.stars {
  display: flex;
  gap: var(--pd-space-1);
}
.stars.marshal {
  font-size: 13px;
  color: var(--pd-ink-soft);
  font-variant-numeric: tabular-nums;
}
.star {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  border: 1px solid var(--pd-accent);
  background: transparent;
}
.star.on {
  background: var(--pd-accent);
}
.meta {
  font-size: 12px;
  font-variant-numeric: tabular-nums;
}
.go {
  position: absolute;
  right: var(--pd-space-4);
  top: 50%;
  transform: translateY(-50%);
  font-size: 20px;
  color: var(--pd-ink-soft);
}
.board-btn {
  padding: 0 var(--pd-space-4);
  border-radius: var(--pd-radius-card);
  border: 1px solid var(--pd-grid-line);
  background: var(--pd-card);
  color: var(--pd-ink-soft);
  font-size: 13px;
  cursor: pointer;
  box-shadow: var(--pd-ring);
}
@media (hover: hover) {
  .board-btn:hover {
    border-color: var(--pd-accent);
    color: var(--pd-ink);
  }
}
</style>
