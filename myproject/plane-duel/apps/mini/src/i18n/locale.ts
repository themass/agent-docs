/**
 * 小程序语言层：响应式 locale + t()（与 apps/client/src/i18n/locale.ts 同口径）。
 *
 * 差异只在持久化与设备语言来源：
 *  - 持久化走 uni storage（storage-mp 包装，键 plane-duel:locale）；
 *  - 设备语言取 uni.getSystemInfoSync().language（'zh_CN'/'en'/'ja_JP'/'ko_KR'），
 *    normalizeLocale 前缀命中，其余回 zh。
 *
 * state.error 存的是 **key**（err.XXX / room.kicked / lobby.roomCodeRule …），
 * 渲染层用 t() 翻译；socket/store 与语言解耦。
 */
import { ref } from 'vue'
import { DICTS, LOCALES, normalizeLocale, type Locale } from '@plane-duel/shared'
import { getItem, setItem } from '../net/storage-mp'

export const LOCALE_KEY = 'plane-duel:locale'

function deviceLocale(): Locale {
  try {
    const info = uni.getSystemInfoSync() as { language?: string }
    return normalizeLocale(info.language ?? '')
  } catch {
    return 'zh'
  }
}

function initialLocale(): Locale {
  const stored = getItem(LOCALE_KEY)
  return stored ? normalizeLocale(stored) : deviceLocale()
}

export const locale = ref<Locale>(initialLocale())

export function setLocale(loc: Locale): void {
  locale.value = loc
  setItem(LOCALE_KEY, loc)
}

/** zh→en→ja→ko→zh 循环（语言按钮用）：推进并持久化。 */
export function nextLocale(): Locale {
  const i = LOCALES.indexOf(locale.value)
  const next = LOCALES[(i + 1) % LOCALES.length] ?? 'zh'
  setLocale(next)
  return next
}

export function t(key: string, params?: Record<string, string | number>): string {
  const raw = DICTS[locale.value][key] ?? DICTS.zh[key]
  if (raw === undefined) return key
  if (!params) return raw
  return raw.replace(/\{(\w+)\}/g, (m, name: string) => (name in params ? String(params[name]) : m))
}

export { LOCALES }
