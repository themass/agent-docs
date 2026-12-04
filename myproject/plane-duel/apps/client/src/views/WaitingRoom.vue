<script setup lang="ts">
/**
 * 等候室：房间号（可复制）、座位表、规则摘要、准备 / 修改规则 / 离开。
 *
 * 好友房人满且全员准备才开局；匹配房首局人齐自动开局，之后"再来一局"= 准备。
 */
import { computed, ref } from 'vue'
import RuleEditor from '../components/RuleEditor.vue'
import SeatList from '../components/SeatList.vue'
import { hasBots } from '../lobby-model'
import { t } from '../i18n/locale'
import { ruleSummary } from '../rule-editor-model'
import type { RuleSet } from '@plane-duel/shared'
import type { GameStore } from '../net/store'
import type { SocketHandle } from '../net/socket'

const props = defineProps<{ store: GameStore; socket: SocketHandle }>()
const s = props.store.state
const emit = defineEmits<{ back: [] }>()

const editing = ref(false)

const table = computed(() => s.table)
const youId = computed(() => s.playerId)
const mySeat = computed(() => table.value?.seats.find((x) => x?.playerId === youId.value) ?? null)
const isHost = computed(() => table.value !== null && table.value.hostId === youId.value)
const canEditRules = computed(() => isHost.value && table.value?.kind === 'friend')
const ready = computed(() => mySeat.value?.ready ?? false)
const isPractice = computed(() => table.value?.kind === 'practice')
const withBots = computed(() => (table.value ? hasBots(table.value) : false))

function toggleReady() {
  props.socket.send({ type: 'setReady', ready: !ready.value, rulesVersion: table.value?.rulesVersion ?? 0 })
}

function toggleListed() {
  if (table.value === null) return
  props.socket.send({ type: 'setListed', listed: !table.value.listed })
}

function kick(playerId: string) {
  props.socket.send({ type: 'kick', playerId })
}

function saveRules(rules: RuleSet) {
  editing.value = false
  props.socket.send({ type: 'updateRules', rules })
}

function leave() {
  // 服务端不会给离开者回任何消息，客户端自行复位
  props.socket.send({ type: 'leaveRoom' })
  props.store.resetToLobby()
  emit('back')
}

async function copyCode() {
  if (!table.value) return
  try {
    await navigator.clipboard?.writeText(table.value.roomCode)
    s.error = 'common.copied'
  } catch {
    // 剪贴板不可用就什么也不做
  }
}
</script>

<template>
  <section v-if="table" class="waiting">
    <header v-if="isPractice" class="code-block">
      <div class="label">{{ t('zone.practiceTitle') }}</div>
      <div class="practice-title">{{ t('waiting.practice') }}</div>
    </header>
    <header v-else class="code-block">
      <div class="label">{{ t('lobby.roomCode') }}</div>
      <button type="button" class="code" :aria-label="t('aria.copyCode', { code: table.roomCode })" @click="copyCode">
        {{ table.roomCode }}
      </button>
      <div class="muted small">{{ t('waiting.copyHint') }}</div>
    </header>

    <p v-if="withBots" class="bots-note">{{ t('waiting.botAtTable') }}<span v-if="table.kind === 'match'"> · {{ t('waiting.matchUnranked') }}</span></p>

    <SeatList :seats="table.seats" :host-id="table.hostId" :you-id="youId" :table="table" @kick="kick" />

    <div class="card">
      <h2>{{ t('common.rules') }}</h2>
      <p class="summary">{{ ruleSummary(table.rules) }}</p>
      <button v-if="canEditRules && !editing" type="button" class="btn ghost" @click="editing = true">
        {{ t('waiting.editRules') }}
      </button>
      <RuleEditor v-if="editing" :rules="table.rules" :submit-label="t('common.saveRules')" @submit="saveRules" />
      <label v-if="isHost && table.kind === 'friend'" class="listed-row">
        <span>{{ t('zone.publicList') }}</span>
        <input type="checkbox" class="switch" :checked="table.listed" @change="toggleListed" />
      </label>
    </div>

    <button type="button" class="btn" :class="ready ? 'ghost' : 'primary'" @click="toggleReady">
      {{ ready ? t('common.unready') : t('common.ready') }}
    </button>
    <button type="button" class="btn ghost" @click="leave">{{ t('common.leaveRoom') }}</button>
  </section>
</template>

<style scoped>
.waiting {
  display: flex;
  flex-direction: column;
  gap: var(--pd-space-3);
}
.code-block {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--pd-space-1);
  padding: var(--pd-space-3) 0;
}
.label {
  font-size: 11px;
  color: var(--pd-ink-soft);
  letter-spacing: 0.14em;
}
/* 房号 = 可点复制的 chip（§6.1 radius 999），数字 accent + tabular */
.code {
  border: 1px solid var(--pd-grid-line);
  border-radius: var(--pd-radius-chip);
  background: var(--pd-card);
  padding: var(--pd-space-2) var(--pd-space-6);
  font-family: var(--font-display);
  font-size: 34px;
  letter-spacing: 0.2em;
  font-variant-numeric: tabular-nums;
  color: var(--pd-accent);
  cursor: pointer;
  box-shadow: var(--pd-ring);
  transition: background-color 120ms ease, border-color 120ms ease;
}
@media (hover: hover) {
  .code:hover {
    border-color: var(--pd-accent);
    background: var(--pd-raised);
  }
}
.code:active {
  background: var(--pd-raised);
}
.practice-title {
  font-family: var(--font-display);
  font-size: 24px;
  letter-spacing: 0.14em;
}
.bots-note {
  margin: 0;
  text-align: center;
  font-size: 13px;
  color: var(--pd-warn);   /* 电脑补位 = 警示暖金，与青主色分层 */
}
.listed-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 14px;
  cursor: pointer;
}
.listed-row .switch {
  width: 22px;
  height: 22px;
  accent-color: var(--pd-accent);
  cursor: pointer;
}
.small {
  font-size: 12px;
}
.card {
  display: flex;
  flex-direction: column;
  gap: var(--pd-space-3);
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
.summary {
  margin: 0;
  letter-spacing: 0.04em;
}
</style>
