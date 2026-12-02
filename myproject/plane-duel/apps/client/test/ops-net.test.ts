/**
 * 运营层 H5 接线（ops plan Task 10）：
 * http 三函数（checkin GET/POST、venues）+ 门票回退模型 + socket campaign 映射
 * + route campaign 视图。fetch/WS 桩法同 auth.test.ts / socket.test.ts。
 */
import { describe, it, expect, vi, afterEach } from 'vitest'
import { fetchCheckin, fetchVenues, postCheckin } from '../src/net/http'
import { venueFee } from '../src/ops-model'
import { TICKETS } from '@plane-duel/shared'
import { connectSocket } from '../src/net/socket'
import { createGameStore } from '../src/net/store'
import { routeView } from '../src/route'

const CHECKIN_URL = '/vvv/api/game/v1/coins/checkin'
const VENUES_URL = '/vvv/api/game/v1/venues'

const jsonRes = (body: unknown, ok = true, status = 200) => ({ ok, status, json: async () => body })

afterEach(() => {
  vi.unstubAllGlobals()
})

type FetchInit = { method?: string; headers?: Record<string, string>; body?: string }

describe('http.ts 运营层接口', () => {
  it('fetchCheckin：GET /coins/checkin，Vpn-Token 头，返回 CheckinView', async () => {
    const fetchMock = vi.fn(async (_url: string, _init?: FetchInit) => jsonRes({ errno: 0, data: { streak: 3, canCheckin: false, nextReward: 50 }, error: null }))
    vi.stubGlobal('fetch', fetchMock)
    const v = await fetchCheckin('TKN')
    const [url, init] = fetchMock.mock.calls[0]!
    expect(url).toBe(CHECKIN_URL)
    expect(init).toMatchObject({ headers: { 'Vpn-Token': 'TKN' } })
    expect(v).toEqual({ streak: 3, canCheckin: false, nextReward: 50 })
  })

  it('postCheckin：POST /coins/checkin，返回 {granted,balance,streak,nextReward}', async () => {
    const fetchMock = vi.fn(async (_url: string, _init?: FetchInit) =>
      jsonRes({ errno: 0, data: { granted: 40, balance: 320, streak: 4, nextReward: 50 }, error: null }),
    )
    vi.stubGlobal('fetch', fetchMock)
    const r = await postCheckin('TKN')
    const [url, init] = fetchMock.mock.calls[0]!
    expect(url).toBe(CHECKIN_URL)
    expect(init).toMatchObject({ method: 'POST', headers: { 'Vpn-Token': 'TKN' } })
    expect(r).toEqual({ granted: 40, balance: 320, streak: 4, nextReward: 50 })
  })

  it('fetchVenues：GET /venues 返回 VenueView 行', async () => {
    const row = { capacity: 2, preset: 'standard', ticket: 'standard', label: '标准', fee: 50, reward: 80 }
    const fetchMock = vi.fn(async (_url: string, _init?: FetchInit) => jsonRes({ errno: 0, data: [row], error: null }))
    vi.stubGlobal('fetch', fetchMock)
    expect(await fetchVenues('TKN')).toEqual([row])
    expect(fetchMock.mock.calls[0]![0]).toBe(VENUES_URL)
  })

  it('fetchVenues：旧 jar 404 → 抛错（调用方回退打包常量）', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => jsonRes({}, false, 404)))
    await expect(fetchVenues('TKN')).rejects.toThrow('HTTP 404')
  })
})

describe('venueFee 回退（Review Focus #5）', () => {
  const rows = [
    { capacity: 2, preset: 'standard', ticket: 'standard', label: '标准', fee: 55, reward: 90 },
    { capacity: 2, preset: 'expert', ticket: 'advanced', label: '高级', fee: 110, reward: 170 },
  ]
  it('venues=null（旧 jar/拉取失败）：逐值回退 TICKETS 打包常量，渲染与改动前一致', () => {
    expect(venueFee(null, 2, 'standard')).toEqual({ fee: TICKETS.standard.fee, reward: TICKETS.standard.reward })
  })
  it('venues 有行：显示与 canAfford 用行值（运营改价立即生效）', () => {
    expect(venueFee(rows, 2, 'standard')).toEqual({ fee: 55, reward: 90 })
  })
  it('venues 已载入但该 (capacity,ticket) 无启用行（停用）：null，档位不可点', () => {
    expect(venueFee(rows, 2, 'free')).toBeNull()
    expect(venueFee(rows, 4, 'standard')).toBeNull()
  })
})

