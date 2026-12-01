/**
 * 小程序 HTTP：uni.request 打 /api/game/v1/**（后端这条路径明文 JsonResult，不加密）。
 *
 * 契约（WxAuthController / GameLoginController）：
 *   POST /wxlogin   body {code}                    → data {token, name}
 *   POST /login     body {name, pwd}               → data {token, name}
 *   POST /wxbind    header Vpn-Token + body {code} → errno 0（幂等；openid 已绑他人则非 0）
 *   GET  /matches/recent?limit=N  header Vpn-Token → data MatchBrief[]
 *
 * 失败语义与 H5 auth.ts 一致：HTTP 非 2xx 或 errno!==0 抛错（优先透出服务端中文文案）。
 * wx.login 的 code 只能消费一次；每次调用前现取。
 *
 * mock 网关口径（真 AppID 到手前）：dev 工具里 wx.login 返回 code=mock:xxx，
 * 后端 WxMiniClient 在 game.wx.mock=true 时把 mock: 前缀 code 直接当 openid 换会话——
 * 与 testserverV WxMiniClientMock 对齐；线上后端不开 mock。
 */

import type { Capacity, GameSummary, Mode, PresetId } from '@plane-duel/shared'
import { API_BASE, VPN_TOKEN_KEY } from '../config'
import { setItem } from './storage-mp'

type UniRequest = {
  url: string
  method?: 'GET' | 'POST'
  header?: Record<string, string>
  data?: string
}

export type UniLike = {
  request(opts: UniRequest & {
    success?(r: { statusCode: number; data: unknown }): void
    fail?(e: { errMsg: string }): void
  }): void
}

type LoginResult = { token: string; name: string }
type JsonResult<T> = { errno: number; data: T | null; error: string | null }

function request(u: UniLike, opts: UniRequest): Promise<JsonResult<unknown>> {
  return new Promise((resolve, reject) => {
    u.request({
      ...opts,
      success: (r) => {
        if (r.statusCode < 200 || r.statusCode >= 300) {
          reject(new Error(`HTTP ${r.statusCode}`))
          return
        }
        resolve(r.data as JsonResult<unknown>)
      },
      fail: (e) => reject(new Error(e.errMsg || '网络请求失败')),
    })
  })
}

async function post(u: UniLike, path: string, payload: object, token?: string): Promise<JsonResult<unknown>> {
  return request(u, {
    url: `${API_BASE}/api/game/v1${path}`,
    method: 'POST',
    header: {
      'Content-Type': 'application/json',
      ...(token ? { 'Vpn-Token': token } : {}),
    },
    data: JSON.stringify(payload),
  })
}

function check<T>(body: JsonResult<unknown>, fallback: string): T {
  if (body.errno !== 0 || body.data === null) throw new Error(body.error ?? fallback)
  return body.data as T
}

/** 微信一键登录：成功即写 token（storage），返回 {token, name}。 */
export async function wxLogin(code: string, u: UniLike = uni): Promise<LoginResult> {
  const data = check<LoginResult>(await post(u, '/wxlogin', { code }), '登录失败，请稍后再试')
  setItem(VPN_TOKEN_KEY, data.token)
  return data
}

/** 账号密码登录并写 token（绑定兜底路径的第一步）。 */
export async function login(name: string, pwd: string, u: UniLike = uni): Promise<LoginResult> {
  const data = check<LoginResult>(await post(u, '/login', { name, pwd }), '登录失败')
  setItem(VPN_TOKEN_KEY, data.token)
  return data
}

/** 把当前微信身份绑到已登录账号（调用方须已 login 拿到 token）。 */
export async function wxbind(token: string, code: string, u: UniLike = uni): Promise<void> {
  const body = await post(u, '/wxbind', { code }, token)
  if (body.errno !== 0) throw new Error(body.error ?? '绑定失败')
}

type MatchBrief = {
  matchId: string
  mode: string
  preset: string
  capacity: number
  startedAtMs: number
  endedAtMs: number
  finalRank: number
  hits: number
  deltaStar: number
  win: number
  scoring: number
}

/** 近期战绩（档案页）；失败抛错由调用方静默处理（空态兜底）。 */
export async function fetchRecent(token: string, limit = 10, u: UniLike = uni): Promise<GameSummary[]> {
  const body = await request(u, {
    url: `${API_BASE}/api/game/v1/matches/recent?limit=${limit}`,
    header: { 'Vpn-Token': token },
  })
  const list = check<MatchBrief[]>(body as JsonResult<MatchBrief[]>, '拉取战绩失败')
  return list.map((m): GameSummary => ({
    id: m.matchId,
    at: m.startedAtMs,
    mode: m.mode as Mode,
    preset: m.preset as PresetId,
    capacity: m.capacity as Capacity,
    rank: m.finalRank,
    withBots: m.scoring === 0,
    win: m.win === 1,
    hits: m.hits,
    delta: m.deltaStar,
  }))
}
