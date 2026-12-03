<script setup lang="ts">
/**
 * 专区（§6.6 屏 3）：门票档 + 四预设排队（雷达扫描）+ 人机练习 + 公开房间 + 创建好友房。
 * 与 H5 Zone 同语义。排队中点别的档位 = 换队列（服务端 queueJoin 会先退当前队列）。
 * 好友房创建走标准规则一键创建（规则编辑器留 H5；小程序按 §6.6 只做一键 + 公开/私密）。
 */
import { computed, ref } from 'vue'
import { onHide, onLoad, onShow } from '@dcloudio/uni-app'
import { PRESETS, serverClock, venueFee, type Capacity, type PresetId, type TicketId, type VenueView } from '@plane-duel/shared'
import { ensureSession } from '../../net/session'
import { fetchVenues } from '../../net/api-mp'
import { getVpnToken } from '../../net/socket-mp'
import { botFillText, roomListRows } from '../../lobby-model'
import { practiceRequest, ruleSummary } from '../../rule-editor-model'
import { useRouteGuard } from '../../use-route-guard'
import { t } from '../../i18n/locale'

const capacity = ref<Capacity>(2)
// onLoad 先于守卫的 onLoad 注册：?c= 落地后守卫才不会误跳
onLoad((q) => {
  const c = Number(q?.c ?? 2)
  capacity.value = c === 3 || c === 4 ? c : 2
})

const { store, socket } = ensureSession()
const s = store.state
useRouteGuard('zone', capacity)

const PRESET_IDS = Object.keys(PRESETS) as PresetId[]
const TICKET_IDS = ['free', 'standard', 'advanced'] as const
const ticketLabel = (id: TicketId) => t(`ticket.${id}`)
const capacityText = computed(() => (capacity.value === 2 ? t('lobby.zone2') : t(`lobby.zone${capacity.value}`)))

// 门票价目表数据驱动（ops spec §5.2）：GET /venues 成功则按行取值，
// 失败/旧 jar 保持 null → venueFee 回退常量（渲染与旧版逐字一致）。
const venues = ref<readonly VenueView[] | null>(null)
fetchVenues(getVpnToken())
  .then((v) => {
    venues.value = v
    // 当前档被运营停用（行消失）：落回免费场，避免按钮点了没反应
    if (ticket.value !== 'free' && venueFee(v, capacity.value, ticket.value) === null) ticket.value = 'free'
  })
  .catch(() => null)

const ticket = ref<TicketId>('free')
const priceOf = (id: TicketId) => venueFee(venues.value, capacity.value, id)
const canAfford = (id: TicketId) => {
  const p = priceOf(id)
  return p !== null && s.coins >= p.fee
}

/** 只认本专区的队列：在别的专区排队时，这里显示未排队 */
const myQueue = computed(() => (s.queue && s.queue.capacity === capacity.value ? s.queue : null))

// 倒计时要自己走表：服务端只给 botFillAt 时刻（服务器绝对 ms → 必须经 serverClock，perf spec §C）
const now = ref(serverClock.now(Date.now()))
let clock: ReturnType<typeof setInterval> | undefined
onShow(() => {
  clock = setInterval(() => (now.value = serverClock.now(Date.now())), 1000)
  socket.send({ type: 'roomListSubscribe', capacity: capacity.value })
})
onHide(() => {
  if (clock !== undefined) clearInterval(clock)
  socket.send({ type: 'roomListUnsubscribe' })
})

const fillText = computed(() => (myQueue.value ? botFillText(myQueue.value, now.value) : null))
const roomEntries = computed(() => (s.roomList?.capacity === capacity.value ? roomListRows(s.roomList.entries) : null))

function queueJoin(preset: PresetId) {
  socket.send(
    ticket.value === 'free'
      ? { type: 'queueJoin', capacity: capacity.value, preset }
      : { type: 'queueJoin', capacity: capacity.value, preset, ticket: ticket.value },
  )
}

function pickTicket(id: TicketId) {
  if (!canAfford(id)) return
  ticket.value = id
  // 排队中切档 = 换队列；服务端 queueJoin 会退旧队列并退旧票
  if (myQueue.value) queueJoin(myQueue.value.preset)
}

function queueLeave() {
  socket.send({ type: 'queueLeave' })
}

function createPractice(preset: PresetId) {
  socket.send(practiceRequest(capacity.value, preset))
}

function joinListed(tableId: string) {
  socket.send({ type: 'joinListed', tableId })
}

function joinRoom(code: string) {
  if (!/^\d{6}$/.test(code)) {
    s.error = 'lobby.roomCodeRule'
    return
  }
  socket.send({ type: 'joinRoom', roomCode: code })
}

// 好友房：一键创建（标准规则，公开到大厅列表；语义同 H5 defaultCreateRoom）
function createRoom(listed: boolean) {
  socket.send({ type: 'createRoom', capacity: capacity.value, rules: PRESETS.standard, listed })
}

