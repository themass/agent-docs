/**
 * 小程序棋盘视觉层（canvas type="2d"）——H5 BoardCanvas.vue 的移植。
 *
 * 几何常量与 duel.vue 里透明点击网格的样式一一对应：
 * 列标签行高 13、行标签宽 18、棋盘 padding 2、格间隙 2。
 * fx 数学来自 @plane-duel/shared（rippleFrames/spawnParticles/stepParticles），
 * 与 H5/Flutter 三端同批粒子。颜色用 §6.1 token 的定值（WXSS 变量读不到 canvas）。
 */
import {
  PARTICLE_LIFE_MS,
  rippleFrames,
  spawnParticles,
  stepParticles,
  type Cell,
  type Particle,
} from '@plane-duel/shared'

export const LABEL_COL_H = 13
export const LABEL_ROW_W = 18
export const PAD = 2
export const CELL_GAP = 2

const C = {
  seaTop: '#101828',
  seaBottom: '#0c1320',
  grid: 'rgba(255,255,255,0.06)',
  inkSoft: '#8fa3bf',
  hit: '#51dff8',
  kill: '#ff705d',
  accent: '#22d3ee',
}

const COLS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'

export type PaintMark = { result: string; color?: string; ox: number; oy: number; scale: number }
export type PaintCell = { row: number; col: number; state?: string; marks?: PaintMark[]; hint?: boolean }

type Burst = {
  x: number
  y: number
  t0: number
  lastT: number
  color: string
  particles: Particle[] | null
}

export type BoardPainter = {
  render: (cells: PaintCell[]) => void
  burst: (cell: Cell, kind: 'miss' | 'body' | 'head') => void
  destroy: () => void
}

/**
 * node/尺寸来自 uni.createSelectorQuery().fields({node:true,size:true})。
 * dpr 缩放与 H5 同款；动画推进用 node.requestAnimationFrame（缺失时退 16ms timer）。
 */
