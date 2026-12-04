<script setup lang="ts">
/**
 * 我的（§6.6 屏 9）：H5 的 ProfileSheet + RankListSheet 在无弹层的小程序里
 * 合成一页两段：?tab=rank 直达段位榜段。段位榜 30 秒自刷口径同 H5。
 * 近期战绩走 HTTP /matches/recent（WS 不下发），失败静默空态。
 */
import { computed, ref } from 'vue'
import { onLoad, onShow } from '@dcloudio/uni-app'
import { type GameSummary } from '@plane-duel/shared'
import { ensureSession, destroySession } from '../../net/session'
import { fetchRecent } from '../../net/api-mp'
import { getVpnToken } from '../../net/socket-mp'
import { useAwayGuard } from '../../use-route-guard'
import { t } from '../../i18n/locale'

const { store, socket } = ensureSession()
const s = store.state
// 工具页守卫：对局开始时（table 推到 waiting/place/play/result）把用户接走
useAwayGuard()

const tab = ref<'me' | 'rank'>('me')
onLoad((q) => {
  if (q?.tab === 'rank') tab.value = 'rank'
})

const p = computed(() => s.profile)

const recent = ref<GameSummary[]>([])
const recentLoaded = ref(false)
async function loadRecent(): Promise<void> {
  try {
    recent.value = await fetchRecent(getVpnToken())
  } catch {
    // 静默：走"还没有战绩"空态（H5 同款）
  }
  recentLoaded.value = true
}

// 段位榜：打开即拉；缓存 30 秒内不重拉（§21.5）
const RANK_LIST_TTL_MS = 30_000
const rl = computed(() => s.rankList)
const stale = computed(() => rl.value === null || Date.now() - rl.value.at >= RANK_LIST_TTL_MS)
function refreshRank(): void {
  socket.send({ type: 'rankListRequest' })
}

onShow(() => {
  if (!recentLoaded.value) void loadRecent()
  if (tab.value === 'rank' && stale.value) refreshRank()
})

const modeText = (m: string): string => t(`me.${m}`)
const presetText = (id: string): string => t(`preset.${id}`)

