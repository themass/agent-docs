/**
 * 会话单例：store + socket 挂在模块级（小程序 JS 运行时里模块常驻，
 * 跨页面切换不断线——与 H5 AppShell 的"登录后一直连"语义一致）。
 *
 * 页面只 ensureSession() 拿引用；socket 的消息永远喂给同一个 store，
 * 页面用 route.ts 的 routeView 决定"我该在哪个页/该跳去哪"。
 * 登录过期（从未认证成功 + 重连触顶）→ reLaunch 登录页（token 已无效）。
 */
import { createGameStore, type GameStore } from './store'
import { connectMpSocket, getVpnToken, type SocketHandle } from './socket-mp'
import { delItem } from './storage-mp'
import { VPN_TOKEN_KEY, WS_URL } from '../config'

let store: GameStore | null = null
let socket: SocketHandle | null = null

export function ensureSession(): { store: GameStore; socket: SocketHandle } {
  if (store === null) store = createGameStore()
  if (socket === null) {
    socket = connectMpSocket({
      url: WS_URL,
      token: getVpnToken(),
      onExpired: () => uni.reLaunch({ url: '/pages/login/login' }),
    })
    socket.onMessage(store.apply) // 全生命周期唯一一份订阅
  }
  return { store, socket }
}

/** 退出登录：断 socket、清 token，下个页面 ensureSession 会全新重建。 */
export function destroySession(): void {
  socket?.close()
  socket = null
  store = null
  delItem(VPN_TOKEN_KEY)
}
