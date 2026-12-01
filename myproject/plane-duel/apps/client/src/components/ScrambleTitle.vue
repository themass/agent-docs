<script setup lang="ts">
/**
 * 登录页标题（spec §6.4 Text Scramble）：逐字解密动画，prefers-reduced-motion 直切静态
 * ——信息不靠动画承载（Review Focus #5 同族纪律）。逻辑在 scramble.ts（可单测）。
 */
import { onUnmounted, ref, watch } from 'vue'
import { SCRAMBLE_TOTAL_MS, scrambleFrame } from './scramble'

const props = defineProps<{ text: string }>()

const reduced =
  typeof window !== 'undefined' &&
  window.matchMedia &&
  window.matchMedia('(prefers-reduced-motion: reduce)').matches

const shown = ref(reduced ? props.text : scrambleFrame(props.text, 0))

let raf = 0
function play() {
  if (raf) cancelAnimationFrame(raf)
  if (reduced) {
    shown.value = props.text
    return
  }
  const t0 = performance.now()
  const step = (now: number) => {
    const t = now - t0
    shown.value = scrambleFrame(props.text, t)
    if (t < SCRAMBLE_TOTAL_MS) raf = requestAnimationFrame(step)
  }
  raf = requestAnimationFrame(step)
}
watch(() => props.text, play, { immediate: true })
onUnmounted(() => {
  if (raf) cancelAnimationFrame(raf)
})
</script>

<template>
  <h1 class="scramble">{{ shown }}</h1>
</template>

<style scoped>
.scramble {
  margin: 0 0 6px;
  font-family: var(--font-display);
  font-size: 26px;
  letter-spacing: 0.12em;
  text-align: center;
  color: var(--ink);
  font-variant-numeric: tabular-nums;
}
</style>
