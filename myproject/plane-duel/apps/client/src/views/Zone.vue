<script setup lang="ts">
/**
 * 专区：一个专区 = 一档人数。四档预设分别排队（含电脑补位倒计时），
 * 可以开人机练习，可以看/加入公开房间，或展开规则编辑器创建好友房。
 * 排队中点别的档位 = 换队列（服务端 queueJoin 会先退出当前队列）。
 */
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { PRESETS, serverClock, type Capacity, type PresetId, type RuleSet, type TicketId, type VenueView } from '@plane-duel/shared'
import { t } from '../i18n/locale'
import { fetchVenues, } from '../net/http'
import { getVpnToken } from '../net/socket'
import { venueFee } from '../ops-model'
import RuleEditor from '../components/RuleEditor.vue'
import RoomList from '../components/RoomList.vue'
import RadarSweep from '../components/RadarSweep.vue'
import { botFillText } from '../lobby-model'
import { practiceRequest, ruleSummary } from '../rule-editor-model'
import type { GameStore } from '../net/store'
import type { SocketHandle } from '../net/socket'

const props = defineProps<{ store: GameStore; socket: SocketHandle; capacity: Capacity }>()
const s = props.store.state
const emit = defineEmits<{ back: [] }>()

const PRESET_IDS = Object.keys(PRESETS) as PresetId[]
const TICKET_IDS = ['free', 'standard', 'advanced'] as const
const ticketLabel = (id: TicketId) => t(`ticket.${id}`)
const creating = ref(false)
const capacityText = computed(() => (props.capacity === 2 ? t('lobby.zone2') : t(`lobby.zone${props.capacity}`)))

/** 门票档（spec §廿二.7）：只对匹配排队生效；免费档不发 ticket 字段（v4 兼容路径） */
const ticket = ref<TicketId>('free')

// 场地目录（ops plan Task 10，Review Focus #5）：拉一次；失败 venues=null →
// venueFee 逐值回退 TICKETS 打包常量（渲染与改动前一致）。行缺失=运营停用 → 档位禁用。
const venues = ref<readonly VenueView[] | null>(null)
const priceOf = (id: TicketId) => venueFee(venues.value, props.capacity, id)
const canAfford = (id: TicketId) => {
  const p = priceOf(id)
  return p !== null && s.coins >= p.fee
}

/** 只认本专区的队列：在别的专区排队时，这里显示未排队 */
const myQueue = computed(() => (s.queue && s.queue.capacity === props.capacity ? s.queue : null))

// 倒计时要自己走表：服务端只给 botFillAt 时刻（服务器绝对 ms → 必须经 serverClock，perf spec §C）
const now = ref(serverClock.now(Date.now()))
let clock: ReturnType<typeof setInterval> | undefined
onMounted(() => {
  clock = setInterval(() => (now.value = serverClock.now(Date.now())), 1000)
  props.socket.send({ type: 'roomListSubscribe', capacity: props.capacity })
  fetchVenues(getVpnToken())
    .then((v) => {
      venues.value = v
      // 当前选中档恰被运营停用：回免费档（免费也停用则按钮各自禁用，排队入口自然不可点）
      if (priceOf(ticket.value) === null) ticket.value = 'free'
    })
    .catch(() => (venues.value = null))
})
onUnmounted(() => {
  if (clock !== undefined) clearInterval(clock)
  props.socket.send({ type: 'roomListUnsubscribe' })
})

const fillText = computed(() => (myQueue.value ? botFillText(myQueue.value, now.value) : null))

/** 订阅快照只认本专区；别的专区的列表到达时（不会发生，但状态共享）忽略 */
const roomEntries = computed(() => (s.roomList?.capacity === props.capacity ? s.roomList.entries : null))

function queueJoin(preset: PresetId) {
  creating.value = false
  // 免费场不带 ticket 字段：与服务端 v4 兼容路径完全一致
  props.socket.send(
    ticket.value === 'free'
      ? { type: 'queueJoin', capacity: props.capacity, preset }
      : { type: 'queueJoin', capacity: props.capacity, preset, ticket: ticket.value },
  )
}

function pickTicket(id: TicketId) {
  ticket.value = id
  // 排队中切档 = 换队列；服务端 queueJoin 会退旧队列并退旧票
  if (myQueue.value) queueJoin(myQueue.value.preset)
}

