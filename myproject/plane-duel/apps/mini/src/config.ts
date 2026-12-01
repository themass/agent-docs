/**
 * 小程序端连接配置（spec §5.5）。
 *
 * 域名前提：api.sspacee.com / game.sspacee.com 必须先进小程序后台
 * 「request 合法域名 / socket 合法域名」白名单（备案已就绪）。
 * manifest 的 urlCheck:false 只在 dev 生效。
 */

export const API_BASE = 'https://api.sspacee.com/vvv'
export const WS_URL = 'wss://game.sspacee.com/vvv/api/game/ws'

/** 与 H5 同一存储键（storage-mp 包装 uni storage）。 */
export const VPN_TOKEN_KEY = 'plane-duel:vpnToken'
