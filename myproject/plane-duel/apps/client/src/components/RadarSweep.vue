<script setup lang="ts">
/**
 * 匹配等待雷达（spec §6.4：雷达扫描线跑在棋盘缩略图上，1.2s/圈）。
 * 纯内联 SVG + CSS 旋转，零依赖（小程序 canvas 2d 兼容纪律同款：不用重库）。
 * prefers-reduced-motion：扫描线静止（信息"正在匹配"由 aria-label 与文案承载，
 * 动画只是氛围——Review Focus #5 双编码同族纪律）。
 */
import { t } from '../i18n/locale'
</script>

<template>
  <svg
    class="radar"
    viewBox="0 0 64 64"
    role="img"
    :aria-label="t('zone.matching')"
  >
    <!-- 棋盘缩略图：8×8 海面网格（§6.1 海面网格线色） -->
    <rect x="4" y="4" width="56" height="56" rx="4" class="sea" />
    <g class="grid" aria-hidden="true">
      <path
        v-for="i in 7"
        :key="'v' + i"
        :d="`M ${4 + i * 7} 4 L ${4 + i * 7} 60`"
      />
    </g>
    <g class="grid" aria-hidden="true">
      <path
        v-for="i in 7"
        :key="'h' + i"
        :d="`M 4 ${4 + i * 7} L 60 ${4 + i * 7}`"
      />
    </g>
    <!-- 雷达圈与扫描扇区 -->
    <circle cx="32" cy="32" r="28" class="ring" />
    <circle cx="32" cy="32" r="18" class="ring" />
    <circle cx="32" cy="32" r="8" class="ring" />
    <g class="sweep">
      <path d="M 32 32 L 60 32 A 28 28 0 0 0 45.6 12.2 Z" class="wedge" />
      <line x1="32" y1="32" x2="60" y2="32" class="beam" />
    </g>
    <circle cx="32" cy="32" r="2" class="hub" />
  </svg>
</template>

<style scoped>
.radar {
  width: 88px;
  height: 88px;
}
.sea {
  fill: var(--pd-sea-bottom);
  stroke: var(--pd-grid-line);
}
.grid path {
  stroke: var(--pd-grid-line);
  stroke-width: 1;
  fill: none;
}
.ring {
  fill: none;
  stroke: rgb(18 106 154 / 0.35);   /* accent 淡圈 */
  stroke-width: 1;
}
.wedge {
  fill: rgb(18 106 154 / 0.18);
}
.beam {
  stroke: var(--pd-accent);
  stroke-width: 1.5;
}
.hub {
  fill: var(--pd-accent);
}
.sweep {
  transform-origin: 32px 32px;
  animation: sweep 1.2s linear infinite;   /* §6.4 1.2s/圈 */
}
@keyframes sweep {
  to {
    transform: rotate(360deg);
  }
}
@media (prefers-reduced-motion: reduce) {
  .sweep {
    animation: none;
  }
}
</style>