class FakeWS {
  static OPEN = 1
  static instances: FakeWS[] = []
  readyState = 0
  sent: string[] = []
  onopen: (() => void) | null = null
  onmessage: ((ev: { data: string }) => void) | null = null
  onclose: (() => void) | null = null
  onerror: (() => void) | null = null
  constructor(readonly url: string) {
    FakeWS.instances.push(this)
  }
  send(data: string) {
    this.sent.push(data)
  }
  close() {}
  open() {
    this.readyState = FakeWS.OPEN
    this.onopen?.()
  }
  emit(evt: string, data: unknown, ref: number | null = null) {
    this.onmessage?.({ data: JSON.stringify({ v: 1, evt, seq: 0, ref, data }) })
  }
}

describe('socket campaign 映射', () => {
  const stubEnv = () => {
    const store = new Map<string, string>([['plane-duel:vpnToken', 'TKN']])
    vi.stubGlobal('localStorage', {
      getItem: (k: string) => store.get(k) ?? null,
      setItem: (k: string, v: string) => void store.set(k, v),
      removeItem: (k: string) => void store.delete(k),
    })
    vi.stubGlobal('WebSocket', FakeWS)
  }

  it('campaignStateRequest → cmd campaign.state；campaignStart → campaign.start {seq}', () => {
    stubEnv()
    FakeWS.instances = []
    const sock = connectSocket({ url: 'ws://x/api/game/ws', playerId: 'p1', nickname: () => 'nick' })
    FakeWS.instances[0]!.open()
    sock.send({ type: 'campaignStateRequest' })
    sock.send({ type: 'campaignStart', seq: 3 })
    const frames = FakeWS.instances[0]!.sent.slice(1).map((s) => JSON.parse(s))
    expect(frames[0]).toMatchObject({ v: 1, cmd: 'campaign.state', data: {} })
    expect(frames[1]).toMatchObject({ v: 1, cmd: 'campaign.start', data: { seq: 3 } })
    sock.close()
  })

  it('campaign.state 事件 → store.campaign {levels,next}', () => {
    stubEnv()
    FakeWS.instances = []
    const st = createGameStore()
    const sock = connectSocket({ url: 'ws://x/api/game/ws', playerId: 'p1', nickname: () => 'nick' })
    sock.onMessage(st.apply)
    FakeWS.instances[0]!.open()
    FakeWS.instances[0]!.emit('campaign.state', { levels: [{ seq: 1, won: true, bestMoves: 9 }], next: 2 })
    expect(st.state.campaign).toEqual({ levels: [{ seq: 1, won: true, bestMoves: 9 }], next: 2 })
    sock.close()
  })
})

describe('route：campaign 视图', () => {
  const offline = { table: null, game: null, playerId: null, resultDismissed: false, kicked: false }
  it('大厅 + 闯关开：view=campaign；闯关关：view=lobby', () => {
    expect(routeView(offline, null, 'campaign')).toBe('campaign')
    expect(routeView(offline, null, 'none')).toBe('lobby')
  })
  it('在专区时闯关入口不可达（专区优先）；进桌后桌流程优先（overlay 不劫持）', () => {
    expect(routeView(offline, 2, 'campaign')).toBe('zone')
    const t = { roomCode: '1', kind: 'practice' as const, capacity: 2 as const, rules: {} as never, rulesVersion: 0, listed: false, hostId: null, phase: 'inGame' as const, seats: [], lastResult: null }
    const inTable = { ...offline, table: t, playerId: 'me' }
    expect(routeView(inTable, null, 'campaign')).not.toBe('campaign')
  })
})
