<script setup lang="ts">
/**
 * 金币条（spec §廿二.7）：大厅入口。余额 + 账本页入口。
 * v4 服务端不下发 coins 字段时 profile.coins 缺省——余额 0 也照常显示，
 * 因为登录礼会让它立刻变 50。
 */
import type { GameStore } from '../net/store'

const props = defineProps<{ store: GameStore }>()
const s = props.store.state

const emit = defineEmits<{ open: [] }>()
</script>

<template>
  <button type="button" class="coin-bar" @click="emit('open')">
    <span class="coin" aria-hidden="true">◎</span>
    <span class="num">{{ s.coins }}</span>
    <span class="go" aria-hidden="true">›</span>
  </button>
</template>

<style scoped>
.coin-bar {
  display: inline-flex;
  align-items: center;
  gap: var(--pd-space-2);
  padding: var(--pd-space-2) var(--pd-space-4);
  border-radius: var(--pd-radius-chip);
  border: 1px solid var(--pd-grid-line);
  background: var(--pd-card);
  color: var(--pd-ink);
  font-size: 14px;
  cursor: pointer;
  box-shadow: var(--pd-ring);
}
@media (hover: hover) {
  .coin-bar:hover {
    border-color: var(--pd-accent);
    background: var(--pd-raised);
  }
}
.coin {
  color: var(--pd-warn);   /* 金币=暖金（warn），与青主色分层 */
  font-size: 16px;
}
.num {
  font-family: var(--font-display);
  letter-spacing: 0.04em;
  font-variant-numeric: tabular-nums;   /* §6.2 数字 tabular */
}
.go {
  color: var(--pd-ink-soft);
}
</style>
