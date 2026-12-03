<script setup lang="ts">
/**
 * 等候室（§6.6 屏 4）：房间号、座位表（准备/在线状态）、规则摘要、
 * 准备 / 移出（房主）/ 离开。好友房人满且全员准备才开局；
 * 匹配房首局人齐自动开局，之后"再来一局"= 准备。
 * 规则编辑器留在 H5（§6.6 小程序不做自定义规则编辑）。
 */
import { computed } from 'vue'
import { ensureSession } from '../../net/session'
import { canKick, hasBots, seatLabel } from '../../lobby-model'
import { ruleSummary } from '../../rule-editor-model'
import { useRouteGuard } from '../../use-route-guard'
import { t } from '../../i18n/locale'

const { store, socket } = ensureSession()
const s = store.state
useRouteGuard('waiting')

const table = computed(() => s.table)
const youId = computed(() => s.playerId)
const mySeat = computed(() => table.value?.seats.find((x) => x?.playerId === youId.value) ?? null)
const isHost = computed(() => table.value !== null && table.value.hostId === youId.value)
const ready = computed(() => mySeat.value?.ready ?? false)
const withBots = computed(() => (table.value ? hasBots(table.value) : false))
const seats = computed(() => table.value?.seats ?? [])

function toggleReady() {
  socket.send({ type: 'setReady', ready: !ready.value, rulesVersion: table.value?.rulesVersion ?? 0 })
}

function kick(playerId: string) {
  socket.send({ type: 'kick', playerId })
}

function leave() {
  // 服务端不会给离开者回任何消息，客户端自行复位（route guard 会把我们带回大厅）
  socket.send({ type: 'leaveRoom' })
  store.resetToLobby()
}

function copyCode() {
  if (!table.value) return
  uni.setClipboardData({
    data: table.value.roomCode,
    success: () => uni.showToast({ title: t('room.copied'), icon: 'none' }),
  })
}
</script>

<template>
  <view v-if="table" class="waiting">
    <view class="head">
      <text class="h2">{{ t('lobby.roomCode') }}</text>
      <view class="code-row" @tap="copyCode">
        <text class="code">{{ table.roomCode }}</text>
        <text class="copy muted">{{ t('common.copy') }}</text>
      </view>
      <text class="rules muted">{{ ruleSummary(table.rules) }}</text>
      <text v-if="withBots" class="bots muted small">{{ t('waiting.botAtTable') }} · {{ t('waiting.matchUnranked') }}</text>
    </view>

    <view class="card">
      <view v-for="(seat, i) in seats" :key="i" class="seat">
        <text v-if="seat === null" class="seat-empty muted">{{ t('seat.waitingJoin') }}</text>
        <template v-else>
          <text class="seat-nick" :class="{ me: seat.playerId === youId }">{{ seatLabel(seat) }}</text>
          <text class="seat-state" :class="{ ok: seat.ready, off: !seat.connected }">
            {{ seat.ready ? t('seat.readyOk') : seat.connected ? t('seat.notReady') : t('common.offline') }}
          </text>
          <view v-if="isHost && table && seat.playerId !== youId && canKick(table, seat)" class="kick" @tap="kick(seat.playerId)">{{ t('seat.kick') }}</view>
        </template>
      </view>
    </view>

    <button class="btn primary" @tap="toggleReady">{{ ready ? t('common.unready') : t('common.ready') }}</button>
    <button class="btn ghost" @tap="leave">{{ t('common.leaveRoom') }}</button>

    <view v-if="s.error" class="toast">{{ t(s.error) }}</view>
  </view>
</template>

<style lang="scss" scoped>
@import '../../styles/tokens.scss';
.waiting {
  padding: $pd-space-3;
  display: flex;
  flex-direction: column;
  gap: $pd-space-3;
}
.head {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: $pd-space-1;
}
.h2 {
  font-size: 14px;
  color: $pd-ink-soft;
  letter-spacing: 0.1em;
}
.code-row {
  display: flex;
  align-items: baseline;
  gap: $pd-space-2;
}
.code {
  font-size: 28px;
  color: $pd-accent;
  letter-spacing: 0.2em;
  font-variant-numeric: tabular-nums;
}
.copy {
  font-size: $pd-font-caption;
}
.rules {
  font-size: $pd-font-caption;
}
.card {
  padding: $pd-space-4;
  border-radius: $pd-radius-card;
  background: $pd-bg-card;
  border: 1px solid $pd-grid-line;
  display: flex;
  flex-direction: column;
  gap: $pd-space-2;
}
.seat {
  display: flex;
  align-items: center;
  gap: $pd-space-2;
}
.seat-nick {
  flex: 1;
  color: $pd-ink;
  font-size: 15px;
}
.seat-nick.me {
  color: $pd-accent;
}
.seat-empty {
  flex: 1;
  font-size: 15px;
}
.seat-state {
  color: $pd-ink-soft;
  font-size: $pd-font-caption;
}
.seat-state.ok {
  color: $pd-ok;
}
.seat-state.off {
  color: $pd-kill;
}
.kick {
  color: $pd-kill;
  font-size: $pd-font-caption;
  padding: 4rpx $pd-space-2;
  border: 1px solid rgba(255, 112, 93, 0.4);
  border-radius: $pd-radius-chip;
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
.muted {
  color: $pd-ink-soft;
}
.small {
  font-size: $pd-font-caption;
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
