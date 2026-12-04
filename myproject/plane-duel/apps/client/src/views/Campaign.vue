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
import { t } from '../i18n/locale'
import type { GameStore } from '../net/store'
import type { SocketHandle } from '../net/socket'

const props = defineProps<{ store: GameStore; socket: SocketHandle }>()
const emit = defineEmits<{ back: [] }>()
const s = props.store.state

const groups = computed(() => campaignGroups(CAMPAIGN_LEVELS, s.campaign?.levels ?? []))
const clearedCount = computed(() =>
  groups.value.reduce((n, g) => n + g.items.filter(i => i.state === 'cleared').length, 0),
)

onMounted(() => props.socket.send({ type: 'campaignStateRequest' }))

function startLevel(seq: number) {
  props.socket.send({ type: 'campaignStart', seq })
}
</script>

<template>
  <section class="campaign">
    <header class="head">
      <button type="button" class="back" :aria-label="t('aria.backLobby')" @click="emit('back')">‹</button>
      <h1>{{ t('campaign.title') }}</h1>
      <span class="spacer" aria-hidden="true" />
    </header>

    <div class="brief card">
      <span class="badge" aria-hidden="true">✈</span>
      <span class="brief-text">
        <strong>{{ t('campaign.briefTitle') }}</strong>
        <small class="muted">{{ t('campaign.briefSub') }}</small>
      </span>
      <span class="brief-count">{{ clearedCount }}/{{ CAMPAIGN_LEVELS.length }}</span>
    </div>

    <div v-for="g in groups" :key="g.chapter" class="chapter">
      <h2 class="chapter-title">
        {{ t('campaign.chapterN', { n: g.chapter }) }}
        <span class="chapter-track" aria-hidden="true">
          <span
            class="chapter-fill"
            :style="{ width: `${(g.items.filter(i => i.state === 'cleared').length / g.items.length) * 100}%` }"
          />
        </span>
        <span class="chapter-count muted">{{ g.items.filter(i => i.state === 'cleared').length }}/{{ g.items.length }}</span>
      </h2>
      <!-- 关卡航路：编号节点 + 连线（上一关已通=实线航迹）；与 Flutter 端同一视觉语言 -->
      <div class="levels">
        <template v-for="(item, i) in g.items" :key="item.level.seq">
          <button
            type="button"
            class="level"
            :class="item.state"
            :disabled="item.state === 'locked'"
            :aria-label="t('campaign.levelN', { n: item.level.seq }) + ' · ' + t(item.state === 'cleared' ? 'campaign.cleared' : item.state === 'locked' ? 'campaign.locked' : 'campaign.available')"
            @click="startLevel(item.level.seq)"
          >
            <span class="lv-num">{{ item.level.seq }}</span>
            <span class="lv-mark" aria-hidden="true">
              {{ item.state === 'cleared' ? '✓' : item.state === 'locked' ? '🔒' : '▶' }}
            </span>
          </button>
          <span
            v-if="i !== g.items.length - 1"
            class="route"
            :class="{ flown: item.state === 'cleared' }"
            aria-hidden="true"
          />
        </template>
      </div>
    </div>

    <p class="muted small">{{ t('campaign.strictRule') }}</p>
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

.brief {
  display: flex;
  align-items: center;
  gap: var(--pd-space-3);
}

.brief .badge {
  display: grid;
  place-items: center;
  width: 44px;
  height: 44px;
  border-radius: 50%;
  background: var(--pd-sea-top);
  border: 2px solid var(--pd-accent);
  color: var(--pd-accent);
  font-size: 20px;
}

.brief-text {
  display: flex;
  flex-direction: column;
  flex: 1;
}

.brief-count {
  font-family: var(--font-display);
  font-size: 20px;
  color: var(--pd-accent);
  font-variant-numeric: tabular-nums;
}

.chapter-title {
  display: flex;
  align-items: center;
  gap: var(--pd-space-3);
  margin: 0 0 var(--pd-space-2);
  font-size: 15px;
  font-family: var(--font-display);
}

.chapter-track {
  flex: 1;
  height: 6px;
  border-radius: var(--pd-radius-chip);
  background: var(--pd-raised);
  overflow: hidden;
}

.chapter-fill {
  display: block;
  height: 100%;
  border-radius: var(--pd-radius-chip);
  background: linear-gradient(90deg, var(--pd-hit), var(--pd-accent));
}

.chapter-count {
  font-size: 12px;
  font-variant-numeric: tabular-nums;
}

/* 关卡航路：节点一字排开，节点间画线段（与 Flutter campaign_screen 同语义） */
.levels {
  display: flex;
  align-items: center;
}

.level {
  position: relative;
  width: 52px;
  height: 52px;
  flex: none;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  border: 2px solid var(--pd-stroke);
  background: var(--pd-raised);
  color: var(--pd-ink-soft);
  font: inherit;
  cursor: pointer;
  transition: transform 80ms ease;
}

.level:active:not(:disabled) {
  transform: scale(0.94);
}

.level .lv-num {
  font-family: var(--font-display);
  font-size: 18px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}

.level .lv-mark {
  position: absolute;
  right: -4px;
  bottom: -4px;
  display: grid;
  place-items: center;
  width: 20px;
  height: 20px;
  border-radius: 50%;
  font-size: 11px;
  line-height: 1;
  background: var(--pd-card);
  border: 1px solid var(--pd-stroke);
  color: var(--pd-ink-soft);
}

.level.available {
  width: 64px;
  height: 64px;
  background: var(--pd-action);
  border-color: var(--pd-action-deep);
  color: var(--pd-on-action);
  box-shadow: 0 0 14px rgb(245 166 35 / 0.35);
}

.level.available .lv-num {
  font-size: 24px;
}

.level.available .lv-mark {
  background: var(--pd-on-action);
  border-color: var(--pd-on-action);
  color: var(--pd-gold);
}

.level.cleared {
  background: var(--pd-ok);
  border-color: #185c40;
  color: #ffffff;
}

.level.cleared .lv-mark {
  background: #185c40;
  border-color: #185c40;
  color: var(--pd-gold);
}

.level.locked {
  opacity: 0.6;
  cursor: default;
}

/* 节点间航线段：上一关已通=实线（航迹已飞通），否则虚线 */
.route {
  flex: 1;
  height: 3px;
  min-width: 8px;
  background-image: linear-gradient(90deg, var(--pd-stroke) 50%, transparent 50%);
  background-size: 10px 3px;
}

.route.flown {
  background-image: none;
  background-color: var(--pd-accent);
}
</style>