function timeText(at: number): string {
  const d = new Date(at)
  return `${d.getMonth() + 1}/${d.getDate()} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
}

function pickTab(v: 'me' | 'rank'): void {
  tab.value = v
  if (v === 'rank' && stale.value) refreshRank()
}

function logout(): void {
  destroySession()
  uni.reLaunch({ url: '/pages/login/login' })
}
</script>

<template>
  <view class="me">
    <view class="tabs">
      <view class="tab" :class="{ on: tab === 'me' }" @tap="pickTab('me')">{{ t('me.recordTab') }}</view>
      <view class="tab" :class="{ on: tab === 'rank' }" @tap="pickTab('rank')">{{ t('rank.list') }}</view>
    </view>

    <!-- 战绩段 -->
    <block v-if="tab === 'me'">
      <view v-if="p" class="head">
        <text class="tier">{{ t(`rank.tier.${p.rank.tier}`) }}</text>
        <text class="muted">
          {{ t('rank.seasonN', { n: p.season }) }} · {{ t('rank.stars', { stars: p.rank.stars }) }}
          <text v-if="p.rank.lossStreak > 0" class="warn"> · {{ t('rank.lossStreakShort', { n: p.rank.lossStreak }) }}</text>
        </text>
      </view>

      <view v-if="p" class="stats">
        <view class="stat"><text class="num">{{ p.stats.wins }}</text><text class="muted small">{{ t('me.wins') }}</text></view>
        <view class="stat"><text class="num">{{ p.stats.losses }}</text><text class="muted small">{{ t('me.losses') }}</text></view>
        <view class="stat"><text class="num">{{ p.stats.streak }}</text><text class="muted small">{{ t('me.streak') }}</text></view>
        <view class="stat"><text class="num">{{ p.stats.totalHits }}</text><text class="muted small">{{ t('me.totalHits') }}</text></view>
      </view>
      <text v-if="p" class="muted small center">
        {{ t('me.bestLine', { tier: t(`rank.tier.${p.stats.bestTier}`), stars: p.stats.bestStars, games: p.stats.scoringGames }) }}
      </text>

      <view class="card">
        <view v-for="g in recent" :key="g.id" class="row" :class="{ win: g.win }">
          <text class="res" :class="{ win: g.win }">{{ g.win ? t('me.wins') : t('me.losses') }}</text>
          <view class="grow">
            <text class="desc">{{ modeText(g.mode) }}{{ t('zone.peopleN', { n: g.capacity }) }} · {{ presetText(g.preset) }} · {{ t('result.rankN', { n: g.rank }) }} · {{ t('result.hitsN', { n: g.hits }) }}</text>
            <text class="when muted">{{ timeText(g.at) }}</text>
          </view>
          <text class="delta" :class="g.delta > 0 ? 'up' : g.delta < 0 ? 'down' : ''">{{ g.delta > 0 ? `+${g.delta}` : g.delta }}</text>
        </view>
        <text v-if="recent.length === 0" class="muted small">{{ t('me.recentEmpty') }}</text>
      </view>

      <button class="btn ghost logout" @tap="logout">{{ t('common.logout') }}</button>
    </block>

    <!-- 段位榜段 -->
    <block v-else>
      <view class="head between">
        <text class="h2">{{ t('rank.list') }} <text class="muted small">{{ rl ? t('rankList.season', { season: rl.season }) : '…' }}</text></text>
        <text class="refresh muted" @tap="refreshRank">{{ rl === null ? t('common.loading') : stale ? t('common.refresh') : t('me.updatedJust') }}</text>
      </view>
      <view class="card">
        <view
          v-for="e in rl?.entries ?? []"
          :key="e.pos"
          class="row"
          :class="{ top: e.pos <= 3, me: e.nickname === s.nickname }"
        >
          <text class="pos" :class="{ top: e.pos <= 3 }">{{ e.pos }}</text>
          <text class="nick grow">{{ e.nickname }}</text>
          <text class="tier-cell">{{ t(`rank.tier.${e.tier}`) }} {{ e.stars }}★</text>
          <text class="muted small">{{ t('rank.winsN', { n: e.wins }) }}</text>
        </view>
        <text v-if="rl && (rl.entries?.length ?? 0) === 0" class="muted small">
          {{ t('rankList.empty') }}
        </text>
        <text v-if="!rl" class="muted small">{{ t('rankList.loading') }}</text>
      </view>
    </block>
  </view>
</template>

<style lang="scss" scoped>
@import '../../styles/tokens.scss';
.me {
  padding: $pd-space-3;
  display: flex;
  flex-direction: column;
  gap: $pd-space-3;
}
.tabs {
  display: flex;
  gap: $pd-space-2;
}
.tab {
  padding: $pd-space-2 $pd-space-4;
  border-radius: $pd-radius-chip;
  border: 1px solid $pd-grid-line;
  color: $pd-ink-soft;
  font-size: 15px;
}
.tab.on {
  color: $pd-accent;
  border-color: $pd-accent;
  background: rgba(34, 211, 238, 0.12);
}
.head {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: $pd-space-1;
}
.head.between {
  flex-direction: row;
  justify-content: space-between;
  align-items: baseline;
}
.tier {
  font-size: 26px;
  color: $pd-accent;
  letter-spacing: 0.14em;
}
.h2 {
  font-size: 18px;
  color: $pd-ink;
}
.refresh {
  font-size: 13px;
}
.warn {
  color: $pd-kill;
}
.stats {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: $pd-space-2;
}
.stat {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  padding: $pd-space-2 $pd-space-1;
  border-radius: $pd-radius-button;
  background: $pd-bg-card;
  border: 1px solid $pd-grid-line;
}
.num {
  font-size: 18px;
  color: $pd-ink;
  font-variant-numeric: tabular-nums;
}
.card {
  display: flex;
  flex-direction: column;
  gap: $pd-space-2;
  padding: $pd-space-4;
  border-radius: $pd-radius-card;
  background: $pd-bg-card;
  border: 1px solid $pd-grid-line;
}
.row {
  display: flex;
  align-items: center;
  gap: $pd-space-2;
  padding: $pd-space-2 10px;
  border-radius: $pd-radius-button;
  background: $pd-bg-raised;
  border: 1px solid $pd-grid-line;
  font-size: 13px;
}
.row.me {
  outline: 1px solid $pd-accent;
}
.grow {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 2px;
  overflow: hidden;
}
.nick {
  color: $pd-ink;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.res {
  font-size: 16px;
  color: $pd-ink-soft;
}
.res.win {
  color: $pd-ok;
}
.desc {
  color: $pd-ink;
}
.when {
  font-size: 11px;
  font-variant-numeric: tabular-nums;
}
.delta {
  font-weight: 600;
  color: $pd-ink-soft;
  font-variant-numeric: tabular-nums;
}
.delta.up {
  color: $pd-ok;
}
.delta.down {
  color: $pd-kill;
}
.pos {
  width: 32px;
  text-align: center;
  color: $pd-ink-soft;
  font-variant-numeric: tabular-nums;
}
.pos.top {
  color: $pd-warn;
}
.tier-cell {
  font-size: 12px;
  color: $pd-accent;
  font-variant-numeric: tabular-nums;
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
.logout {
  color: $pd-kill;
}
.muted {
  color: $pd-ink-soft;
}
.small {
  font-size: 12px;
}
.center {
  text-align: center;
}
</style>
