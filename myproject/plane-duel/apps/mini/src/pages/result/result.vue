<script setup lang="ts">
/**
 * 结算页（§6.6 屏 8）：H5 ResultSheet 的全屏版。翻牌逐名 120ms stagger 走 CSS。
 * routeView 在 phase=waiting && lastResult && 我在榜上 && !resultDismissed 时
 * 把视图路由到这里；"查看等候室" = store.dismissResult()，守卫自动回 waiting。
 */
import { computed, watch } from 'vue'
import { onLoad } from '@dcloudio/uni-app'
import { type GameResult } from '@plane-duel/shared'
import { ensureSession } from '../../net/session'
import { SEAT_COLORS } from '../../board-model'
import { useRouteGuard } from '../../use-route-guard'
import { INTERSTITIAL_AD_UNIT_ID } from '../../config'
import { INTERSTITIAL_KEY, bumpGames, interstitialDue, showInterstitial, type InterstitialStat } from '../../ads/rewarded'
import { getItem, setItem } from '../../net/storage-mp'
import { t } from '../../i18n/locale'

const { store, socket } = ensureSession()
const s = store.state
useRouteGuard('result')

// 插屏计数（§廿二.4）：每次进结算 = 一局完成（onLoad：dismiss 后不会重开同一结算，
// 而 onShow 会在小程序从后台回前台时再触发——那不该计数）
onLoad(() => {
  const prev = readStat()
  setItem(INTERSTITIAL_KEY, JSON.stringify(bumpGames(prev)))
})

function readStat(): InterstitialStat | null {
  const raw = getItem(INTERSTITIAL_KEY)
  if (!raw) return null
  try {
    const v = JSON.parse(raw) as InterstitialStat
    return typeof v.games === 'number' && typeof v.lastShownAtMs === 'number' ? v : null
  } catch {
    return null
  }
}

const result = computed<GameResult | null>(() => s.table?.lastResult ?? null)
const myRank = computed(() => result.value?.ranking.find((r) => r.playerId === s.playerId)?.rank ?? null)
const total = computed(() => result.value?.ranking.length ?? 0)
const botIds = computed(() => new Set(s.table?.lastResult?.botIds ?? []))
const withBots = computed(() => botIds.value.size > 0)

// 结算出现的一刻：震动反馈（音效包不做，见 duel.vue 注释）
watch(
  result,
  (r) => {
    if (r === null) return
    const win = r.ranking.find((x) => x.playerId === s.playerId)?.rank === 1
    uni.vibrateShort({ style: win ? 'heavy' : 'light', fail: () => {} })
  },
  { immediate: true },
)

const seatOf = (playerId: string): number => s.table!.seats.findIndex((x) => x?.playerId === playerId)
const nickOf = (playerId: string): string => {
  const nick = s.table!.seats.find((x) => x?.playerId === playerId)?.nickname ?? t('common.player')
  return botIds.value.has(playerId) ? `🤖 ${nick}` : nick
}
const colorOf = (playerId: string): string => {
  const i = seatOf(playerId)
  return SEAT_COLORS[i >= 0 ? i : 0]!
}

const coinFlash = computed(() => s.coinFlash)
const coinNote = computed(() => {
  const f = coinFlash.value
  if (!f) return null
  return t('result.coinDelta', { sign: f.delta > 0 ? '+' : '', delta: Math.abs(f.delta) }) + ' · ' + t(`coinReason.${f.reason}`)
})

function roundText(r: { rank: number; eliminatedRound: number | null }): string {
  if (r.eliminatedRound !== null) return t('result.roundN', { n: r.eliminatedRound })
  return r.rank === 1 ? t('result.alive') : '—'
}

function reasonText(): string {
  if (!result.value) return ''
  switch (result.value.reason) {
    case 'head':
      return t('result.headHit')
    case 'allPlanes':
      return t('result.reason.destroyed')
    case 'forfeit':
      return t('result.left')
    case 'lastStanding':
      return t('result.lastStanding')
  }
}

function rematch() {
  socket.send({ type: 'setReady', ready: true, rulesVersion: s.table?.rulesVersion ?? 0 })
}

function dismiss() {
  store.dismissResult() // resultDismissed=true → routeView 回等候室
}

function leave() {
  // §廿二.4：插屏只在这里（结算 → 返回大厅）触发，本地频控 ≥3 局 && ≥5min
  const stat = readStat()
  if (interstitialDue(stat, Date.now())) {
    showInterstitial(INTERSTITIAL_AD_UNIT_ID)
    setItem(INTERSTITIAL_KEY, JSON.stringify({ games: 0, lastShownAtMs: Date.now() }))
  }
  if (!s.roomClosed) socket.send({ type: 'leaveRoom' })
  store.resetToLobby() // 守卫把我们从任何页带回大厅
}
</script>

