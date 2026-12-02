/**
 * socket-mp 单测：fake uni（记录 connectSocket 的 url、send 帧；手动触发 open/message/close）
 * ——验证 token 拼进 query、信封帧格式、退避重连计数、过期判定。
 */
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { connectMpSocket, withToken, shouldStopReconnectAsExpired, type UniLike } from '../src/net/socket-mp'

type Task = {
  onOpen(cb: () => void): void
  onClose(cb: () => void): void
  onError(cb: (e: unknown) => void): void
  onMessage(cb: (e: { data: string }) => void): void
  send(opts: { data: string }): void
  close(): void
}

class FakeUni implements UniLike {
  urls: string[] = []
  frames: string[] = []
  closedCount = 0
  private tasks: { task: Task; open?: () => void; msg?: (e: { data: string }) => void; closeEv?: () => void }[] = []

  connectSocket(opts: { url: string }): Task {
    this.urls.push(opts.url)
    const entry: (typeof this.tasks)[number] = {
      task: {
        onOpen: (cb) => (entry.open = cb),
        onClose: (cb) => (entry.closeEv = cb),
        onError: () => {},
        onMessage: (cb) => (entry.msg = cb),
        send: (o) => this.frames.push(o.data),
        close: () => this.closedCount++,
      },
    }
    this.tasks.push(entry)
    return entry.task
  }

  /** 触发最近一条连接的 open */
  fireOpen(i = this.tasks.length - 1): void {
    this.tasks[i].open?.()
  }
  fireEvt(i: number, evt: string, data: unknown): void {
    this.tasks[i].msg?.({ data: JSON.stringify({ v: 1, evt, seq: 0, ref: 0, data }) })
  }
  /** 任意信封（含信封级 serverNowMs 等扩展字段） */
  fireEnvelope(i: number, frame: Record<string, unknown>): void {
    this.tasks[i].msg?.({ data: JSON.stringify(frame) })
  }
  fireClose(i = this.tasks.length - 1): void {
    this.tasks[i].closeEv?.()
  }
}

beforeEach(() => {
  vi.useFakeTimers()
})

describe('withToken', () => {
  it('query 拼 vpnToken（无 ? 与有 ? 两种）', () => {
    expect(withToken('wss://h/ws', 'tok')).toBe('wss://h/ws?vpnToken=tok')
    expect(withToken('wss://h/ws?a=1', 't/ok')).toBe('wss://h/ws?a=1&vpnToken=t%2Fok')
  })
})

describe('connectMpSocket', () => {
  it('连接 URL 带 token；open 后补发 profile.get', () => {
    const u = new FakeUni()
    connectMpSocket({ url: 'wss://h/ws', token: 'tk', uniImpl: u })
    expect(u.urls[0]).toBe('wss://h/ws?vpnToken=tk')
    u.fireOpen()
    expect(JSON.parse(u.frames[0])).toEqual({ v: 1, cmd: 'profile.get', seq: 1, data: {} })
  })

  it('evt → ServerMessage 映射；profile.now 合成一次 ready', () => {
    const u = new FakeUni()
    const h = connectMpSocket({ url: 'wss://h/ws', token: 'tk', uniImpl: u })
    const got: unknown[] = []
    h.onMessage((m) => got.push(m))
    u.fireOpen()
    u.fireEvt(0, 'profile.now', { userId: 'u1', nickname: '隼', rank: { tier: 3, stars: 2, lossStreak: 0 }, coins: { balance: 230 } })
    expect((got[0] as { type: string }).type).toBe('ready')
    expect((got[1] as { profile: { coins: number } }).profile.coins).toBe(230)
    // 第二次不再合成 ready
    u.fireEvt(0, 'profile.now', { userId: 'u1' })
    expect((got[2] as { type: string }).type).toBe('profile')
  })

  it('send(ClientMessage) → 信封 cmd 帧', () => {
    const u = new FakeUni()
    const h = connectMpSocket({ url: 'wss://h/ws', token: 'tk', uniImpl: u })
    u.fireOpen()
    h.send({ type: 'fire', row: 5, col: 6 })
    h.send({ type: 'queueJoin', capacity: 2, preset: 'standard' })
    expect(JSON.parse(u.frames[1])).toEqual({ v: 1, cmd: 'game.fire', seq: 2, data: { row: 5, col: 6 } })
    expect(JSON.parse(u.frames[2])).toEqual({ v: 1, cmd: 'queue.join', seq: 3, data: { capacity: 2, preset: 'standard' } })
  })

  it('断线重连退避 1s→2s→4s；每次重连带同样 token', () => {
    const u = new FakeUni()
    connectMpSocket({ url: 'wss://h/ws', token: 'tk', uniImpl: u })
    u.fireOpen() // 认证成功过 → 无限重连
    u.fireClose()
    vi.advanceTimersByTime(1000)
    expect(u.urls.length).toBe(2)
    u.fireClose()
    vi.advanceTimersByTime(1999)
    expect(u.urls.length).toBe(2)
    vi.advanceTimersByTime(1)
    expect(u.urls.length).toBe(3)
    u.fireClose()
    vi.advanceTimersByTime(3999)
    expect(u.urls.length).toBe(3)
    vi.advanceTimersByTime(1)
    expect(u.urls.length).toBe(4)
  })

  it('从未认证成功 + 重连触顶 3 → onExpired，不再重连', () => {
    const u = new FakeUni()
    let expired = 0
    const h = connectMpSocket({ url: 'wss://h/ws', token: 'tk', onExpired: () => expired++, uniImpl: u })
    for (let i = 0; i < 5; i++) {
      u.fireClose()
      vi.advanceTimersByTime(20000)
    }
    expect(expired).toBe(1)
    expect(u.urls.length).toBe(4) // 首连 + 3 次重连后停
    h.close()
  })

  it('close() 后不再重连', () => {
    const u = new FakeUni()
    const h = connectMpSocket({ url: 'wss://h/ws', token: 'tk', uniImpl: u })
    h.close()
    u.fireClose()
    vi.advanceTimersByTime(20000)
    expect(u.urls.length).toBe(1)
  })
})

describe('shouldStopReconnectAsExpired', () => {
  it('认证成功过就永不放弃', () => {
    expect(shouldStopReconnectAsExpired(true, 99)).toBe(false)
  })
  it('从未认证成功且触顶才放弃', () => {
    expect(shouldStopReconnectAsExpired(false, 2)).toBe(false)
    expect(shouldStopReconnectAsExpired(false, 3)).toBe(true)
  })
})

describe('信封 serverNowMs 校准（perf spec §C）', () => {
  it('带字段的帧喂 serverClock；旧 jar 帧不污染', async () => {
    const { serverClock } = await import('@plane-duel/shared')
    const skew = 5 * 60 * 1000
    const u = new FakeUni()
    const h = connectMpSocket({ url: 'wss://h/ws', token: 'tk', uniImpl: u })
    u.fireOpen()
    for (let i = 0; i < 3; i++)
      u.fireEnvelope(0, { v: 1, evt: 'phase.changed', seq: i, ref: null, serverNowMs: Date.now() + skew, data: { phase: 'playing' } })
    const off = serverClock.offset()
    expect(off).toBeGreaterThanOrEqual(skew - 10)
    expect(off).toBeLessThanOrEqual(skew + 10)
    u.fireEvt(0, 'phase.changed', { phase: 'playing' }) // 旧 jar 无字段
    expect(Number.isFinite(serverClock.now(Date.now()))).toBe(true)
    h.close()
  })
})
