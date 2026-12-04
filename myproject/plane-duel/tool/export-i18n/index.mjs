/**
 * i18n 词表导出（2026-12-04，Flutter 端防漂移的单点）。
 *
 * 词表唯一真相是 packages/shared/src/i18n/dicts/*（zh 权威，en/ja/ko 键对账由
 * packages/shared/test/i18n.test.ts 兜底）。本脚本把它导出两份：
 *   1. tool/cases/i18n.json —— 四语言全量键值（Dart 对表测试读它）；
 *   2. apps/mobile/lib/i18n/strings.dart —— 生成物，Flutter 运行时直接查表
 *      （与 rules.json→rules_parity_test 同一 CI 红模式：手改/漏跑导出，测试红）。
 *
 * 运行：pnpm i18n（tsx 直跑；共享包没在根 workspace 链接，走相对路径导入）。
 */
import { mkdirSync, writeFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { DICTS, SERVER_LOGIN_ERROR_KEYS } from '../../packages/shared/src/i18n/index.ts'

const locales = ['zh', 'en', 'ja', 'ko']

// —— 导出前再断一次键对账（i18n.test.ts 之外的第二道闸；导出脚本自己也要守门）
const zhKeys = Object.keys(DICTS.zh).sort()
for (const loc of locales) {
  const keys = Object.keys(DICTS[loc]).sort()
  if (JSON.stringify(keys) !== JSON.stringify(zhKeys))
    throw new Error(`词表 ${loc} 与 zh 键不一致（先跑 pnpm --filter @plane-duel/shared test 看差异）`)
}

const here = dirname(fileURLToPath(import.meta.url))
const casesDir = resolve(here, '../cases')
mkdirSync(casesDir, { recursive: true })
const json = { locales: Object.fromEntries(locales.map((l) => [l, DICTS[l]])), serverLoginErrors: SERVER_LOGIN_ERROR_KEYS }
writeFileSync(`${casesDir}/i18n.json`, JSON.stringify(json, null, 1) + '\n')

// —— Dart 生成物
const dartEsc = (s) => `'${s.replace(/\\/g, '\\\\').replace(/'/g, "\\'").replace(/\$/g, '\\$')}'`
const lines = []
lines.push(`/// 生成物，勿手改 —— 由 \`pnpm i18n\`（tool/export-i18n/index.mjs）从`)
lines.push(`/// packages/shared/src/i18n/dicts 导出；对表测试 test/i18n_parity_test.dart`)
lines.push(`/// 读 tool/cases/i18n.json 校验本文件，两端漂移 CI 红。`)
lines.push(`library;`)
lines.push(``)
lines.push(`/// 四语言全量词表（zh 权威；key → 文案，{x} 插值占位）。`)
lines.push(`const Map<String, Map<String, String>> kDicts = {`)
for (const loc of locales) {
  lines.push(`  '${loc}': {`)
  for (const k of zhKeys) lines.push(`    ${dartEsc(k)}: ${dartEsc(DICTS[loc][k])},`)
  lines.push(`  },`)
}
lines.push(`};`)
lines.push(``)
lines.push(`/// 服务端 HTTP 登录接口固定中文文案 → 词条 key（与 shared i18n/legacy.ts 对表）。`)
lines.push(`const Map<String, String> kServerLoginErrors = {`)
for (const [k, v] of Object.entries(SERVER_LOGIN_ERROR_KEYS)) lines.push(`  ${dartEsc(k)}: ${dartEsc(v)},`)
lines.push(`};`)
lines.push('')
const dartPath = resolve(here, '../../apps/mobile/lib/i18n/strings.dart')
mkdirSync(dirname(dartPath), { recursive: true })
writeFileSync(dartPath, lines.join('\n'))
console.log(`i18n: ${zhKeys.length} keys × ${locales.length} → tool/cases/i18n.json + apps/mobile/lib/i18n/strings.dart`)