const privateCode = ref('')
function onPrivateCode(e: { detail: { value: string } }) {
  privateCode.value = e.detail.value.replace(/\D/g, '').slice(0, 6)
}

function joinRoomEntry(e: { tableId: string; full: boolean }) {
  if (!e.full) joinListed(e.tableId)
}

function goBack() {
  uni.navigateBack()
}
</script>

<template>
  <view class="zone">
    <view class="head">
      <view class="back" @tap="goBack">‹</view>

      <text class="h1">{{ capacityText }}</text>
      <view class="back" />
    </view>

    <view class="tickets">
      <view
        v-for="id in TICKET_IDS"
        :key="id"
        class="ticket"
        :class="{ on: ticket === id, off: !canAfford(id) }"
        @tap="pickTicket(id)"
      >
        <text class="ticket-name">{{ ticketLabel(id) }}</text>
        <text class="ticket-price" :class="{ free: id === 'free' }">{{ id === 'free' ? '0' : t('ticket.cost', { fee: priceOf(id)?.fee ?? 0 }) }}</text>
        <text v-if="id !== 'free'" class="ticket-sub muted">{{ t('ticket.reward', { reward: priceOf(id)?.reward ?? 0 }) }}</text>
        <text v-else class="ticket-sub muted">{{ t('zone.anytimeQuit') }}</text>
      </view>
    </view>

    <view v-if="myQueue" class="card searching">
      <!-- 雷达扫描（CSS 版，§6.4；小程序 WXSS animation 同款旋转） -->
      <view class="radar" :aria-label="t('zone.matching')">
        <view class="ring r1" />
        <view class="ring r2" />
        <view class="sweep" />
      </view>
      <view class="queue-line">
        {{ t('zone.queuing') }} <text class="strong">{{ myQueue.waiting }}/{{ capacity }}</text>
        <text class="muted"> · {{ t(`preset.${myQueue.preset}`) }}</text>
        <text v-if="myQueue.ticket && myQueue.ticket !== 'free'" class="muted"> · {{ ticketLabel(myQueue.ticket) }}</text>
      </view>
      <text v-if="fillText" class="fill">{{ fillText }}</text>
      <button class="btn ghost" @tap="queueLeave">{{ t('zone.cancelQueue') }}</button>
    </view>

    <view class="presets">
      <view
        v-for="id in PRESET_IDS"
        :key="id"
        class="preset"
        :class="{ on: myQueue?.preset === id }"
        @tap="queueJoin(id)"
      >
        <text class="preset-name">{{ t(`preset.${id}`) }}</text>
        <text class="preset-rules muted">{{ ruleSummary(PRESETS[id]) }}</text>
      </view>
    </view>

    <view class="card">
      <text class="h2">{{ t('zone.practiceTitle') }} <text class="muted small">{{ t('waiting.practice') }}</text></text>
      <text class="muted small">{{ t('zone.botFill') }}</text>
      <view class="chips">
        <view v-for="id in PRESET_IDS" :key="id" class="chip" @tap="createPractice(id)">{{ t(`preset.${id}`) }}</view>
      </view>
    </view>

    <view class="card">
      <text class="h2">{{ t('zone.publicRoom') }}</text>
      <text v-if="roomEntries === null" class="muted small">{{ t('roomList.loading') }}</text>
      <text v-else-if="roomEntries.length === 0" class="muted small">{{ t('zone.noPublicHere') }}</text>
      <view v-for="e in roomEntries" :key="e.tableId" class="room" :class="{ full: e.full }">
        <view class="room-main" @tap="joinRoomEntry(e)">
          <text class="room-title">{{ e.title }}</text>
          <text class="room-sub muted">{{ e.summary }}</text>
        </view>
        <text class="room-seats" :class="{ full: e.full }">{{ e.seatsText }}</text>
      </view>
    </view>

    <view class="card">
      <text class="h2">{{ t('lobby.friends') }}</text>
      <text class="muted small">{{ t('zone.friendNote') }}</text>
      <view class="row">
        <button class="btn" @tap="createRoom(true)">{{ t('zone.createPublic') }}</button>
        <button class="btn" @tap="createRoom(false)">{{ t('zone.createPrivate') }}</button>
      </view>
      <view class="row">
        <input class="field-input grow" type="number" :maxlength="6" :placeholder="t('zone.roomCodeJoin')" :value="privateCode" @input="onPrivateCode" @confirm="joinRoom(privateCode)" />
        <button class="btn" :disabled="privateCode.length !== 6" @tap="joinRoom(privateCode)">{{ t('lobby.joinRoom') }}</button>
      </view>
    </view>

    <view v-if="s.error" class="toast">{{ t(s.error) }}</view>
  </view>
</template>

