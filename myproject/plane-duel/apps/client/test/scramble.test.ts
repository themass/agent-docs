import { describe, expect, it } from 'vitest'
import { MASK_CHARS, SCRAMBLE_TOTAL_MS, scrambleFrame } from '../src/components/scramble'

/**
 * 登录页标题 Text Scramble（spec §6.4：逐字解密解码动画）。
 * scrambleFrame 是纯函数（无随机态、无 DOM），这里钉三件事：
 * 起始帧全掩码、末帧还原原文、掩码字符集不含中文（乱码只来自拉丁/假名/符号）。
 */
describe('scrambleFrame', () => {
  it('t=0 时逐字符掩码（长度一致、无任何中文/原字符）', () => {
    const f = scrambleFrame('飞机对决', 0)
    expect([...f]).toHaveLength(4)
    expect(f).not.toContain('飞')
    for (const ch of f) expect(ch).not.toMatch(/[㐀-鿿぀-ヿ]/)
    for (const ch of f) expect(MASK_CHARS).toContain(ch)
  })

  it('t≥时长时逐字还原为原文', () => {
    expect(scrambleFrame('飞机对决', SCRAMBLE_TOTAL_MS)).toBe('飞机对决')
    expect(scrambleFrame('飞机对决', SCRAMBLE_TOTAL_MS + 5000)).toBe('飞机对决')
  })

  it('掩码字符集本身不含中文', () => {
    for (const ch of MASK_CHARS) expect(ch).not.toMatch(/[㐀-鿿]/)
  })

  it('同一 (text,t) 帧确定（动画可重放、测试可断言）', () => {
    expect(scrambleFrame('飞机对决', 350)).toBe(scrambleFrame('飞机对决', 350))
  })

  it('中段帧：左先右后解锁（同一帧里已解锁位=原文）', () => {
    const half = scrambleFrame('飞机对决', SCRAMBLE_TOTAL_MS / 2)
    expect(half.startsWith('飞')).toBe(true)
    // 至少还有未解锁位在掩码
    const resolved = [...half].filter((ch, i) => ch === '飞机对决'[i]).length
    expect(resolved).toBeLessThan(4)
  })

  it('空串安全；纯 ASCII 同样适用（三端复用）', () => {
    expect(scrambleFrame('', 0)).toBe('')
    expect(scrambleFrame('PLANE DUEL', SCRAMBLE_TOTAL_MS)).toBe('PLANE DUEL')
  })
})
