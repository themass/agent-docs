/**
 * api-mp 单测：fake uni.request（按 url 路由 JsonResult），验证登录写 storage、
 * wxbind 带 Vpn-Token 头、errno!==0 抛中文文案。
 */
import { describe, it, expect, beforeEach } from 'vitest'
import { wxLogin, login, wxbind, fetchRecent, type UniLike } from '../src/net/api-mp'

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
    await expect(wxLogin('bad', u)).rejects.toThrow('微信登录失败，请重试')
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

  it('openid 已绑他人 → 抛服务端文案', async () => {
    const u = new FakeReq(() => ({ errno: 41009, data: null, error: '该微信已绑定其他账号' }))
    await expect(wxbind('tk', 'c', u)).rejects.toThrow('该微信已绑定其他账号')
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
