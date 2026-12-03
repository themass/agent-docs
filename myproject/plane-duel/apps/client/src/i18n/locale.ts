/**
 * H5 语言层：响应式 locale + t()。
 *
 * 选择持久化在 localStorage（plane-duel:locale）；没有则按浏览器语言归一
 * （normalizeLocale：ja/ko/en 前缀命中，其余回 zh）。切换即时生效——
 * locale 是 ref，模板里 t('…') 都是 computed 依赖，不用刷新。
 *
 * state.error 存的是 **key**（err.XXX / room.kicked / lobby.roomCodeRule …），
 * 渲染层用 t() 翻译；这样 socket/store 与语言解耦，服务端换语言下发也不受影响。
 */
import { ref } from 'vue'
import { DICTS, LOCALES, LOCALE_LABELS, normalizeLocale, type Locale } from '@plane-duel/shared'

export const LOCALE_KEY = 'plane-duel:locale'

function initialLocale(): Locale {
  try {
    const stored = localStorage.getItem(LOCALE_KEY)
    if (stored) return normalizeLocale(stored)
    return normalizeLocale(navigator.language)
  } catch {
    return 'zh'
  }
}

export const locale = ref<Locale>(initialLocale())

export function setLocale(loc: Locale): void {
  locale.value = loc
  try {
    localStorage.setItem(LOCALE_KEY, loc)
  } catch {
    // 无痕模式写不进就算了，会话内生效
  }
}

/** zh→en→ja→ko→zh 循环（语言按钮用）：推进并持久化。 */
export function nextLocale(): Locale {
  const i = LOCALES.indexOf(locale.value)
  const next = LOCALES[(i + 1) % LOCALES.length] ?? 'zh'
  setLocale(next)
  return next
}

export function t(key: string, params?: Record<string, string | number>): string {
  const raw = (DICTS[locale.value][key] ?? DICTS.zh[key])
  if (raw === undefined) return key
  if (!params) return raw
  return raw.replace(/\{(\w+)\}/g, (m, name: string) => (name in params ? String(params[name]) : m))
}

export { LOCALES, LOCALE_LABELS }
