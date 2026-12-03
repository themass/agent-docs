<script setup lang="ts">
/**
 * 微型棋盘缩略（与 Flutter _ZonePreviewPainter 同一视觉语言）：
 * 格线 + planeCount 架机位标记，纯装饰，信息在卡面文字里。
 */
const props = defineProps<{ size: number; planes: number }>()

// 机位落点（与 Flutter spots 同序）：靠左上角，读起来像"还没展开的编队"
const SPOTS: [number, number][] = [[1, 1], [3, 2], [2, 4], [4, 1], [1, 3], [4, 4]]
const cells = SPOTS.slice(0, props.planes).filter(([cx, cy]) => cx < props.size && cy < props.size)
</script>

<template>
  <svg
    class="zone-thumb"
    :viewBox="`0 0 ${size} ${size}`"
    aria-hidden="true"
    preserveAspectRatio="xMidYMid meet"
  >
    <rect x="0.15" y="0.15" :width="size - 0.3" :height="size - 0.3" rx="0.7" class="frame" />
    <path
      v-for="i in size - 1"
      :key="`v${i}`"
      :d="`M${i} 0.15 V${size - 0.15}`"
      class="grid"
    />
    <path
      v-for="i in size - 1"
      :key="`h${i}`"
      :d="`M0.15 ${i} H${size - 0.15}`"
      class="grid"
    />
    <g v-for="([cx, cy], i) in cells" :key="`p${i}`">
      <circle :cx="cx + 0.5" :cy="cy + 0.5" r="0.34" class="plane" />
      <path :d="`M${cx + 0.16} ${cy + 0.5} h0.68`" class="wing" />
    </g>
  </svg>
</template>

<style scoped>
.zone-thumb {
  width: 34px;
  height: 34px;
  flex: none;
}
.frame {
  fill: var(--pd-sea-top);
  stroke: var(--pd-grid-line);
  stroke-width: 0.15;
}
.grid {
  fill: none;
  stroke: var(--pd-grid-line);
  stroke-width: 0.1;
}
.plane {
  fill: var(--pd-accent);
}
.wing {
  stroke: var(--pd-on-accent);
  stroke-width: 0.14;
}
</style>
