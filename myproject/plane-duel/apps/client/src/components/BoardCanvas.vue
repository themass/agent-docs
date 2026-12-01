<script setup lang="ts">
/**
 * 对局棋盘的 Canvas 视觉层（spec §6.5、计划 Task 13）。
 *
 * 结构：本组件画海面渐变 + 网格 + 每格结果（双编码 §6.1：命中=环、
 * 击沉=X、未中=点）+ 涟漪/粒子 fx；BoardGrid 以 plain 模式叠在上层
 * 做透明点击热区（aria、选中/hint 描边保留）。
 *
 * fx 数学来自 @plane-duel/shared（小程序/Flutter 消费同一组函数）。
 * prefers-reduced-motion：fx 不播——结果状态本身已经在格子上（双编码纪律）。
 */
import { onBeforeUnmount, onMounted, ref } from 'vue'
import {
  PARTICLE_LIFE_MS,
  rippleFrames,
  spawnParticles,
  stepParticles,
  type Cell,
  type Particle,
} from '@plane-duel/shared'
import type { BoardCell, TargetCell } from '../board-model'

type AnyCell = BoardCell | TargetCell

const props = defineProps<{
  boardSize: number
  /** 与 BoardGrid 同一份 cells（只读） */
  cells: AnyCell[]
  /** 多对手标记布局（混战）：merged = 2×2 小槽 */
  markLayout?: 'merged' | 'single'
}>()

const canvas = ref<HTMLCanvasElement | null>(null)
const COLS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'

// 几何与 BoardGrid.vue 的 scoped 样式一一对应（plain 模式下它只占位不画）：
// 列标签行高 10 + 下边距 3；行标签宽 14 + 间距 4；棋盘 padding 2、格间隙 2
const LABEL_COL_H = 13
const LABEL_ROW_W = 18
const PAD = 2
const CELL_GAP = 2

const cellSize = (): number => {
  const el = canvas.value
  if (!el) return 0
  const boardW = el.clientWidth - LABEL_ROW_W
  return (boardW - 2 * PAD - (props.boardSize - 1) * CELL_GAP) / props.boardSize
}
const cx = (col: number): number => LABEL_ROW_W + PAD + col * (cellSize() + CELL_GAP) + cellSize() / 2
const cy = (row: number): number => LABEL_COL_H + PAD + row * (cellSize() + CELL_GAP) + cellSize() / 2

const cssVar = (el: HTMLElement, name: string): string => getComputedStyle(el).getPropertyValue(name).trim()

const cellState = (c: AnyCell): string => ('state' in c ? c.state : '')
const marksOf = (c: AnyCell) => ('marks' in c ? c.marks : [])

/** 结果三态的双编码（§6.1）：miss=点 body=环 head=X；颜色由 kind 决定 */
function drawMark(el: HTMLElement, x: number, y: number, s: number, result: string, colorOverride?: string): void {
  const ctx = canvas.value!.getContext('2d')!
  ctx.save()
  if (result === 'miss') {
    ctx.fillStyle = colorOverride ?? cssVar(el, '--pd-ink-soft')
    ctx.globalAlpha = 0.55
    ctx.beginPath()
    ctx.arc(x, y, s * 0.13, 0, Math.PI * 2)
    ctx.fill()
  } else if (result === 'body') {
    ctx.strokeStyle = colorOverride ?? cssVar(el, '--pd-hit')
    ctx.lineWidth = 2.5
    ctx.beginPath()
    ctx.arc(x, y, s * 0.3, 0, Math.PI * 2)
    ctx.stroke()
  } else if (result === 'head') {
    ctx.strokeStyle = colorOverride ?? cssVar(el, '--pd-kill')
    ctx.lineWidth = 3
    ctx.lineCap = 'round'
    const h = s * 0.26
    ctx.beginPath()
    ctx.moveTo(x - h, y - h)
    ctx.lineTo(x + h, y + h)
    ctx.moveTo(x + h, y - h)
    ctx.lineTo(x - h, y + h)
    ctx.stroke()
  }
  ctx.restore()
}

