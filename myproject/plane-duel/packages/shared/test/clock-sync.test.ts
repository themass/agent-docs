import { describe, it, expect } from 'vitest'
import { ClockSync } from '../src/clock-sync'

// perf spec §C：倒计时免疫设备时钟偏移。样本 = serverNow - localNow，取最近 5 个中位数。

describe('ClockSync', () => {
  it('无样本时 offset=0，now 即本地时间（旧 jar 无 serverNowMs → 行为与今天一致）', () => {
    const c = new ClockSync()
    expect(c.offset()).toBe(0)
    expect(c.now(1000)).toBe(1000)
  })

  it('单样本直接采用', () => {
    const c = new ClockSync()
    c.observe(5000, 4000) // 服务器快 1000ms
    expect(c.offset()).toBe(1000)
    expect(c.now(0)).toBe(1000)
  })

  it('中位数压掉离群样本（乱序/坏样本不拖垮校准）', () => {
    const c = new ClockSync()
    for (const [s, l] of [
      [1100, 1000],
      [1105, 1000],
      [1095, 1000],
      [110000, 1000], // 离群：差 100s，不该进中位
    ] as const)
      c.observe(s, l)
    const off = c.offset()
    expect(off).toBeGreaterThanOrEqual(95)
    expect(off).toBeLessThanOrEqual(105)
  })

  it('只保留最近 5 个样本：第 6 个挤掉最旧', () => {
    const c = new ClockSync()
    c.observe(1000 + 99999, 1000) // 极早样本，应被挤掉
    for (let i = 0; i < 5; i++) c.observe(2000 + 100, 2000) // 偏移恒 100
    expect(c.offset()).toBe(100)
  })

  it('极端设备时钟偏移（±30min）仍可校准（Review Focus #2）', () => {
    const skew = 30 * 60 * 1000
    const c = new ClockSync()
    c.observe(10_000_000, 10_000_000 + skew) // 本地快 30min
    c.observe(10_005_000, 10_005_000 + skew + 40) // 含 40ms 网络抖
    c.observe(10_010_000, 10_010_000 + skew - 40)
    expect(c.now(10_020_000 + skew)).toBeCloseTo(10_020_000, -3) // 校准后回到服务器秒级
  })

  it('样本为偶数时中位取中间两值平均', () => {
    const c = new ClockSync()
    c.observe(1100, 1000) // 偏移 100
    c.observe(1200, 1000) // 偏移 200
    expect(c.offset()).toBe(150)
  })
})
