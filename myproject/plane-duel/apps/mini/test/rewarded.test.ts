import { describe, expect, it, vi } from 'vitest'
import { INTERSTITIAL_KEY, bumpGames, interstitialDue, watchRewarded, type RewardOutcome, type WxAdLike } from '../src/ads/rewarded'

type FakeAd = WxAdLike & { closes: ((r: { isEnded: boolean }) => void)[]; showCount: number }

function fakeAd(opts: { loadFails?: boolean } = {}): FakeAd {
  const ad: FakeAd = {
    closes: [],
    showCount: 0,
    load: () => (opts.loadFails ? Promise.reject(new Error('no ad')) : Promise.resolve()),
    show: () => {
      ad.showCount += 1
      return Promise.resolve()
    },
    onClose: (cb) => ad.closes.push(cb),
    offClose: (cb) => {
      const i = ad.closes.indexOf(cb)
      if (i >= 0) ad.closes.splice(i, 1)
    },
  }
  return ad
}

function harness(ad: FakeAd, challenge: string | null) {
  const frames: { cmd: string; data: Record<string, unknown> }[] = []
  const toasts: string[] = []
  let challengeCb: ((c: string) => void) | null = null
  const timers: { fn: () => void; ms: number }[] = []
  const deps = {
    createAd: () => ad,
    sendCmd: (cmd: string, data: Record<string, unknown>) => frames.push({ cmd, data }),
    onChallenge: (cb: (c: string) => void) => {
      challengeCb = cb
      return () => (challengeCb = null)
    },
    toast: (m: string) => toasts.push(m),
    setTimeoutImpl: (fn: () => void, ms: number) => {
      timers.push({ fn, ms })
      return () => {}
    },
  }
  const run = watchRewarded(deps, 1_700_000_000_000)
  // challengeCb 在闭包里赋值：TS 的收窄还停在 null，强转经 unknown
  if (challenge !== null) (challengeCb as unknown as (c: string) => void)(challenge)
  return { frames, toasts, timers, run, fireClose: (isEnded: boolean) => ad.closes.forEach((c) => c({ isEnded })) }
}

describe('watchRewarded 两段式弱信任', () => {
  it('先发 ad.start 带客户端 adRef', async () => {
    const h = harness(fakeAd(), 'ch-1')
    expect(h.frames[0]?.cmd).toBe('ad.start')
    expect(typeof h.frames[0]?.data.adRef).toBe('string')
    h.fireClose(true)
    expect(await h.run).toBe('rewarded')
  })

  it('完整观看才发 coin.adReward，且带 challenge', async () => {
    const ad = fakeAd()
    const h = harness(ad, 'ch-42')
    h.fireClose(true)
    await h.run
    const reward = h.frames.find((f) => f.cmd === 'coin.adReward')
    expect(reward?.data).toEqual({ challenge: 'ch-42' })
  })

  it('未看完 close（isEnded=false）不发 reward 并提示', async () => {
    const h = harness(fakeAd(), 'ch-1')
    h.fireClose(false)
    expect(await h.run).toBe('not-ended')
    expect(h.frames.some((f) => f.cmd === 'coin.adReward')).toBe(false)
    expect(h.toasts).toContain('ad.watchFull')
  })

  it('没有 challenge 就不加载广告（服务端没回凭证）', async () => {
    const ad = fakeAd()
    const h = harness(ad, null)
    h.timers[0]?.fn() // challenge 等待超时
    expect(await h.run).toBe('no-challenge')
    expect(ad.showCount).toBe(0)
    expect(h.frames.some((f) => f.cmd === 'coin.adReward')).toBe(false)
  })

  it('广告加载失败：降级提示，不发 reward', async () => {
    const h = harness(fakeAd({ loadFails: true }), 'ch-1')
    expect(await h.run).toBe('ad-error')
    expect(h.frames.some((f) => f.cmd === 'coin.adReward')).toBe(false)
    expect(h.toasts).toContain('ad.loadFail')
  })

  it('重复 close 只算一次（幂等）', async () => {
    const h = harness(fakeAd(), 'ch-1')
    h.fireClose(true)
    h.fireClose(true)
    await h.run
    expect(h.frames.filter((f) => f.cmd === 'coin.adReward').length).toBe(1)
  })
})

describe('插屏本地频控（result→大厅）', () => {
  const MIN = 5 * 60_000
  it('不足 3 局不插', () => {
    let s = null
    for (let i = 0; i < 2; i++) s = bumpGames(s)
    expect(interstitialDue(s, 10 * MIN)).toBe(false)
  })
  it('满 3 局且距上次 ≥5min 才插', () => {
    let s = null
    for (let i = 0; i < 3; i++) s = bumpGames(s)
    expect(interstitialDue(s, MIN)).toBe(true) // 从未展示过：lastShownAtMs=0，间隔条件满足
    expect(interstitialDue(s, 0)).toBe(false)
    expect(interstitialDue({ games: 5, lastShownAtMs: 1_000_000 }, 1_000_000 + MIN)).toBe(true)
    expect(interstitialDue({ games: 5, lastShownAtMs: 1_000_000 }, 1_000_000 + MIN - 1)).toBe(false)
  })
  it('存储键与读取口径一致', () => {
    expect(INTERSTITIAL_KEY).toBe('plane-duel:interstitial')
  })
})