function render(): void {
  const el = canvas.value
  if (!el) return
  const ctx = el.getContext('2d')
  if (!ctx) return
  const dpr = window.devicePixelRatio || 1
  const w = el.clientWidth
  const h = el.clientHeight
  const s = cellSize()
  if (w === 0 || h === 0 || s <= 0) return

  ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
  ctx.clearRect(0, 0, w, h)

  // 海面：§6.1 sea 顶到底渐变，铺满棋盘区
  const boardX = LABEL_ROW_W
  const boardW = w - LABEL_ROW_W
  const boardH = props.boardSize * (s + CELL_GAP) - CELL_GAP + 2 * PAD
  const grad = ctx.createLinearGradient(0, LABEL_COL_H, 0, LABEL_COL_H + boardH)
  grad.addColorStop(0, cssVar(el, '--pd-sea-top'))
  grad.addColorStop(1, cssVar(el, '--pd-sea-bottom'))
  ctx.fillStyle = grad
  ctx.fillRect(boardX, LABEL_COL_H, boardW, boardH)

  // 网格线（§6.1 grid-line）
  ctx.strokeStyle = cssVar(el, '--pd-grid-line')
  ctx.lineWidth = 1
  for (let i = 0; i <= props.boardSize; i++) {
    const gx = boardX + PAD + i * (s + CELL_GAP) - CELL_GAP / 2
    const gy = LABEL_COL_H + PAD + i * (s + CELL_GAP) - CELL_GAP / 2
    ctx.beginPath()
    ctx.moveTo(gx, LABEL_COL_H + PAD)
    ctx.lineTo(gx, LABEL_COL_H + boardH - PAD)
    ctx.stroke()
    ctx.beginPath()
    ctx.moveTo(boardX + PAD, gy)
    ctx.lineTo(boardX + boardW - PAD, gy)
    ctx.stroke()
  }

  // 行列标签（与 BoardGrid 的 plain 占位对齐）
  ctx.fillStyle = cssVar(el, '--pd-ink-soft')
  ctx.font = '10px Figtree, system-ui, sans-serif'
  ctx.textAlign = 'center'
  ctx.textBaseline = 'middle'
  for (let c = 0; c < props.boardSize; c++) ctx.fillText(COLS[c]!, cx(c), LABEL_COL_H / 2)
  ctx.textAlign = 'right'
  for (let r = 0; r < props.boardSize; r++) ctx.fillText(String(r + 1), LABEL_ROW_W - 5, cy(r))

  // 每格结果
  for (const cell of props.cells) {
    const x = cx(cell.col)
    const y = cy(cell.row)
    const marks = marksOf(cell)
    if (marks.length > 0) {
      // 混战多对手：merged 时 2×2 小槽按座位色画小号双编码
      for (let i = 0; i < marks.length; i++) {
        const m = marks[i]!
        const ox = props.markLayout === 'single' ? 0 : (i % 2 === 0 ? -1 : 1) * s * 0.2
        const oy = props.markLayout === 'single' ? 0 : (i < 2 ? -1 : 1) * s * 0.2
        drawMark(el, x + ox, y + oy, props.markLayout === 'single' ? s : s * 0.5, m.result, m.color)
      }
    } else {
      const state = cellState(cell)
      if (state && state !== 'unknown') drawMark(el, x, y, s, state)
    }
  }

  // fx：涟漪 + 粒子
  const now = performance.now()
  for (const b of bursts) {
    const t = now - b.t0
    const frames = rippleFrames(t)
    for (const f of frames) {
      if (f.alpha <= 0) continue
      ctx.save()
      ctx.globalAlpha = f.alpha * 0.9
      ctx.strokeStyle = b.color
      ctx.lineWidth = 2
      ctx.beginPath()
      ctx.arc(b.x, b.y, (f.r * s) / 8, 0, Math.PI * 2)
      ctx.stroke()
      ctx.restore()
    }
    if (b.particles) {
      const dt = now - b.lastT
      b.particles = stepParticles(b.particles, dt)
      b.lastT = now
      for (const p of b.particles) {
        if (p.life <= 0) continue
        ctx.save()
        ctx.globalAlpha = Math.max(0, p.life / PARTICLE_LIFE_MS)
        ctx.fillStyle = b.color
        ctx.fillRect(p.x - 1.2, p.y - 1.2, 2.4, 2.4)
        ctx.restore()
      }
    }
  }
}

// —— fx 层 ——
type Burst = {
  x: number
  y: number
  t0: number
  lastT: number
  color: string
  particles: Particle[] | null
}
const bursts: Burst[] = []
let raf: number | undefined

function loop(): void {
  const now = performance.now()
  for (let i = bursts.length - 1; i >= 0; i--) {
    if (now - bursts[i]!.t0 > PARTICLE_LIFE_MS) bursts.splice(i, 1)
  }
  render()
  raf = bursts.length > 0 ? requestAnimationFrame(loop) : undefined
}

/** 在棋盘 (row,col) 处起爆：miss 只有涟漪，body/head 另加 20–40 粒爆散 */
function burst(cell: Cell, kind: 'miss' | 'body' | 'head'): void {
  const el = canvas.value
  if (!el) return
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
  const s = cellSize()
  if (s <= 0) return
  const color =
    kind === 'miss' ? cssVar(el, '--pd-ink-soft') : kind === 'body' ? cssVar(el, '--pd-hit') : cssVar(el, '--pd-kill')
  const x = cx(cell.col)
  const y = cy(cell.row)
  bursts.push({
    x,
    y,
    t0: performance.now(),
    lastT: performance.now(),
    color,
    particles: kind === 'miss' ? null : spawnParticles(x, y, kind === 'head' ? 36 : 24),
  })
  if (raf === undefined) raf = requestAnimationFrame(loop)
}

defineExpose({ burst })

// —— 尺寸与重绘 ——
let ro: ResizeObserver | undefined
onMounted(() => {
  const el = canvas.value
  if (!el) return
  const fit = (): void => {
    const dpr = window.devicePixelRatio || 1
    el.width = Math.max(1, Math.round(el.clientWidth * dpr))
    el.height = Math.max(1, Math.round(el.clientHeight * dpr))
    render()
  }
  ro = new ResizeObserver(fit)
  ro.observe(el)
  fit()
})
onBeforeUnmount(() => {
  ro?.disconnect()
  if (raf !== undefined) cancelAnimationFrame(raf)
  raf = undefined
})
</script>

<template>
  <canvas ref="canvas" class="board-canvas" aria-hidden="true" />
</template>

<style scoped>
/* 铺满 .board-stage（尺寸由上层 BoardGrid plain 占位决定） */
.board-canvas {
  position: absolute;
  inset: 0;
  z-index: 0;
  width: 100%;
  height: 100%;
  pointer-events: none;
}
</style>