function queueLeave() {
  props.socket.send({ type: 'queueLeave' })
}

function createPractice(preset: PresetId) {
  creating.value = false
  props.socket.send(practiceRequest(props.capacity, preset))
}

function joinListed(tableId: string) {
  props.socket.send({ type: 'joinListed', tableId })
}

function createRoom(rules: RuleSet, listed: boolean) {
  creating.value = false
  props.socket.send({ type: 'createRoom', capacity: props.capacity, rules, listed })
}
</script>

<template>
  <section class="zone">
    <header class="head">
      <button type="button" class="back" :aria-label="t('aria.backLobby')" @click="emit('back')">‹</button>
      <h1>{{ capacityText }}</h1>
      <span class="spacer" aria-hidden="true" />
    </header>

    <div class="tickets" role="radiogroup" :aria-label="t('zone.ticketGame')">
      <button
        v-for="id in TICKET_IDS"
        :key="id"
        type="button"
        role="radio"
        :aria-checked="ticket === id"
        class="ticket"
        :class="{ on: ticket === id }"
        :disabled="!canAfford(id)"
        @click="pickTicket(id)"
      >
        <span class="ticket-name">{{ ticketLabel(id) }}</span>
        <span class="ticket-price" :class="{ free: id === 'free' }">
          {{ id === 'free' ? '0' : t('ticket.cost', { fee: priceOf(id)?.fee ?? 0 }) }}
        </span>
        <span v-if="id !== 'free'" class="ticket-sub muted">{{ t('ticket.reward', { reward: priceOf(id)?.reward ?? 0 }) }}</span>
        <span v-else class="ticket-sub muted">{{ t('zone.anytimeQuit') }}</span>
      </button>
    </div>
    <p v-if="ticket !== 'free'" class="ticket-note muted small">
      {{ t('zone.ticketNote') }}
    </p>

    <div v-if="myQueue" class="card searching">
      <!-- §6.4 匹配等待：雷达扫描跑在棋盘缩略图上（reduced-motion 静止） -->
      <RadarSweep />
      <p class="queue-line">
        {{ t('zone.queuing') }} <strong>{{ myQueue.waiting }}/{{ capacity }}</strong>
        <span class="muted"> · {{ t(`preset.${myQueue.preset}`) }}</span>
        <span v-if="myQueue.ticket && myQueue.ticket !== 'free'" class="muted"> · {{ ticketLabel(myQueue.ticket) }}</span>
      </p>
      <p v-if="fillText" class="fill">{{ fillText }}</p>
      <p v-if="s.queueTimedOut" class="muted small">
        {{ t('zone.noOpponents') }}
      </p>
      <button type="button" class="btn ghost" @click="queueLeave">{{ t('zone.cancelQueue') }}</button>
    </div>

    <div class="presets">
      <button
        v-for="id in PRESET_IDS"
        :key="id"
        type="button"
        class="preset"
        :class="{ on: myQueue?.preset === id }"
        @click="queueJoin(id)"
      >
        <span class="preset-name">{{ t(`preset.${id}`) }}</span>
        <span class="preset-rules muted">{{ ruleSummary(PRESETS[id]) }}</span>
      </button>
    </div>

    <div class="card">
      <h2>{{ t('zone.practiceTitle') }} <span class="muted small">{{ t('waiting.practice') }}</span></h2>
      <p class="muted small">{{ t('zone.botFill') }}</p>
      <div class="practice">
        <button v-for="id in PRESET_IDS" :key="id" type="button" class="chip" @click="createPractice(id)">
          {{ t(`preset.${id}`) }}
        </button>
      </div>
    </div>

    <div class="card">
      <h2>{{ t('zone.publicRoom') }}</h2>
      <RoomList :entries="roomEntries" @join="joinListed" />
    </div>

    <div class="card">
      <h2>{{ t('lobby.friends') }}</h2>
      <template v-if="!creating">
        <p class="muted small">{{ t('zone.friendNote') }}</p>
        <button type="button" class="btn" @click="creating = true">{{ t('zone.createFriends') }}</button>
      </template>
      <template v-else>
        <RuleEditor :rules="PRESETS.standard" :submit-label="t('zone.createFriends')" show-listing @submit="createRoom" />
        <button type="button" class="btn ghost" @click="creating = false">{{ t('common.cancel') }}</button>
      </template>
    </div>
  </section>
