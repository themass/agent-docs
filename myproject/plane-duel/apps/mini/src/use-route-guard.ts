/**
 * 页面路由守卫（替代 H5 AppShell 的单一 view 切换）：
 * 小程序里每个页面显示时与 store 每次变化时重算 routeView——
 * 本页不是该在的页就 redirectTo 过去（服务端随时可能推 table.state）。
 *
 * zone 页传自己的 capacity 作为 zone 上下文；其余页 zone=null。
 */
import { unref, watch, type Ref, type WatchStopHandle } from 'vue'
import { onLoad, onShow, onUnload } from '@dcloudio/uni-app'
import type { Capacity } from '@plane-duel/shared'
import { routeView, ROUTES, type View } from './route'
import { ensureSession } from './net/session'

/**
 * zone 上下文可以是 ref：专区页在 onLoad 里读 ?c= 后才确定容量，
 * 页面要先注册那个 onLoad（写 ref），本守卫的 check 用 unref 取最新值。
 */
export function useRouteGuard(self: View, zone: Capacity | null | Ref<Capacity | null> = null): void {
  const { store } = ensureSession()
  let stop: WatchStopHandle | null = null

  const check = () => {
    const z = unref(zone)
    const v = routeView(store.state, z)
    if (v === self) return
    uni.redirectTo({ url: ROUTES[v] + (v === 'zone' ? `?c=${z ?? 2}` : '') })
  }

  onLoad(() => {
    check()
    stop = watch(
      () => [store.state.table, store.state.game, store.state.resultDismissed, store.state.kicked],
      check,
    )
  })
  onShow(check)
  onUnload(() => stop?.())
}

/**
 * 工具页（我的/金币）守卫：这类页不在 routeView 的世界观里（叠在 lobby 上），
 * 只要路由结果落进对局链（waiting/place/play/result）就把用户接走，
 * lobby/zone 状态下留在本页。
 */
const IN_GAME: View[] = ['waiting', 'place', 'play', 'result']
export function useAwayGuard(): void {
  const { store } = ensureSession()
  let stop: WatchStopHandle | null = null
  const check = () => {
    const v = routeView(store.state, null)
    if (!IN_GAME.includes(v)) return
    uni.redirectTo({ url: ROUTES[v] })
  }
  onLoad(() => {
    check()
    stop = watch(() => [store.state.table, store.state.game, store.state.kicked], check)
  })
  onShow(check)
  onUnload(() => stop?.())
}
