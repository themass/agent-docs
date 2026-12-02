/**
 * 小程序 WebSocket：uni.connectSocket 上的 v1 信封协议（与 apps/client/net/socket.ts 同口径）。
 *
 *   → {v:1, cmd, seq, data}    ← {v:1, evt, seq, ref, data}
 *
 * 鉴权：微信 socketTask 不能自定义 header，握手用 `?vpnToken=` 查询参数
 * （与 H5 同一条拦截器路径）。token 从 storage-mp 读（登录成功后写入），
 * 绝不放进小程序页面参数。
 *
 * 自动重连 1s→8s 指数退避；"从未认证成功 + 重连触顶 → 判定登录过期" 与 H5 同一纯函数。
 */

import { ref, type Ref } from 'vue'
import {
  serverClock,
  type ClientMessage,
  type ErrorCode,
  type ServerMessage,
  type TableView,
} from '@plane-duel/shared'
import { getItem } from './storage-mp'
import { VPN_TOKEN_KEY } from '../config'

export type SocketStatus = 'connecting' | 'open' | 'closed' | 'superseded'

export type SocketHandle = {
  send(msg: ClientMessage): void
  /** 广告两段式等 shared 联合类型之外的命令（cmd 面以 GameHub 为准） */
  sendCmd(cmd: string, data: Json): void
  onMessage(cb: (m: ServerMessage) => void): void
  /** 未映射进 ServerMessage 的原始事件（ad.challenge）；返回退订函数 */
  onRaw(cb: (evt: string, data: AnyJson) => void): () => void
  close(): void
  status: Ref<SocketStatus>
}

export function getVpnToken(): string {
  return getItem(VPN_TOKEN_KEY)
}

export function withToken(url: string, token: string): string {
  return `${url}${url.includes('?') ? '&' : '?'}vpnToken=${encodeURIComponent(token)}`
}

// ================================================================ 命令映射
// 与 client/socket.ts toCmd 逐字一致（Java GameHub 命令面单点维护在两处拷贝——
// 协议文档 docs/game/protocol.md 是唯一真相，改一处必须同步另一处）。

type Json = Record<string, unknown>

export function toCmd(m: ClientMessage): { cmd: string; data: Json } | null {
  switch (m.type) {
    case 'auth':
      return null // Java 侧握手即鉴权，没有 auth 命令
    case 'setNickname':
      return { cmd: 'nickname.set', data: { nickname: m.nickname } }
    case 'createRoom':
      return { cmd: 'room.create', data: { capacity: m.capacity, rules: m.rules, listed: m.listed } }
    case 'joinRoom':
      return { cmd: 'room.join', data: { roomCode: m.roomCode } }
    case 'joinListed':
      return { cmd: 'room.join', data: { tableId: m.tableId } }
    case 'updateRules':
      return { cmd: 'room.rules', data: { rules: m.rules } }
    case 'setReady':
      return { cmd: 'room.ready', data: { ready: m.ready, rulesVersion: m.rulesVersion } }
    case 'queueJoin':
      return {
        cmd: 'queue.join',
        data: m.ticket
          ? { capacity: m.capacity, preset: m.preset, ticket: m.ticket }
          : { capacity: m.capacity, preset: m.preset },
      }
    case 'queueLeave':
      return { cmd: 'queue.leave', data: {} }
    case 'createPractice':
      return { cmd: 'practice.create', data: { capacity: m.capacity, preset: m.preset } }
    case 'kick':
      return { cmd: 'room.kick', data: { playerId: m.playerId } }
    case 'setListed':
      return { cmd: 'room.listed', data: { listed: m.listed } }
    case 'roomListSubscribe':
      return { cmd: 'room.list', data: { subscribe: true, capacity: m.capacity } }
    case 'roomListUnsubscribe':
      return { cmd: 'room.list', data: { subscribe: false } }
    case 'placePlane':
      return { cmd: 'game.place', data: { planes: m.planes } }
    case 'fire':
      return { cmd: 'game.fire', data: { row: m.row, col: m.col } }
    case 'useItem':
      return { cmd: 'game.item', data: { itemId: m.itemId } }
    case 'leaveRoom':
      return { cmd: 'room.leave', data: {} }
    case 'profileRequest':
      return { cmd: 'profile.get', data: {} }
    case 'rankListRequest':
      return { cmd: 'rank.list', data: {} }
    case 'coinRequest':
      return { cmd: 'coins.ledger', data: {} }
    case 'adRewardRequest':
      return { cmd: 'coin.adReward', data: { adRef: m.slot } }
    case 'campaignStart':
      return { cmd: 'campaign.start', data: { seq: m.seq } }
    case 'campaignStateRequest':
      return { cmd: 'campaign.state', data: {} }
  }
}