</template>

<style scoped>
.zone {
  display: flex;
  flex-direction: column;
  gap: var(--pd-space-3);
}
.head {
  display: flex;
  align-items: center;
  gap: var(--pd-space-2);
}
.head h1 {
  flex: 1;
  margin: 0;
  font-family: var(--font-display);
  font-size: 24px;
  letter-spacing: 0.1em;
  text-align: center;
}
.back,
.spacer {
  width: 36px;
  height: 36px;
}
.back {
  border: 0;
  background: none;
  font-size: 26px;
  line-height: 1;
  color: var(--pd-ink-soft);
  cursor: pointer;
}
.tickets {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: var(--pd-space-2);
}
.ticket {
  display: flex;
  flex-direction: column;
  gap: 2px;
  align-items: flex-start;
  padding: 10px var(--pd-space-3);
  border-radius: var(--pd-radius-card);
  border: 1px solid var(--pd-grid-line);
  background: var(--pd-card);
  color: var(--pd-ink);
  text-align: left;
  cursor: pointer;
  box-shadow: var(--pd-ring);
  transition: border-color 120ms ease, background-color 120ms ease;
}
@media (hover: hover) {
  .ticket:hover:not(:disabled) {
    border-color: var(--pd-accent);
    background: var(--pd-raised);
  }
}
.ticket.on {
  border-color: var(--pd-accent);
  background: rgb(18 106 154 / 0.12);   /* accent 淡底 = 选中（色+边框双编码） */
}
.ticket:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}
.ticket-name {
  font-family: var(--font-display);
  font-size: 15px;
  letter-spacing: 0.06em;
}
.ticket-price {
  font-size: 13px;
  color: var(--pd-warn);
  font-variant-numeric: tabular-nums;
}
.ticket-price.free {
  color: var(--pd-ink-soft);
}
.ticket-sub {
  font-size: 11px;
}
.ticket-note {
  margin: -6px 0 0;
}
.presets {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.preset {
  display: flex;
  flex-direction: column;
  gap: 2px;
  align-items: flex-start;
  padding: 14px var(--pd-space-4);
  border-radius: var(--pd-radius-card);
  border: 1px solid var(--pd-grid-line);
  background: var(--pd-card);
  color: var(--pd-ink);
  text-align: left;
  cursor: pointer;
  box-shadow: var(--pd-ring);
  transition: border-color 120ms ease, background-color 120ms ease;
}
@media (hover: hover) {
  .preset:hover {
    border-color: var(--pd-accent);
    background: var(--pd-raised);
  }
}
.preset.on {
  border-color: var(--pd-accent);
  background: rgb(18 106 154 / 0.12);
}
.preset-name {
  font-family: var(--font-display);
  font-size: 19px;
  letter-spacing: 0.08em;
}
.preset-rules {
  font-size: 12px;
}
.card {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: var(--pd-space-4);
  border-radius: var(--pd-radius-card);
  background: var(--pd-card);
  border: 1px solid var(--pd-grid-line);
  box-shadow: var(--pd-shadow);
}
.card h2 {
  margin: 0;
  font-size: 14px;
  letter-spacing: 0.1em;
  color: var(--pd-ink-soft);
}
.card p {
  margin: 0;
}
.small {
  font-size: 13px;
}
.searching {
  align-items: center;
  text-align: center;
}
.queue-line {
  font-variant-numeric: tabular-nums;   /* 排队 X/Y 数字 tabular */
}
.fill {
  color: var(--pd-accent);
  font-size: 14px;
}
.practice {
  display: flex;
  flex-wrap: wrap;
  gap: var(--pd-space-2);
}
.chip {
  padding: var(--pd-space-2) var(--pd-space-4);
  border-radius: var(--pd-radius-chip);
  border: 1px solid var(--pd-grid-line);
  background: var(--pd-sea-bottom);
  color: var(--pd-ink);
  font-size: 14px;
  cursor: pointer;
}
@media (hover: hover) {
  .chip:hover {
    border-color: var(--pd-accent);
    background: var(--pd-raised);
  }
}
</style>
