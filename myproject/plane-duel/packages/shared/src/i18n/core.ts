// i18n 核心：极小 t 引擎（不引第三方库——小程序端不兼容 vue-i18n，且游戏文案无复数需求）。
// 词表约定：zh 为 key 的权威来源（母语原文即源文案）；en/ja/ko 必须与 zh key 完全一致
// （test/i18n.test.ts 逐命名空间对账，CI 兜底）。缺 key 回退 zh，再回退 key 本身——
// 线上永远不会出现空白。插值只做 {name} 占位。

export type Locale = 'zh' | 'en' | 'ja' | 'ko'

/** 支持的语言（zh 恒为默认/回退）。切换器按此顺序展示。 */
export const LOCALES: readonly Locale[] = ['zh', 'en', 'ja', 'ko']

/** 一个命名空间的词表；key 用 `域.名称` 点分（如 'err.REPEAT_SHOT'、'lobby.heroCta'）。 */
export type Dict = Readonly<Record<string, string>>

/** BCP-47 tag → 支持语言；未知一律回 zh（宁中文也不空）。 */
export function normalizeLocale(tag: string | undefined | null): Locale {
  const t = (tag ?? '').toLowerCase()
  if (t.startsWith('ja')) return 'ja'
  if (t.startsWith('ko')) return 'ko'
  if (t.startsWith('en')) return 'en'
  return 'zh'
}

/** 切换器里每种语言的母语自称（不随界面语言变化）。 */
export const LOCALE_LABELS: Readonly<Record<Locale, string>> = {
  zh: '简体中文',
  en: 'English',
  ja: '日本語',
  ko: '한국어',
}

export function interpolate(raw: string, params?: Record<string, string | number>): string {
  if (!params) return raw
  return raw.replace(/\{(\w+)\}/g, (m, k: string) => (k in params ? String(params[k]) : m))
}

/**
 * 合并后的字典查 t；miss 走 fallback（zh 字典），再 miss 回 key 本身。
 * 三端启动时把公共 + 本端命名空间合并成一张扁平表传给这里。
 */
export function translate(
  dict: Dict,
  fallback: Dict,
  key: string,
  params?: Record<string, string | number>,
): string {
  return interpolate(dict[key] ?? fallback[key] ?? key, params)
}

/** 合并多张命名空间表（后写的覆盖先写的）。 */
export function mergeDicts(...dicts: Dict[]): Record<string, string> {
  const out: Record<string, string> = {}
  for (const d of dicts) Object.assign(out, d)
  return out
}
