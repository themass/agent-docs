<script setup lang="ts">
/**
 * 个人战绩页（spec §21.4）：段位详情 + 累计统计 + 最近战绩列表。
 * 统计来自 profile 推送；近期战绩 WS 协议不下发，打开本页时从 HTTP
 * /matches/recent 拉一次（失败静默，走"还没有战绩"空态）。
 */
import { computed, onMounted, ref } from 'vue'
import { type GameSummary } from '@plane-duel/shared'
import { t } from '../i18n/locale'
import type { GameStore } from '../net/store'
import { fetchRecent } from '../net/http'
import { getVpnToken } from '../net/socket'

const props = defineProps<{ store: GameStore }>()
const emit = defineEmits<{ close: []; logout: [] }>()
const p = computed(() => props.store.state.profile)

const recent = ref<GameSummary[]>([])
onMounted(async () => {
  try {
    recent.value = await fetchRecent(getVpnToken())
  } catch (e) {
    console.warn('recent matches fetch failed', e)
  }
})

const modeText = (m: string) => t(`me.${m}`)

function timeText(at: number): string {
  const d = new Date(at)
  return `${d.getMonth() + 1}/${d.getDate()} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}
</script>

<template>
  <div v-if="p" class="overlay" role="dialog" :aria-label="t('me.myRecord')">
    <div class="sheet">
      <h2>{{ t(`rank.tier.${p.rank.tier}`) }}</h2>
      <p class="muted">
        {{ t('rank.seasonN', { n: p.season }) }}
        · {{ t('rank.stars', { stars: p.rank.stars }) }}
        <template v-if="p.rank.lossStreak > 0"> · <span class="warn">{{ t('rank.lossStreakShort', { n: p.rank.lossStreak }) }}</span></template>
      </p>

      <div class="stats">
        <div class="stat"><b>{{ p.stats.wins }}</b><span class="muted">{{ t('me.wins') }}</span></div>
        <div class="stat"><b>{{ p.stats.losses }}</b><span class="muted">{{ t('me.losses') }}</span></div>
        <div class="stat"><b>{{ p.stats.streak }}</b><span class="muted">{{ t('me.streak') }}</span></div>
        <div class="stat"><b>{{ p.stats.totalHits }}</b><span class="muted">{{ t('me.totalHits') }}</span></div>
      </div>
      <p class="muted small">{{ t('me.bestLine', { tier: t(`rank.tier.${p.stats.bestTier}`), stars: p.stats.bestStars, games: p.stats.scoringGames }) }}</p>

      <ul v-if="recent.length" class="recent">
        <li v-for="g in recent" :key="g.id" :class="{ win: g.win }">
          <span class="res">{{ g.win ? t('me.wins') : t('me.losses') }}</span>
          <span class="desc">{{ modeText(g.mode) }}{{ t('zone.peopleN', { n: g.capacity }) }} · {{ t(`preset.${g.preset}`) }} · {{ t('result.rankN', { n: g.rank }) }} · {{ t('result.hitsN', { n: g.hits }) }}</span>
          <span class="delta" :class="g.delta > 0 ? 'up' : g.delta < 0 ? 'down' : ''">
            {{ g.delta > 0 ? `+${g.delta}` : g.delta }}
          </span>
          <span class="when muted">{{ timeText(g.at) }}</span>
        </li>
      </ul>
      <p v-else class="muted small">{{ t('me.recentEmpty') }}</p>

      <button class="btn primary" @click="emit('close')">{{ t('common.close') }}</button>
      <button class="btn ghost logout" @click="emit('logout')">{{ t('common.logout') }}</button>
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
  gap: var(--pd-space-2);
  padding: var(--pd-space-6) var(--pd-space-4);
  border-radius: var(--pd-radius-card);
  background: var(--pd-card);
  border: 1px solid var(--pd-grid-line);
  box-shadow: var(--pd-shadow);
  text-align: center;
}
.sheet h2 {
  margin: 0;
  font-family: var(--font-display);
  font-size: 26px;
  letter-spacing: 0.14em;
  color: var(--pd-accent);
}
.sheet p {
  margin: 0;
  font-variant-numeric: tabular-nums;
}
.warn {
  color: var(--pd-kill);
}
.stats {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: var(--pd-space-2);
  width: 100%;
}
.stat {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding: var(--pd-space-2) var(--pd-space-1);
  border-radius: var(--pd-radius-btn);
  background: var(--pd-sea-bottom);
  border: 1px solid var(--pd-grid-line);
}
.stat b {
  font-size: 18px;
  font-family: var(--font-display);
  font-variant-numeric: tabular-nums;
}
.stat span {
  font-size: 11px;
}
.recent {
  list-style: none;
  margin: var(--pd-space-1) 0 0;
  padding: 0;
  width: 100%;
  display: flex;
  flex-direction: column;
  gap: var(--pd-space-2);
  text-align: left;
}
.recent li {
  display: grid;
  grid-template-columns: 32px 1fr auto;
  grid-template-rows: auto auto;
  column-gap: var(--pd-space-2);
  padding: var(--pd-space-2) 10px;
  border-radius: var(--pd-radius-btn);
  background: var(--pd-sea-bottom);
  border: 1px solid var(--pd-grid-line);
  font-size: 13px;
}
.res {
  grid-row: span 2;
  align-self: center;
  font-family: var(--font-display);
  font-size: 16px;
  color: var(--pd-ink-soft);
}
/* 胜/负双编码：色 + 字（胜负字本身已承载语义） */
.win .res {
  color: var(--pd-ok);
}
.desc {
  color: var(--pd-ink);
}
.delta {
  align-self: center;
  font-weight: 600;
  color: var(--pd-ink-soft);
  font-variant-numeric: tabular-nums;
}
.delta.up {
  color: var(--pd-ok);
}
.delta.down {
  color: var(--pd-kill);
}
.when {
  font-size: 11px;
  font-variant-numeric: tabular-nums;
}
</style>