<template>
  <view v-if="result" class="result">
    <view class="sheet">
      <text class="h1" :class="myRank === 1 ? 'win' : 'lose'">{{ myRank === 1 ? t('result.win') : t('result.rankN', { n: myRank ?? '—' }) }}</text>
      <text class="muted">{{ reasonText() }} · {{ t('result.headCount', { n: total }) }}</text>

      <view class="ranking">
        <view
          v-for="(r, i) in result.ranking"
          :key="r.playerId"
          class="flap"
          :style="{ animationDelay: 120 * i + 'ms' }"
          :class="{ me: r.playerId === s.playerId }"
        >
          <text class="rank">{{ r.rank }}</text>
          <view class="dot" :style="{ background: colorOf(r.playerId) }" />
          <text class="nick">{{ nickOf(r.playerId) }}</text>
          <text class="stat muted">{{ roundText(r) }} · {{ t('result.hitsN', { n: r.hits }) }}</text>
        </view>
      </view>

      <text v-if="withBots" class="bots muted">{{ t('result.botsUnranked') }}</text>
      <text
        v-else-if="s.rankFlash"
        class="rank-note"
        :class="s.rankFlash.delta > 0 ? 'up' : s.rankFlash.delta < 0 ? 'down' : ''"
      >
        {{
          s.rankFlash.delta > 0
            ? t('result.starUp', { tier: t(`rank.tier.${s.rankFlash.tier}`), stars: s.rankFlash.stars })
            : s.rankFlash.delta < 0
              ? t('result.starDown', { tier: t(`rank.tier.${s.rankFlash.tier}`), stars: s.rankFlash.stars })
              : t('result.starSaved')
        }}
      </text>
      <text v-if="coinNote" class="coin-note" :class="coinFlash && coinFlash.delta > 0 ? 'up' : 'down'">{{ coinNote }}</text>

      <button v-if="!s.roomClosed" class="btn primary" @tap="rematch">{{ t('result.again') }}</button>
      <button v-if="!s.roomClosed" class="btn ghost" @tap="dismiss">{{ t('result.viewWaiting') }}</button>
      <button class="btn" :class="s.roomClosed ? 'primary' : 'ghost'" @tap="leave">{{ t('result.toLobby') }}</button>
    </view>
  </view>
</template>

<style lang="scss" scoped>
@import '../../styles/tokens.scss';
.result {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: $pd-space-6;
  background: rgba(4, 8, 18, 0.72);
}
.sheet {
  width: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: $pd-space-3;
  padding: $pd-space-6 $pd-space-4;
  border-radius: $pd-radius-card;
  background: $pd-bg-card;
  border: 1px solid $pd-grid-line;
  text-align: center;
}
.h1 {
  font-size: 34px;
  letter-spacing: 0.16em;
}
.h1.win {
  color: $pd-accent;
}
.h1.lose {
  color: $pd-ink;
}
.ranking {
  width: 100%;
  margin-top: 4px;
  display: flex;
  flex-direction: column;
  gap: $pd-space-2;
}
/* §6.5 逐名翻牌：120ms stagger 绕顶边落下 */
.flap {
  transform-origin: top center;
  animation: flap-in 300ms cubic-bezier(0.2, 1.2, 0.4, 1) backwards;
  display: grid;
  grid-template-columns: 24px 10px 1fr auto;
  gap: $pd-space-2;
  align-items: center;
  padding: $pd-space-2 10px;
  border-radius: $pd-radius-button;
  background: $pd-bg-raised;
  border: 1px solid $pd-grid-line;
  font-size: 13px;
  text-align: left;
}
.flap.me {
  outline: 1px solid $pd-accent;
}
@keyframes flap-in {
  from {
    opacity: 0;
    transform: perspective(600px) rotateX(-72deg);
  }
}
.rank {
  font-size: 16px;
  text-align: center;
  font-variant-numeric: tabular-nums;
  color: $pd-ink;
}
.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}
.nick {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: $pd-ink;
}
.stat {
  font-size: 11px;
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
}
.bots {
  font-size: $pd-font-caption;
}
.rank-note {
  font-size: 13px;
  font-variant-numeric: tabular-nums;
}
.rank-note.up {
  color: $pd-accent;
}
.rank-note.down {
  color: $pd-kill;
}
.coin-note {
  font-size: 14px;
  font-variant-numeric: tabular-nums;
  animation: coin-pop 420ms cubic-bezier(0.2, 1.4, 0.4, 1);
}
.coin-note.up {
  color: $pd-warn;
}
.coin-note.down {
  color: $pd-kill;
}
@keyframes coin-pop {
  0% {
    opacity: 0;
    transform: scale(0.6);
  }
  60% {
    transform: scale(1.12);
  }
}
.btn {
  width: 100%;
  border-radius: $pd-radius-button;
  background: $pd-bg-raised;
  color: $pd-ink;
  border: 1px solid $pd-hairline;
  font-size: $pd-font-body;
}
.btn.primary {
  background: $pd-accent;
  color: $pd-on-accent;
  border: none;
}
.btn.ghost {
  background: transparent;
}
.muted {
  color: $pd-ink-soft;
}
</style>
