<script setup lang="ts">
/**
 * 金币（§廿二.7）：打开即 coinRequest 拉快照，流水倒序、收入绿/支出红。
 * 底部当日配额余量让玩家对"今天还能拿多少"有数。
 * Task 22 的激励视频入口挂在本页（看广告得金币）。
 */
import { computed, ref } from 'vue'
import { onShow, onHide, onUnload } from '@dcloudio/uni-app'
import { COIN } from '@plane-duel/shared'
import { ensureSession } from '../../net/session'
import { useAwayGuard } from '../../use-route-guard'
import { REWARDED_AD_UNIT_ID } from '../../config'
import { watchRewarded, type RewardOutcome } from '../../ads/rewarded'
import { t } from '../../i18n/locale'

const { store, socket } = ensureSession()
const s = store.state
useAwayGuard()

const cl = computed(() => s.coinLedger)
const daily = computed(() => cl.value?.daily ?? null)

function refresh(): void {
  socket.send({ type: 'coinRequest' })
}

// ---------- 看广告得金币（Task 22 弱信任两段式） ----------
const adBusy = ref(false)
let offRaw: (() => void) | null = null
let challengeCb: ((c: string) => void) | null = null

async function watchAd(): Promise<void> {
  if (adBusy.value) return
  adBusy.value = true
  // 一次性 challenge 订阅；页面隐藏也要退订，避免跨页错投
  offRaw = socket.onRaw((evt, data) => {
    if (evt !== 'ad.challenge') return
    const c = typeof data.challenge === 'string' ? data.challenge : null
    if (c !== null && challengeCb !== null) challengeCb(c)
  })
  const outcome: RewardOutcome = await watchRewarded(
    {
      createAd: () =>
        (globalThis as unknown as { wx: { createRewardedVideoAd: (o: { adUnitId: string }) => WxAdLike } }).wx
          .createRewardedVideoAd({ adUnitId: REWARDED_AD_UNIT_ID }),
      sendCmd: (cmd, data) => socket.sendCmd(cmd, data),
      onChallenge: (cb) => {
        challengeCb = cb
        return () => (challengeCb = null)
      },
      toast: (msgKey) => uni.showToast({ title: t(msgKey), icon: 'none' }),
    },
    Date.now(),
  )
  offRaw?.()
  offRaw = null
  challengeCb = null
  adBusy.value = false
  if (outcome === 'rewarded') refresh() // 余额经 coins.now 推送，明细重拉对齐
}

const unbindHide = onHide(() => {
  offRaw?.()
  offRaw = null
})
onUnload(unbindHide)

onShow(refresh) // 打开即拉（账本变动服务端只推余额，明细要靠快照）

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
</script>

<template>
  <view class="coins">
    <view class="head">
      <text class="h1">{{ t('coins.title2') }}</text>
      <text class="bal">◎ {{ cl?.balance ?? s.coins }}</text>
    </view>

    <view class="card">
      <view v-for="e in cl?.entries ?? []" :key="e.id" class="row">
        <view class="icon" :class="e.reason">{{ reasonIcon(e.reason) }}</view>
        <text class="why">{{ t(`coinReason.${e.reason}`) }}</text>
        <text class="when muted">{{ hhmm(e.at) }}</text>
        <text class="delta" :class="e.delta > 0 ? 'up' : 'down'">{{ e.delta > 0 ? `+${e.delta}` : e.delta }}</text>
      </view>
      <text v-if="cl && (cl.entries?.length ?? 0) === 0" class="muted small">{{ t('coins.noLedger') }}</text>
      <text v-if="!cl" class="muted small">{{ t('coins.loadingLedger') }}</text>
    </view>

    <button class="btn primary ad-btn" :disabled="adBusy" @tap="watchAd">
      {{ adBusy ? t('common.loading') : t('ad.watch') }}
    </button>

    <view v-if="daily" class="caps muted">
      <text>{{ t('coins.capGame', { used: daily.gameGrants, max: COIN.DAILY_GAME_MAX }) }}</text>
      <text>{{ t('coins.capTicket', { used: daily.ticketPlays, max: COIN.DAILY_TICKET_MAX }) }}</text>
      <text>{{ t('coins.capNet', { used: Math.max(daily.netGain, 0), max: COIN.NET_GAIN_MAX }) }}</text>
    </view>

    <button class="btn ghost" @tap="refresh">{{ t('common.refresh') }}</button>
  </view>
</template>

<style lang="scss" scoped>
@import '../../styles/tokens.scss';
.coins {
  padding: $pd-space-3;
  display: flex;
  flex-direction: column;
  gap: $pd-space-3;
}
.head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
}
.h1 {
  font-size: 22px;
  color: $pd-ink;
  letter-spacing: 0.12em;
}
.bal {
  font-size: 18px;
  color: $pd-warn;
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
  font-size: 14px;
}
.icon {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  background: $pd-sea-bottom;
  color: $pd-ink-soft;
  font-size: 12px;
  text-align: center;
  line-height: 22px;
}
.icon.game {
  color: $pd-accent;
}
.icon.ad {
  color: $pd-warn;
}
.why {
  flex: 1;
  color: $pd-ink;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.when {
  font-size: 12px;
  font-variant-numeric: tabular-nums;
}
.delta {
  min-width: 44px;
  text-align: right;
  font-variant-numeric: tabular-nums;
}
.delta.up {
  color: $pd-ok;
}
.delta.down {
  color: $pd-kill;
}
.caps {
  display: flex;
  flex-wrap: wrap;
  gap: $pd-space-1 14px;
  font-size: 12px;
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
.ad-btn {
  background: $pd-warn;
  color: #06222b;
  border: none;
}
.ad-btn[disabled] {
  opacity: 0.5;
}
.muted {
  color: $pd-ink-soft;
}
.small {
  font-size: 12px;
}
</style>