<style lang="scss" scoped>
@import '../../styles/tokens.scss';
.zone {
  padding: $pd-space-3;
  display: flex;
  flex-direction: column;
  gap: $pd-space-3;
}
.head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
.back {
  width: 72rpx;
  color: $pd-ink-soft;
  font-size: 40rpx;
}
.h1 {
  font-size: 22px;
  color: $pd-ink;
  letter-spacing: 0.1em;
}
.h2 {
  font-size: 14px;
  color: $pd-ink-soft;
  letter-spacing: 0.1em;
}
.tickets {
  display: flex;
  gap: $pd-space-2;
}
.ticket {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 4rpx;
  padding: 20rpx $pd-space-3;
  border-radius: $pd-radius-card;
  border: 1px solid $pd-grid-line;
  background: $pd-bg-card;
}
.ticket.on {
  border-color: $pd-accent;
  background: rgba(34, 211, 238, 0.12);
}
.ticket.off {
  opacity: 0.45;
}
.ticket-name {
  color: $pd-ink;
  font-size: 15px;
}
.ticket-price {
  color: $pd-warn;
  font-size: 13px;
  font-variant-numeric: tabular-nums;
}
.ticket-price.free {
  color: $pd-ink-soft;
}
.ticket-sub {
  font-size: 11px;
}
.card {
  display: flex;
  flex-direction: column;
  gap: 10rpx;
  padding: $pd-space-4;
  border-radius: $pd-radius-card;
  background: $pd-bg-card;
  border: 1px solid $pd-grid-line;
}
.searching {
  align-items: center;
  text-align: center;
}
/* 雷达扫描（§6.4：1.2s/圈；reduced-motion 下小程序没有系统开关——
   文案与"取消排队"承载信息，动画只是氛围） */
.radar {
  position: relative;
  width: 176rpx;
  height: 176rpx;
  border-radius: 50%;
  background: $pd-sea-bottom;
  border: 1px solid $pd-grid-line;
}
.ring {
  position: absolute;
  border: 1px solid rgba(34, 211, 238, 0.35);
  border-radius: 50%;
}
.ring.r1 {
  inset: 18rpx;
}
.ring.r2 {
  inset: 54rpx;
}
.sweep {
  position: absolute;
  inset: 0;
  border-radius: 50%;
  background: conic-gradient(rgba(34, 211, 238, 0.22) 0deg, transparent 70deg);
  animation: sweep 1.2s linear infinite;
}
.sweep::after {
  content: '';
  position: absolute;
  left: 50%;
  top: 0;
  width: 2rpx;
  height: 50%;
  background: $pd-accent;
}
@keyframes sweep {
  to {
    transform: rotate(360deg);
  }
}
.queue-line {
  color: $pd-ink;
  font-size: 15px;
  font-variant-numeric: tabular-nums;
}
.strong {
  color: $pd-accent;
}
.fill {
  color: $pd-accent;
  font-size: 14px;
}
.presets {
  display: flex;
  flex-direction: column;
  gap: 20rpx;
}
.preset {
  display: flex;
  flex-direction: column;
  gap: 4rpx;
  padding: 28rpx $pd-space-4;
  border-radius: $pd-radius-card;
  border: 1px solid $pd-grid-line;
  background: $pd-bg-card;
}
.preset.on {
  border-color: $pd-accent;
  background: rgba(34, 211, 238, 0.12);
}
.preset-name {
  color: $pd-ink;
  font-size: 19px;
  letter-spacing: 0.08em;
}
.preset-rules {
  font-size: 12px;
}
.chips {
  display: flex;
  flex-wrap: wrap;
  gap: $pd-space-2;
}
.chip {
  padding: $pd-space-2 $pd-space-4;
  border-radius: $pd-radius-chip;
  border: 1px solid $pd-grid-line;
  background: $pd-sea-bottom;
  color: $pd-ink;
  font-size: 14px;
}
.room {
  display: flex;
  align-items: center;
  gap: $pd-space-2;
  padding: $pd-space-2 0;
  border-top: 1px solid $pd-grid-line;
}
.room-main {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 4rpx;
}
.room-title {
  color: $pd-ink;
  font-size: 15px;
}
.room-sub {
  font-size: 12px;
}
.room-seats {
  color: $pd-ok;
  font-variant-numeric: tabular-nums;
}
.room-seats.full {
  color: $pd-ink-soft;
}
.room.full {
  opacity: 0.6;
}
.row {
  display: flex;
  gap: $pd-space-2;
  align-items: center;
}
.grow {
  flex: 1;
}
.btn {
  border-radius: $pd-radius-button;
  background: $pd-bg-raised;
  color: $pd-ink;
  border: 1px solid $pd-hairline;
  font-size: $pd-font-body;
}
.btn.ghost {
  background: transparent;
}
.btn[disabled] {
  opacity: 0.5;
}
.field-input {
  background: $pd-bg-raised;
  border: 1px solid $pd-hairline;
  border-radius: $pd-radius-button;
  padding: $pd-space-2 $pd-space-3;
  color: $pd-ink;
  font-size: $pd-font-body;
}
.muted {
  color: $pd-ink-soft;
}
.small {
  font-size: 13px;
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
