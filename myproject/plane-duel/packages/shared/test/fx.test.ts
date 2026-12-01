/**
 * 对局特效共享数学（spec §6.5 / 计划 Task 13）：涟漪 3 层同心圆 200ms、
 * 爆散粒子 20–40 粒 600ms 重力衰减。纯数学无 DOM——小程序 canvas 与
 * Flutter CustomPainter 都消费同一组函数（三端口径一致的单一来源）。
 */
import { describe, it, expect } from 'vitest'
import {
  RIPPLE_MS,
  RIPPLE_LAYERS,
  PARTICLE_LIFE_MS,
  rippleFrames,
  spawnParticles,
  stepParticles,
  type Particle,
} from '../src/fx'

describe('rippleFrames 涟漪（§6.5：命中 3 层同心圆扩散 200ms）', () => {
  it('时长常量 = 200ms、层数 = 3', () => {
    expect(RIPPLE_MS).toBe(200)
    expect(RIPPLE_LAYERS).toBe(3)
  })

  it('首帧 r=0 alpha=1（200 内任意时刻给出 >2 层）', () => {
    const frames = rippleFrames(0)
    expect(frames.length).toBeGreaterThan(2)
    expect(frames[0]!.r).toBe(0)
    expect(frames[0]!.alpha).toBe(1)
  })

  it('末帧（t=200ms）全部 alpha=0，r 到各自最大且互不相同（同心）', () => {
    const frames = rippleFrames(RIPPLE_MS)
    expect(frames.every((f) => f.alpha === 0)).toBe(true)
    const radii = frames.map((f) => f.r)
    expect(radii).toStrictEqual([...radii].sort((a, b) => a - b))
    expect(new Set(radii).size).toBe(RIPPLE_LAYERS)
  })

  it('中段 r 单调增、alpha 线性衰减到 [0,1]', () => {
    const a = rippleFrames(50)
    const b = rippleFrames(100)
    for (let i = 0; i < RIPPLE_LAYERS; i++) {
      expect(b[i]!.r).toBeGreaterThan(a[i]!.r)
      expect(b[i]!.alpha).toBeLessThan(a[i]!.alpha)
      expect(b[i]!.alpha).toBeGreaterThanOrEqual(0)
    }
  })

  it('t 超界钳到末帧（不会负 alpha 或倒缩）', () => {
    const over = rippleFrames(400)
    expect(over.every((f) => f.alpha === 0)).toBe(true)
    expect(over.map((f) => f.r)).toStrictEqual(rippleFrames(RIPPLE_MS).map((f) => f.r))
  })
})

describe('particles 爆散（§6.5：击沉 20–40 粒重力衰减 600ms）', () => {
  const fresh = (): Particle[] => spawnParticles(3, 4, 30)

  it('spawnParticles 数量钳到 [20,40]，起点统一', () => {
    expect(spawnParticles(0, 0, 5).length).toBe(20)
    expect(spawnParticles(0, 0, 99).length).toBe(40)
    expect(spawnParticles(3, 4, 30).length).toBe(30)
    for (const p of fresh()) {
      expect(p.x).toBe(3)
      expect(p.y).toBe(4)
      expect(p.life).toBe(PARTICLE_LIFE_MS)
    }
  })

  it('600ms 后全部 life≤0（自动消亡，不靠画布清）', () => {
    const after = stepParticles(fresh(), PARTICLE_LIFE_MS)
    expect(after.every((p) => p.life <= 0)).toBe(true)
  })

  it('重力单调：整段 600ms 的下坠大于两个 300ms 半程之和', () => {
    const ps = fresh()
    const whole = stepParticles(ps, 600)
    const half = stepParticles(ps, 300)
    const wholeFall = whole.reduce((acc, p, i) => acc + (p.y - ps[i]!.y), 0)
    const twoHalf = stepParticles(half, 300).reduce((acc, p, i) => acc + (p.y - half[i]!.y), 0)
    expect(wholeFall).toBeGreaterThan(twoHalf)
  })

  it('stepParticles 不改原列表（纯函数，画布每帧拷新）', () => {
    const ps = fresh()
    const snapshot = ps.map((p) => ({ ...p }))
    stepParticles(ps, 120)
    expect(ps).toStrictEqual(snapshot)
  })
})
