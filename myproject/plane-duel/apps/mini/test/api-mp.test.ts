/**
 * api-mp 单测：fake uni.request（按 url 路由 JsonResult），验证登录写 storage、
 * wxbind 带 Vpn-Token 头、errno!==0 抛中文文案。
 */
import { describe, it, expect, beforeEach } from 'vitest'
import { wxLogin, login, wxbind, fetchRecent, fetchCheckin, postCheckin, fetchVenues, type UniLike } from '../src/net/api-mp'
import { venueFee } from '@plane-duel/shared'

type Captured = { url: string; method?: string; header?: Record<string, string>; data?: string }

const store = new Map<string, string>()

function fakeStorage() {
  ;(globalThis as Record<string, unknown>).uni = {
    getStorageSync: (k: string) => store.get(k) ?? '',
    setStorageSync: (k: string, v: string) => void store.set(k, v),
    removeStorageSync: (k: string) => void store.delete(k),
  }
}

class FakeReq implements UniLike {
  calls: Captured[] = []
  constructor(private routes: (c: Captured) => unknown) {}
  request(opts: Captured & { success?(r: { statusCode: number; data: unknown }): void; fail?(e: { errMsg: string }): void }): void {
    this.calls.push(opts)
    opts.success?.({ statusCode: 200, data: this.routes(opts) })
  }
}

beforeEach(fakeStorage)

describe('wxLogin', () => {
  it('成功写 token 到 storage 并返回 {token,name}', async () => {
    const u = new FakeReq((c) => {
      expect(c.url).toBe('https://api.sspacee.com/vvv/api/game/v1/wxlogin')
      expect(JSON.parse(c.data!)).toEqual({ code: 'mock:abc' })
      return { errno: 0, data: { token: 'tk-1', name: 'wx_abc' }, error: null }
    })
    const r = await wxLogin('mock:abc', u)
    expect(r).toEqual({ token: 'tk-1', name: 'wx_abc' })
    expect(store.get('plane-duel:vpnToken')).toBe('tk-1')
  })

  it('errno!==0 抛服务端文案，不写 storage', async () => {
    store.clear()
    const u = new FakeReq(() => ({ errno: 41002, data: null, error: '微信登录失败，请重试' }))
    // i18n 2026-12-04：已知服务端中文→词条 key（渲染层 t()），未知才原样
    await expect(wxLogin('bad', u)).rejects.toThrow('login.wxRetry')
    expect(store.size).toBe(0)
  })
})

describe('login + wxbind（绑定兜底路径）', () => {
  it('login 走 /login；wxbind 带 Vpn-Token 头且 errno 0 即成功', async () => {
    const u = new FakeReq((c) => {
      if (c.url.endsWith('/login')) return { errno: 0, data: { token: 'tk-2', name: 'qa' }, error: null }
      if (c.url.endsWith('/wxbind')) {
        expect(c.header?.['Vpn-Token']).toBe('tk-2')
        expect(JSON.parse(c.data!)).toEqual({ code: 'mock:xyz' })
        return { errno: 0, data: null, error: null }
      }
      throw new Error('unexpected url ' + c.url)
    })
    const r = await login('qa', 'pw', u)
    expect(store.get('plane-duel:vpnToken')).toBe('tk-2')
    await wxbind(r.token, 'mock:xyz', u)
  })

  it('openid 已绑他人 → 已知服务端中文→词条 key', async () => {
    const u = new FakeReq(() => ({ errno: 41009, data: null, error: '该微信已绑定其他账号' }))
    await expect(wxbind('tk', 'c', u)).rejects.toThrow('login.wxBoundOther')
  })
})

describe('fetchRecent', () => {
  it('GET 带 Vpn-Token，MatchBrief → GameSummary 映射', async () => {
    const u = new FakeReq((c) => {
      expect(c.method).toBeUndefined()
      expect(c.url).toBe('https://api.sspacee.com/vvv/api/game/v1/matches/recent?limit=10')
      expect(c.header?.['Vpn-Token']).toBe('tk')
      return {
        errno: 0,
        data: [
          { matchId: 't1:g1', mode: 'duel', preset: 'standard', capacity: 2, startedAtMs: 100, endedAtMs: 200, finalRank: 1, hits: 6, deltaStar: 1, win: 1, scoring: 1 },
          { matchId: 't2:g1', mode: 'duel', preset: 'beginner', capacity: 2, startedAtMs: 100, endedAtMs: 200, finalRank: 1, hits: 3, deltaStar: 0, win: 1, scoring: 0 },
        ],
        error: null,
      }
    })
    const list = await fetchRecent('tk', 10, u)
    expect(list[0]).toEqual({ id: 't1:g1', at: 100, mode: 'duel', preset: 'standard', capacity: 2, rank: 1, withBots: false, win: true, hits: 6, delta: 1 })
    expect(list[1].withBots).toBe(true) // scoring=0 ⇔ 有电脑参与
  })
})

describe('运营层接口（ops plan Task 11）', () => {
  it('fetchCheckin：GET /coins/checkin 带 Vpn-Token，返回 CheckinView', async () => {
    const u = new FakeReq((c) => {
      expect(c.url).toBe('https://api.sspacee.com/vvv/api/game/v1/coins/checkin')
      expect(c.method).toBeUndefined()
      expect(c.header?.['Vpn-Token']).toBe('tk')
      return { errno: 0, data: { streak: 2, canCheckin: true, nextReward: 40 }, error: null }
    })
    expect(await fetchCheckin('tk', u)).toEqual({ streak: 2, canCheckin: true, nextReward: 40 })
  })

  it('postCheckin：POST 同 url，返回 {granted,balance,streak,nextReward}', async () => {
    const u = new FakeReq((c) => {
      expect(c.method).toBe('POST')
      expect(c.url).toBe('https://api.sspacee.com/vvv/api/game/v1/coins/checkin')
      expect(c.header?.['Vpn-Token']).toBe('tk')
      return { errno: 0, data: { granted: 40, balance: 320, streak: 3, nextReward: 50 }, error: null }
    })
    expect(await postCheckin('tk', u)).toEqual({ granted: 40, balance: 320, streak: 3, nextReward: 50 })
  })

  it('fetchVenues：GET /venues 返回行；errno!==0（UNSUPPORTED）抛错 → 调用方回退常量', async () => {
    const row = { capacity: 2, preset: 'standard', ticket: 'standard', label: '标准', fee: 55, reward: 90 }
    const ok = new FakeReq(() => ({ errno: 0, data: [row], error: null }))
    expect(await fetchVenues('tk', ok)).toEqual([row])
    const off = new FakeReq(() => ({ errno: 40300, data: null, error: '运营目录未装配' }))
    await expect(fetchVenues('tk', off)).rejects.toThrow('运营目录未装配')
  })
})

describe('venueFee 回退（与 H5 同一 shared 实现）', () => {
  const rows = [
    { capacity: 2, preset: 'standard', ticket: 'standard', label: '标准', fee: 55, reward: 90 },
    { capacity: 2, preset: 'expert', ticket: 'advanced', label: '高级', fee: 110, reward: 170 },
  ]
  it('venues=null 回退 TICKETS；有行用行值；无行（停用）null', () => {
    expect(venueFee(null, 2, 'standard')).toEqual({ fee: 50, reward: 80 })
    expect(venueFee(rows, 2, 'standard')).toEqual({ fee: 55, reward: 90 })
    expect(venueFee(rows, 2, 'free')).toBeNull()
  })
})
