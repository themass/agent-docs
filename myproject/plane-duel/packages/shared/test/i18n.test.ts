// i18n 词表对账（CI 兜底）：
// 1) en/ja/ko 的 key 集必须与 zh 完全一致（缺 key=该语言漏翻译；多 key=死词条）
// 2) 插值占位 {x} 各语言必须一致（漏占位会把参数吞掉）
// 3) core：locale 归一、fallback 链、插值行为
import { describe, expect, it } from 'vitest'
import { DICTS, LOCALES, LOCALE_LABELS, interpolate, normalizeLocale, translate, mergeDicts } from '../src'

const zhKeys = Object.keys(DICTS.zh).sort()

describe('词表对账', () => {
  for (const loc of LOCALES) {
    it(`${loc}：key 集与 zh 完全一致`, () => {
      const keys = Object.keys(DICTS[loc]).sort()
      const missing = zhKeys.filter(k => !keys.includes(k))
      const extra = keys.filter(k => !zhKeys.includes(k))
      expect(missing, `缺 key: ${missing.join(', ')}`).toEqual([])
      expect(extra, `多 key: ${extra.join(', ')}`).toEqual([])
    })

    it(`${loc}：插值占位与 zh 一致`, () => {
      for (const k of zhKeys) {
        const want = [...((DICTS.zh[k] ?? '').match(/\{\w+\}/g) ?? [])].sort().join(',')
        const got = [...((DICTS[loc][k] ?? '').match(/\{\w+\}/g) ?? [])].sort().join(',')
        expect(got, `${loc} 词条 ${k} 占位应为 ${want}`).toBe(want)
      }
    })

    it(`${loc}：无空词条`, () => {
      for (const k of zhKeys) expect(DICTS[loc][k]?.length ?? 0, `空词条 ${k}`).toBeGreaterThan(0)
    })
  }

  it('zh 错误码词条覆盖协议词表关键码', () => {
    for (const code of ['REPEAT_SHOT', 'ROOM_NOT_FOUND', 'NOT_YOUR_TURN', 'CAMPAIGN_LOCKED', 'BALANCE_LOW', 'AD_TOO_FAST']) {
      expect(DICTS.zh[`err.${code}`], `缺 err.${code}`).toBeTruthy()
    }
  })
})

describe('core 行为', () => {
  it('normalizeLocale：常见 tag 归类，未知回 zh', () => {
    expect(normalizeLocale('en-US')).toBe('en')
    expect(normalizeLocale('ja-JP')).toBe('ja')
    expect(normalizeLocale('ko-KR')).toBe('ko')
    expect(normalizeLocale('zh-CN')).toBe('zh')
    expect(normalizeLocale('fr')).toBe('zh')
    expect(normalizeLocale(undefined)).toBe('zh')
  })

  it('translate：目标语言命中；缺 key 回退表；再缺回 key', () => {
    expect(translate(DICTS.en, DICTS.zh, 'lobby.heroCta')).toBe('Start Duel')
    expect(translate(DICTS.en, DICTS.zh, 'lobby.zone2')).toBe('2-Player Duel')
    expect(translate({}, DICTS.zh, 'lobby.heroCta')).toBe('开始对决')
    expect(translate({}, {}, 'lobby.heroCta')).toBe('lobby.heroCta')
  })

  it('interpolate：只替换已知占位，未知原样保留', () => {
    expect(interpolate('金币 {sign}{delta}', { sign: '+', delta: 15 })).toBe('金币 +15')
    expect(interpolate('重新发送（{countdown}）', { countdown: '59' })).toBe('重新发送（59）')
    expect(interpolate('缺 {x} 有 {y}', { y: 1 })).toBe('缺 {x} 有 1')
  })

  it('mergeDicts：后写覆盖先写', () => {
    const m = mergeDicts({ a: '1', b: '2' }, { b: '3' })
    expect(m).toEqual({ a: '1', b: '3' })
  })

  it('LOCALE_LABELS 母语自称齐全', () => {
    for (const loc of LOCALES) expect(LOCALE_LABELS[loc]).toBeTruthy()
  })
})
