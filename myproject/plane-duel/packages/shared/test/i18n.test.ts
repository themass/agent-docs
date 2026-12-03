// i18n 词表对账（CI 兜底）：
// 1) en/ja/ko 的 key 集必须与 zh 完全一致（缺 key=该语言漏翻译；多 key=死词条）
// 2) 插值占位 {x} 各语言必须一致（漏占位会把参数吞掉）
// 3) core：locale 归一、fallback 链、插值行为
import { describe, expect, it } from 'vitest'
import { DICTS, LOCALES, LOCALE_LABELS, interpolate, normalizeLocale, translate, mergeDicts } from '../src'
import { SERVER_LOGIN_ERROR_KEYS, serverLoginErrorKey } from '../src/i18n/legacy'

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

  it('zh 错误码词条覆盖服务端 GameErrorCode 全量（对账 2026-12-04）', () => {
    // 与 testserverV vvv-game/.../protocol/GameErrorCode.java 逐一对应。
    // 加/删码时同步这里——漏一条线上就落 err.generic。
    const SERVER_CODES = [
      'BAD_JSON', 'BAD_SHAPE', 'UNKNOWN_CMD', 'UNSUPPORTED',
      'NOT_AUTHED', 'NOT_IN_ROOM', 'ALREADY_IN_ROOM', 'ROOM_NOT_FOUND', 'ROOM_FULL', 'ROOM_IN_GAME',
      'NOT_HOST', 'NOT_READY', 'STALE_RULES', 'BAD_RULES', 'TARGET_NOT_FOUND', 'TARGET_READY', 'BANNED', 'SESSION_CLOSED',
      'PHASE_LOCKED', 'WRONG_PHASE', 'PAUSED', 'NOT_YOUR_TURN',
      'BAD_MOVE', 'OUT_OF_RANGE', 'REPEAT_SHOT', 'INVALID_PLACEMENT',
      'TICKET_DENIED', 'BALANCE_LOW', 'QUOTA_EXCEEDED', 'NOT_IN_QUEUE',
      'VENUE_CLOSED',
      'ADMIN_DISABLED', 'VENUE_NOT_FOUND', 'PRESET_NOT_FOUND',
      'CAMPAIGN_LOCKED', 'CAMPAIGN_NOT_FOUND',
      'AD_CHALLENGE_INVALID', 'AD_TOO_FAST',
      'RATE_LIMITED', 'INTERNAL',
    ]
    for (const code of SERVER_CODES) {
      expect(DICTS.zh[`err.${code}`], `缺 err.${code}`).toBeTruthy()
    }
    // 词表不许漂移出服务端没有的码。例外（三端都要用的客户端扩展 key）：
    // generic=兜底；QUOTA_EXCEEDED_TICKET/AD=服务端一码两用的上下文细分；
    // NOT_YOUR_TURN_MELEE=混战模式下对 NOT_YOUR_TURN 的替换（协议没有这个码，
    // 但四端共用同一 key 引用，放在这里免得各端重复翻译）。BAD_TOKEN 是 H5
    // 登录层本地 key，由各端自己补，不在词表里。
    const CLIENT_KEYS = ['generic', 'QUOTA_EXCEEDED_TICKET', 'QUOTA_EXCEEDED_AD', 'NOT_YOUR_TURN_MELEE']
    const dictCodes = Object.keys(DICTS.zh).filter(k => k.startsWith('err.')).map(k => k.slice(4))
    const extra = dictCodes.filter(c => !SERVER_CODES.includes(c) && !CLIENT_KEYS.includes(c))
    expect(extra, `词表多出服务端没有的码: ${extra.join(', ')}`).toEqual([])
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

describe('legacy：服务端 HTTP 登录中文 → 词条 key（2026-12-04）', () => {
  it('每条映射的目标 key 都在 zh 词表里', () => {
    for (const [, key] of Object.entries(SERVER_LOGIN_ERROR_KEYS)) {
      expect(DICTS.zh[key], `${key} 缺词条`).toBeDefined()
    }
  })
  it('zh 词表值与服务端原文逐字一致（中文显示不变的红线）', () => {
    for (const [msg, key] of Object.entries(SERVER_LOGIN_ERROR_KEYS)) {
      expect(DICTS.zh[key]).toBe(msg)
    }
  })
  it('未知文案不映射（原样透传交 t()）', () => {
    expect(serverLoginErrorKey('某种没见过的新文案')).toBeUndefined()
  })
})