// ================================================================ 事件映射
// 与 client/socket.ts fromEvt 逐字一致（同上：改一处同步另一处）。

type AnyJson = Record<string, any>

export function mapErrorCode(code: string, message: string): ErrorCode {
  if (code === 'UNKNOWN_CMD') return 'UNKNOWN_TYPE'
  if (code === 'BALANCE_LOW') return 'NOT_ENOUGH_COINS'
  if (code === 'QUOTA_EXCEEDED') return message.includes('广告') ? 'AD_LIMIT' : 'DAILY_TICKET_LIMIT'
  return code as ErrorCode
}

export function fromEvt(evt: string, d: AnyJson, auth: { authed: boolean }): ServerMessage[] {
  switch (evt) {
    case 'profile.now': {
      const out: ServerMessage[] = []
      const playerId = String(d.userId ?? '')
      if (!auth.authed && playerId) {
        auth.authed = true
        out.push({ type: 'ready', playerId, token: '', nickname: d.nickname ?? '' })
      }
      const rank = d.rank ?? { tier: 0, stars: 0, lossStreak: 0 }
      out.push({
        type: 'profile',
        profile: {
          nickname: d.nickname ?? '',
          rank: { tier: rank.tier, stars: rank.stars, lossStreak: rank.lossStreak },
          season: d.season ?? 0,
          stats: {
            wins: rank.wins ?? 0,
            losses: rank.losses ?? 0,
            totalHits: rank.totalHits ?? 0,
            bestTier: rank.bestTier ?? 0,
            bestStars: rank.bestStars ?? 0,
            streak: rank.streak ?? 0,
            scoringGames: rank.scoringGames ?? 0,
          },
          recent: [],
          coins: d.coins?.balance ?? 0,
        },
      })
      return out
    }
    case 'table.state':
      if (d.table !== undefined)
        return [{ type: 'state', table: d.table as TableView, game: d.game ?? null } as unknown as ServerMessage]
      return [{ type: 'tableState', table: d as unknown as TableView }]
    case 'table.kicked':
      return [{ type: 'kicked', roomCode: d.roomCode }]
    case 'table.closed':
      return [{ type: 'roomClosed' }]
    case 'queue.status':
      return [{ type: 'queueStatus', ...(d as object) } as unknown as ServerMessage]
    case 'queue.timeout':
      return [{ type: 'queueTimeout' }]
    case 'room.list':
      return [{ type: 'roomList', capacity: d.capacity, entries: d.entries }]
    case 'phase.changed':
      return [{ type: 'phaseChanged', phase: d.phase, deadlineAt: d.deadlineAt, turn: d.turn, round: d.round }]
    case 'game.planeAccepted':
      return [{ type: 'planeAccepted', planes: d.planes }]
    case 'game.shot':
      return [{ type: 'shotResult', by: d.by, row: d.row, col: d.col, result: d.result, planeId: d.planeId, nextTurn: d.nextTurn }]
    case 'game.destroyed':
      return [{ type: 'planeDestroyed', ownerId: d.ownerId, planeId: d.planeId }]
    case 'game.over':
      return [{ type: 'gameOver', result: { ranking: d.ranking, reason: d.reason } }]
    case 'game.submitted':
      return [{ type: 'submitted', playerId: d.playerId, round: d.round }]
    case 'game.roundResult':
      return [{ type: 'roundResult', ...(d as object) } as unknown as ServerMessage]
    case 'game.playerOut':
      return [{ type: 'playerOut', playerId: d.playerId, round: d.round }]
    case 'player.presence':
      return [{ type: 'presence', playerId: d.playerId, connected: d.connected }]
    case 'rank.changed':
      return [{ type: 'rankChanged', delta: d.delta, rank: d.rank, reason: d.reason }]
    case 'rank.list':
      return [{ type: 'rankList', season: d.season, entries: d.entries }]
    case 'coins.now':
      return [{ type: 'coinsChanged', delta: d.delta, reason: d.reason, balance: d.balance, ...(d.capped ? { capped: true } : {}) }]
    case 'coins.ledger': {
      const ledger = (d.ledger ?? []).map((e: AnyJson) => ({ id: e.entryKey, at: e.atMs, delta: e.delta, reason: e.reason }))
      return [{ type: 'coins', balance: d.balance, ledger, daily: null } as unknown as ServerMessage]
    }
    case 'campaign.state':
      return [{ type: 'campaignState', levels: d.levels ?? [], next: d.next ?? 0 }]
    case 'error':
      return [{ type: 'error', code: mapErrorCode(d.code, d.message ?? ''), message: d.message }]
    default:
      // ad.challenge 由 rawListeners 消费（广告两段式），不报警
      if (evt !== 'ad.challenge') console.warn('未映射的服务端事件', evt, d)
      return []
  }
}