export function createBoardPainter(
  node: { width: number; height: number; getContext: (t: '2d') => CanvasRenderingContext2D | null },
  size: { width: number; height: number },
  boardSize: number,
): BoardPainter | null {
  const ctx = node.getContext('2d')
  if (!ctx) return null
  const dpr = Math.max(1, Math.min(3, (uni.getWindowInfo?.() ?? { pixelRatio: 2 }).pixelRatio ?? 2))
  node.width = Math.max(1, Math.round(size.width * dpr))
  node.height = Math.max(1, Math.round(size.height * dpr))

  const boardW = size.width - LABEL_ROW_W
  const s = (boardW - 2 * PAD - (boardSize - 1) * CELL_GAP) / boardSize
  if (s <= 0) return null
  const cx = (col: number): number => LABEL_ROW_W + PAD + col * (s + CELL_GAP) + s / 2
  const cy = (row: number): number => LABEL_COL_H + PAD + row * (s + CELL_GAP) + s / 2
  const boardH = boardSize * (s + CELL_GAP) - CELL_GAP + 2 * PAD

  const raf: (cb: () => void) => number =
    (node as unknown as { requestAnimationFrame?: (cb: () => void) => number }).requestAnimationFrame
      ? (cb) => (node as unknown as { requestAnimationFrame: (cb: () => void) => number }).requestAnimationFrame(cb)
      : (cb) => setTimeout(cb, 16) as unknown as number
  const caf: (id: number) => void =
    (node as unknown as { cancelAnimationFrame?: (id: number) => void }).cancelAnimationFrame
      ? (id) => (node as unknown as { cancelAnimationFrame: (id: number) => void }).cancelAnimationFrame(id)
      : (id) => clearTimeout(id as unknown as ReturnType<typeof setTimeout>)

  const bursts: Burst[] = []
  let frameId: number | undefined
  const now = (): number => Date.now()

  function drawMark(x: number, y: number, sc: number, result: string, colorOverride?: string): void {
    if (!ctx) return
    ctx.save()
    if (result === 'miss') {
      ctx.fillStyle = colorOverride ?? C.inkSoft
      ctx.globalAlpha = 0.55
      ctx.beginPath()
      ctx.arc(x, y, sc * 0.13, 0, Math.PI * 2)
      ctx.fill()
    } else if (result === 'body') {
      ctx.strokeStyle = colorOverride ?? C.hit
      ctx.lineWidth = 2.5
      ctx.beginPath()
      ctx.arc(x, y, sc * 0.3, 0, Math.PI * 2)
      ctx.stroke()
    } else if (result === 'head') {
      ctx.strokeStyle = colorOverride ?? C.kill
      ctx.lineWidth = 3
      ctx.lineCap = 'round'
      const h = sc * 0.26
      ctx.beginPath()
      ctx.moveTo(x - h, y - h)
      ctx.lineTo(x + h, y + h)
      ctx.moveTo(x + h, y - h)
      ctx.lineTo(x - h, y + h)
      ctx.stroke()
    }
    ctx.restore()
  }

  function render(cells: PaintCell[]): void {
    if (!ctx) return
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
    ctx.clearRect(0, 0, size.width, size.height)

    // 海面渐变 + 网格线
    const grad = ctx.createLinearGradient(0, LABEL_COL_H, 0, LABEL_COL_H + boardH)
    grad.addColorStop(0, C.seaTop)
    grad.addColorStop(1, C.seaBottom)
    ctx.fillStyle = grad
    ctx.fillRect(LABEL_ROW_W, LABEL_COL_H, boardW, boardH)

    ctx.strokeStyle = C.grid
    ctx.lineWidth = 1
    for (let i = 0; i <= boardSize; i++) {
      const gx = LABEL_ROW_W + PAD + i * (s + CELL_GAP) - CELL_GAP / 2
      const gy = LABEL_COL_H + PAD + i * (s + CELL_GAP) - CELL_GAP / 2
      ctx.beginPath()
      ctx.moveTo(gx, LABEL_COL_H + PAD)
      ctx.lineTo(gx, LABEL_COL_H + boardH - PAD)
      ctx.stroke()
      ctx.beginPath()
      ctx.moveTo(LABEL_ROW_W + PAD, gy)
      ctx.lineTo(LABEL_ROW_W + boardW - PAD, gy)
      ctx.stroke()
    }

    // 行列标签
    ctx.fillStyle = C.inkSoft
    ctx.font = '10px sans-serif'
    ctx.textAlign = 'center'
    ctx.textBaseline = 'middle'
    for (let c = 0; c < boardSize; c++) ctx.fillText(COLS[c] ?? String(c + 1), cx(c), LABEL_COL_H / 2)
    ctx.textAlign = 'right'
    for (let r = 0; r < boardSize; r++) ctx.fillText(String(r + 1), LABEL_ROW_W - 5, cy(r))

    // 每格结果（双编码：未中=点、命中=环、击沉=X）
    for (const cell of cells) {
      const x = cx(cell.col)
      const y = cy(cell.row)
      const marks = cell.marks ?? []
      if (marks.length > 0) {
        for (const m of marks) drawMark(x + m.ox * s, y + m.oy * s, m.scale * s, m.result, m.color)
      } else if (cell.hint) {
        ctx.save()
        ctx.globalAlpha = 0.5
        ctx.fillStyle = C.accent
        ctx.beginPath()
        ctx.arc(x, y, s * 0.16, 0, Math.PI * 2)
        ctx.fill()
        ctx.restore()
      } else if (cell.state && cell.state !== 'unknown') {
        drawMark(x, y, s, cell.state)
      }
    }

    // fx：涟漪 + 粒子
    const t = now()
    for (const b of bursts) {
      for (const f of rippleFrames(t - b.t0)) {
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
        b.particles = stepParticles(b.particles, t - b.lastT)
        b.lastT = t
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

  let latest: PaintCell[] = []
  let alive = true

  function loop(): void {
    if (!alive) return
    const t = now()
    for (let i = bursts.length - 1; i >= 0; i--) {
      if (t - bursts[i]!.t0 > PARTICLE_LIFE_MS) bursts.splice(i, 1)
    }
    render(latest)
    if (bursts.length > 0) frameId = raf(loop)
    else frameId = undefined
  }

  return {
    render(cells) {
      latest = cells
      render(cells)
    },
    burst(cell, kind) {
      const color = kind === 'miss' ? C.inkSoft : kind === 'body' ? C.hit : C.kill
      bursts.push({
        x: cx(cell.col),
        y: cy(cell.row),
        t0: now(),
        lastT: now(),
        color,
        particles: kind === 'miss' ? null : spawnParticles(cx(cell.col), cy(cell.row), kind === 'head' ? 36 : 24),
      })
      if (frameId === undefined) frameId = raf(loop)
    },
    destroy() {
      alive = false
      if (frameId !== undefined) caf(frameId)
    },
  }
}
