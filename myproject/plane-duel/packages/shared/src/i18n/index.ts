// i18n 门面：三端统一从这里取。DICTS 按语言给全量公共词表（错误/段位/预设/金币原因 +
// 各端界面文案）；端侧再叠加自己的命名空间。key 对账在 test/i18n.test.ts 兜底。
export * from './core'
export * from './legacy'
export { ZH } from './dicts/zh'
export { EN } from './dicts/en'
export { JA } from './dicts/ja'
export { KO } from './dicts/ko'

import type { Dict, Locale } from './core'
import { ZH } from './dicts/zh'
import { EN } from './dicts/en'
import { JA } from './dicts/ja'
import { KO } from './dicts/ko'

/** 公共词表全集（zh 权威；zh 也含全部界面文案 key，其它语言逐一对账）。 */
export const DICTS: Readonly<Record<Locale, Dict>> = { zh: ZH, en: EN, ja: JA, ko: KO }