/** 重连放弃判定（与 client 同一口径的纯函数，便于单测）。 */
export function shouldStopReconnectAsExpired(everAuthed: boolean, reconnectAttempts: number, threshold = 3): boolean {
  return !everAuthed && reconnectAttempts >= threshold
}

// ================================================================ 连接

/**
 * uni.connectSocket 返回 SocketTask。刻意注入 uni 依赖以便 node 环境单测
 * （fake uni：记录 connectSocket 参数与 send 帧，模拟 open/close/onMessage）。
 */
export type UniLike = {
  connectSocket(opts: { url: string }): {
    onOpen(cb: () => void): void
    onClose(cb: () => void): void
    onError(cb: (e: unknown) => void): void
    onMessage(cb: (e: { data: string }) => void): void
    send(opts: { data: string }): void
    close(): void
  }
}

export function connectMpSocket(
  opts: {
    url: string
    token: string
    onExpired?: () => void
    uniImpl?: UniLike
    setTimeoutImpl?: (fn: () => void, ms: number) => void
  },
): SocketHandle {
  // 真实 uni.connectSocket 的签名比 UniLike 宽（opts 必填项更多）；运行时兼容，按最小面转型
  const u: UniLike = opts.uniImpl ?? (uni as unknown as UniLike)
  const later = opts.setTimeoutImpl ?? ((fn, ms) => setTimeout(fn, ms))
  const status = ref<SocketStatus>('connecting')
  const listeners: ((m: ServerMessage) => void)[] = []
  const rawListeners: ((evt: string, data: AnyJson) => void)[] = []
  let delay = 1000
  let stopped = false
  let seq = 0
  const auth = { authed: false }
  let everAuthed = false
  let reconnects = 0
  let task: ReturnType<UniLike['connectSocket']> | null = null

  const sendRaw = (c: { cmd: string; data: Json }) => {
    if (status.value === 'open' && task) task.send({ data: JSON.stringify({ v: 1, cmd: c.cmd, seq: ++seq, data: c.data }) })
  }

  const open = () => {
    status.value = 'connecting'
    auth.authed = false // 重连后 ready 重新合成（store 幂等）
    task = u.connectSocket({ url: withToken(opts.url, opts.token) })
    task.onOpen(() => {
      status.value = 'open'
      delay = 1000
      sendRaw({ cmd: 'profile.get', data: {} }) // 服务端连接即推 profile.now，这条兜底
    })
    task.onMessage((e) => {
      let m: AnyJson
      try {
        m = JSON.parse(String(e.data))
      } catch {
        console.warn('无法解析的服务端消息', e.data)
        return
      }
      // perf spec §C：信封级 serverNowMs（旧 jar 无此字段 → 不校准）
      if (typeof m.serverNowMs === 'number') serverClock.observe(m.serverNowMs, Date.now())
      if (typeof m.evt !== 'string') return
      for (const l of rawListeners) l(m.evt, m.data ?? {}) // 广告等原始事件先广播
      for (const out of fromEvt(m.evt, m.data ?? {}, auth)) for (const l of listeners) l(out)
      if (auth.authed) everAuthed = true
    })
    task.onClose(() => {
      status.value = 'closed'
      if (stopped) return
      if (shouldStopReconnectAsExpired(everAuthed, reconnects)) {
        stopped = true
        opts.onExpired?.()
        return
      }
      reconnects += 1
      later(open, delay)
      delay = Math.min(delay * 2, 8000)
    })
    task.onError(() => task?.close())
  }

  open()

  return {
    status,
    send(msg) {
      const c = toCmd(msg)
      if (c) sendRaw(c)
    },
    sendCmd(cmd, data) {
      sendRaw({ cmd, data })
    },
    onMessage(cb) {
      listeners.push(cb)
    },
    onRaw(cb) {
      rawListeners.push(cb)
      return () => {
        const i = rawListeners.indexOf(cb)
        if (i >= 0) rawListeners.splice(i, 1)
      }
    },
    close() {
      stopped = true
      task?.close()
    },
  }
}
