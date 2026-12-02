/**
 * 顶层路由决策（与 apps/client/src/route.ts 同源拷贝）：页面按返回值
 * 决定"我该在哪个页"，不匹配就跳转（redirectTo/reLaunch，见 pages 里的 ROUTES）。
 */
import type { Capacity } from '@plane-duel/shared'
import type { GameState } from './net/store'

export type View = 'lobby' | 'zone' | 'waiting' | 'result' | 'place' | 'play' | 'campaign'

type RouteState = Pick<GameState, 'table' | 'game' | 'playerId' | 'resultDismissed' | 'kicked'>

/** 结算页可见：刚打完一局、本人在排名里、尚未关闭结算页。 */
export function resultVisible(s: RouteState): boolean {
  const t = s.table
  if (t === null || t.phase !== 'waiting' || t.lastResult === null || s.resultDismissed) return false
  return t.lastResult.ranking.some((r) => r.playerId === s.playerId)
}

/**
 * overlay 只在"无桌且不在专区"时生效（H5 大厅入口）；小程序走 navigateTo，
 * 守卫调用一律不传 overlay（闯关页用 useAwayGuard）。进桌后桌流程永远优先。
 */
export function routeView(s: RouteState, zone: Capacity | null, overlay: 'none' | 'campaign' = 'none'): View {
  const t = s.table
  // 被踢后 store 已复位（table=null），这里显式锁定：绝不回牌桌
  if (s.kicked || t === null) {
    if (zone === null && overlay === 'campaign') return 'campaign'
    return zone === null ? 'lobby' : 'zone'
  }
  if (t.phase === 'waiting') return resultVisible(s) ? 'result' : 'waiting'
  if (s.game === null) return 'waiting'
  return s.game.phase === 'placing' ? 'place' : 'play'
}

/** 收到 roomClosed：正在看结算页就留在那里（只剩"返回大厅"）；否则直接回大厅。 */
export function leaveOnRoomClosed(s: RouteState): boolean {
  return !resultVisible(s)
}

/** view → 小程序页面路径（zone 需带 capacity 查询参数，由调用方拼）。 */
export const ROUTES: Record<View, string> = {
  lobby: '/pages/lobby/lobby',
  zone: '/pages/zone/zone',
  waiting: '/pages/waiting/waiting',
  result: '/pages/result/result',
  place: '/pages/place/place',
  play: '/pages/duel/duel',
  // 闯关是 navigateTo 出来的工具页（同 me/coins）：守卫不主动跳它，只有 campaign
  // 页自己跳进来；ROUTES 收录它只为 Record 穷尽（awayGuard 不会 redirectTo 到这里）。
  campaign: '/pages/campaign/campaign',
}
