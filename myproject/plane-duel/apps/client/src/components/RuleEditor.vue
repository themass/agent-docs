<script setup lang="ts">
/**
 * 规则编辑器。所有判断都在 rule-editor-model.ts，这里只负责绑定控件。
 *
 * 用本地草稿编辑、确认时提交：步进器连点时不该每一下都发 updateRules，
 * 而且房主改规则会清空全桌的准备状态。
 */
import { computed, ref, watch } from 'vue'
import { BOARD_MAX, BOARD_MIN, PRESETS, TURN_SECONDS, maxPlanes, type TurnSeconds, type RuleSet } from '@plane-duel/shared'
import { t } from '../i18n/locale'
import { clampPlanes, densityWarning, ruleSummary } from '../rule-editor-model'

const props = defineProps<{ rules: RuleSet; submitLabel?: string; showListing?: boolean }>()
const emit = defineEmits<{ submit: [rules: RuleSet, listed: boolean] }>()

const draft = ref<RuleSet>({ ...props.rules })
/** 好友房默认公开到大厅列表（spec §20.6）；WaitingRoom 复用时不传 showListing。 */
const listed = ref(true)
watch(
  () => props.rules,
  (r) => (draft.value = { ...r }),
)

const planeMax = computed(() => maxPlanes(draft.value.boardSize))
const summary = computed(() => ruleSummary(draft.value))
const warning = computed(() => densityWarning(draft.value))

function setBoard(delta: number) {
  const boardSize = Math.min(BOARD_MAX, Math.max(BOARD_MIN, draft.value.boardSize + delta))
  draft.value = clampPlanes({ ...draft.value, boardSize })
}

function setPlanes(delta: number) {
  const planeCount = Math.min(planeMax.value, Math.max(1, draft.value.planeCount + delta))
  draft.value = { ...draft.value, planeCount }
}

function setTurn(sec: TurnSeconds) {
  draft.value = { ...draft.value, turnSeconds: sec }
}

function applyPreset(rules: RuleSet) {
  draft.value = { ...rules }
}
</script>

<template>
  <div class="editor">
    <div class="presets">
      <button v-for="(preset, id) in PRESETS" :key="id" type="button" class="chip" @click="applyPreset(preset)">
        {{ t(`preset.${id}`) }}
      </button>
    </div>

    <div class="row">
      <span class="name">{{ t('waiting.boardSize') }}</span>
      <div class="stepper">
        <button type="button" :disabled="draft.boardSize <= BOARD_MIN" :aria-label="t('board.smaller')" @click="setBoard(-1)">−</button>
        <span class="value">{{ draft.boardSize }}×{{ draft.boardSize }}</span>
        <button type="button" :disabled="draft.boardSize >= BOARD_MAX" :aria-label="t('board.bigger')" @click="setBoard(1)">+</button>
      </div>
    </div>

    <div class="row">
      <span class="name">{{ t('waiting.planeCount') }}<span class="muted small"> max {{ planeMax }}</span></span>
      <div class="stepper">
        <button type="button" :disabled="draft.planeCount <= 1" :aria-label="t('board.fewerPlanes')" @click="setPlanes(-1)">−</button>
        <span class="value">{{ t('rules.planesN', { n: draft.planeCount }) }}</span>
        <button type="button" :disabled="draft.planeCount >= planeMax" :aria-label="t('board.morePlanes')" @click="setPlanes(1)">+</button>
      </div>
    </div>

    <div class="row wrap">
      <span class="name">{{ t('waiting.turnSeconds') }}</span>
      <div class="segments">
        <button
          v-for="sec in TURN_SECONDS"
          :key="sec"
          type="button"
          class="chip"
          :class="{ on: draft.turnSeconds === sec }"
          @click="setTurn(sec)"
        >
          {{ t('rules.secondsN', { n: sec }) }}
        </button>
      </div>
    </div>

    <label class="row">
      <span class="name">{{ t('duel.hintToggle') }}</span>
      <input v-model="draft.hintAllowed" type="checkbox" class="switch" />
    </label>

    <label v-if="showListing" class="row">
      <span class="name">{{ t('zone.publicList') }}<span class="muted small"> {{ t('zone.publicListHint') }}</span></span>
      <input v-model="listed" type="checkbox" class="switch" />
    </label>

    <p class="summary">{{ summary }}</p>
    <p v-if="warning" class="warn">{{ warning }}</p>

    <button type="button" class="btn primary" @click="emit('submit', { ...draft }, listed)">
      {{ submitLabel ?? t('common.saveRules') }}
    </button>
  </div>
</template>

<style scoped>
.editor {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.presets,
.segments {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.chip {
  padding: 6px 12px;
  border-radius: 999px;
  border: 1px solid var(--grid-line);
  background: var(--sea-dim);
  color: var(--ink-soft);
  font-size: 13px;
  cursor: pointer;
}
.chip.on {
  border-color: var(--accent);
  color: var(--ink);
  background: rgb(240 160 48 / 0.16);
}
.row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}
.row.wrap {
  flex-wrap: wrap;
  align-items: flex-start;
}
.name {
  font-size: 14px;
  color: var(--ink-soft);
}
.small {
  font-size: 12px;
}
.stepper {
  display: flex;
  align-items: center;
  gap: 4px;
}
.stepper button {
  width: 36px;
  height: 36px;
  border-radius: 8px;
  border: 1px solid var(--grid-line);
  background: var(--sea-dim);
  font-size: 18px;
  line-height: 1;
  cursor: pointer;
}
.stepper button:disabled {
  opacity: 0.35;
  cursor: default;
}
.value {
  min-width: 4.5em;
  text-align: center;
  font-variant-numeric: tabular-nums;
}
.switch {
  width: 22px;
  height: 22px;
  accent-color: var(--accent);
  cursor: pointer;
}
.summary {
  margin: 0;
  font-size: 13px;
  color: var(--ink-soft);
  letter-spacing: 0.04em;
}
.warn {
  margin: 0;
  font-size: 13px;
  color: var(--warn-ink, var(--hit));
}
</style>
