/**
 * 登录页标题 Text Scramble 的纯逻辑（spec §6.4：逐字解密解码，赛博感）。
 * scrambleFrame(text, t) 对同一 (text, t) 恒等——rAF 重放、单测断言都靠这个确定性。
 * 掩码只取拉丁/数字/符号：中文标题"乱码"期绝不出中文，也绝不混进可读假词。
 * 解锁顺序左→右均分（t 达到第 i 位的时刻即还原），中段帧可见"正在解码"。
 */

export const SCRAMBLE_TOTAL_MS = 900
export const MASK_INTERVAL_MS = 50   // 未定位每 50ms 换一次乱码（帧间抖动）

export const MASK_CHARS = 'ABCDEFGHJKLMNPQRSTUVWXYZ0123456789<>[]{}=+-*/#$%&?!@^~'

export function scrambleFrame(text: string, tMs: number): string {
  const n = text.length
  if (n === 0) return ''
  if (tMs >= SCRAMBLE_TOTAL_MS) return text
  const out: string[] = []
  for (let i = 0; i < n; i++) {
    const resolvedAt = ((i + 1) / n) * SCRAMBLE_TOTAL_MS
    if (tMs >= resolvedAt) {
      out.push(text.charAt(i))
    } else {
      // 位置种子 × 质数 + 时间槽：肉眼随机，函数确定（charAt 恒返 string）
      const slot = Math.floor(tMs / MASK_INTERVAL_MS)
      out.push(MASK_CHARS.charAt((i * 7919 + slot * 31) % MASK_CHARS.length))
    }
  }
  return out.join('')
}
