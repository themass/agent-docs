<script setup lang="ts">
/**
 * 闯关（ops spec §5.5）：章 → 关地图，三态（锁定/可打/已通）。
 *
 * 数据两路：进度 = store.campaign（socket campaign.state，进入时发一次请求）；
 * 目录 = shared CAMPAIGN_LEVELS 打包常量（V005 种子同值，admin 不改目录）。
 * 点"可打"的关 → campaignStart {seq}：服务端建 practice 桌（1 bot、关卡规则），
 * 成功即回 phase=placing，routeView 自然接管；未解锁回 CAMPAIGN_LOCKED（toast）。
 * store.campaign 为 null（旧 jar / 服务端未装配）时列表只有打包态：全部按
 * "第 1 关可打"渲染——与严格解锁的服务端口径一致（无进度 highestWon=0）。
 */
import { computed, onMounted } from 'vue'
import { CAMPAIGN_LEVELS, campaignGroups } from '@plane-duel/shared'
import type { GameStore } from '../net/store'
import type { SocketHandle } from '../net/socket'

const props = defineProps<{ store: GameStore; socket: SocketHandle }>()
const emit = defineEmits<{ back: [] }>()
const s = props.store.state

const groups = computed(() => campaignGroups(CAMPAIGN_LEVELS, s.campaign?.levels ?? []))

onMounted(() => props.socket.send({ type: 'campaignStateRequest' }))

function startLevel(seq: number) {
  props.socket.send({ type: 'campaignStart', seq })
}
</script>

<template>
  <section class="campaign">
    <header class="head">
      <button type="button" class="back" aria-label="返回大厅" @click="emit('back')">‹</button>
      <h1>闯关</h1>
      <span class="spacer" aria-hidden="true" />
    </header>

    <div v-for="g in groups" :key="g.chapter" class="chapter">
      <h2 class="chapter-title muted">第 {{ g.chapter }} 章</h2>
      <div class="levels">
        <button
          v-for="item in g.items"
          :key="item.level.seq"
          type="button"
          class="level"
          :class="item.state"
          :disabled="item.state === 'locked'"
          :aria-label="`${item.level.label} · ${{ locked: '锁定', available: '可打', cleared: '已通关' }[item.state]}`"
          @click="startLevel(item.level.seq)"
        >
          <span class="lv-name">{{ item.level.label }}</span>
          <span class="lv-mark" aria-hidden="true">
            {{ item.state === 'cleared' ? '✓' : item.state === 'locked' ? '🔒' : '▶' }}
          </span>
        </button>
      </div>
    </div>

    <p class="muted small">严格解锁：打赢上一关才开下一关；输不惩罚，可重打。每关奖励只发一次。</p>
  </section>
</template>

<style scoped>
.campaign {
  display: flex;
  flex-direction: column;
  gap: var(--pd-space-4);
}

.head {
  display: flex;
  align-items: center;
  gap: var(--pd-space-2);
}

.head h1 {
  margin: 0;
  font-size: 22px;
  font-family: var(--font-display);
}

.spacer {
  flex: 1;
}

.back {
  border: none;
  background: transparent;
  color: var(--pd-ink);
  font-size: 24px;
  line-height: 1;
  padding: var(--pd-space-2);
  cursor: pointer;
}

.chapter-title {
  margin: 0 0 var(--pd-space-2);
  font-size: 13px;
}

.levels {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: var(--pd-space-2);
}

.level {
  aspect-ratio: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 2px;
  border: 1px solid var(--pd-grid-line);
  border-radius: var(--pd-radius-btn);
  background: var(--pd-card);
  color: var(--pd-ink);
  font: inherit;
  box-shadow: var(--pd-ring);
  cursor: pointer;
  transition: transform 80ms ease, background-color 120ms ease;
}

.level:active:not(:disabled) {
  transform: scale(0.97);
}

.level .lv-name {
  font-size: 11px;
  font-variant-numeric: tabular-nums;
}

.level .lv-mark {
  font-size: 15px;
}

.level.available {
  border-color: var(--pd-accent);
  color: var(--pd-accent);
}

.level.cleared {
  color: var(--pd-ok);
}

.level.locked {
  opacity: 0.4;
  cursor: default;
}
</style>
