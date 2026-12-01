/**
 * 对局特效共享数学（spec §6.5）：命中涟漪与击沉爆散的纯函数层。
 *
 * 无 DOM、无随机副作用（粒子角度取确定散列）——同一 (x,y,count) 在
 * H5 Canvas、小程序 canvas 2d 与 Flutter CustomPainter 里得到同一批
 * 粒子，三端观感一致。动画的"推进"由调用方每帧传绝对时刻/步长完成。
 *
 * 涟漪：3 层同心圆，从 0 扩散到各自半径、alpha 线性衰减，全程 200ms。
 * 爆散：20–40 粒，初速四散、y 向受重力，life 600ms 内衰减到 0。
 */

export const RIPPLE_MS = 200
export const RIPPLE_LAYERS = 3
export const PARTICLE_LIFE_MS = 600

export type RippleFrame = { r: number; alpha: number }

/**
 * t 为涟漪起爆后的绝对毫秒数（0..RIPPLE_MS，超界钳到末帧）。
 * 第 i 层半径上限 8/16/24（逻辑单位，画布按格缩放）；外层晚 20ms 起步，
 * 形成"波纹一圈追一圈"的观感；到点 alpha=0。
 */
export function rippleFrames(tMs: number): RippleFrame[] {
  const t = Math.max(0, Math.min(tMs, RIPPLE_MS))
  const out: RippleFrame[] = []
  for (let i = 0; i < RIPPLE_LAYERS; i++) {
    const start = i * 20 // 错峰起步（仍保证 t=0 时首层 r=0 alpha=1）
    const span = RIPPLE_MS - start
    const k = Math.max(0, Math.min(1, (t - start) / span))
    out.push({ r: (MAX_RADII[i] ?? 8 * (i + 1)) * k, alpha: 1 - k })
  }
  return out
}
const MAX_RADII = [8, 16, 24]

export type Particle = { x: number; y: number; vx: number; vy: number; life: number }

/**
 * 在 (x,y) 爆 count 粒（钳到 [20,40]）。角度按粒序黄金角均布 + 整数散列
 * 扰动速度：不用 Math.random，跨端可复现；起点全部在爆点、life 满格。
 */
export function spawnParticles(x: number, y: number, count: number): Particle[] {
  const n = Math.max(20, Math.min(40, count))
  const out: Particle[] = []
  for (let i = 0; i < n; i++) {
    const angle = i * 2.39996 // 黄金角（rad）
    const speed = 0.6 + ((i * 7919) % 97) / 97 // 0.6..1.6 确定分布
    out.push({
      x,
      y,
      vx: Math.cos(angle) * speed,
      vy: Math.sin(angle) * speed,
      life: PARTICLE_LIFE_MS,
    })
  }
  return out
}

/**
 * 推进 dtMs 毫秒，返回新列表（不改入参——画布每帧换引用）。
 * 重力 0.004/毫秒²：vy 每步线性增；阻力=life 线性衰减，位移按步的
 * 平均阻力积分（端点阻力会让整段位移塌成 0，中点积分保证
 * "一次 600ms 的下坠 > 两次 300ms"——测试钉的就是这个单调性）。
 * life 到 0 的粒子留在列表里（alpha=0），由调用方剔除。
 */
export function stepParticles(list: readonly Particle[], dtMs: number): Particle[] {
  const G = 0.004
  return list.map((p) => {
    const life = Math.max(0, p.life - dtMs)
    const drag = (p.life / PARTICLE_LIFE_MS + life / PARTICLE_LIFE_MS) / 2
    const vy = p.vy + G * dtMs
    const dt = dtMs / 16
    return {
      x: p.x + p.vx * drag * dt,
      y: p.y + vy * drag * dt,
      vx: p.vx * drag,
      vy: vy * drag,
      life,
    }
  })
}
