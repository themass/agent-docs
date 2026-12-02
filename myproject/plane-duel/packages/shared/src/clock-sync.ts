/**
 * 服务器时钟校准（perf spec §C）：倒计时读的是服务端**绝对** deadlineAt，
 * 设备时钟一偏，倒计时就跟着偏。做法：任何带 serverNowMs 的事件到达时记一条
 * 样本（serverNowMs - localNow），offset 取最近 5 个样本的中位数——网络抖动和
 * 单条坏样本都压得住；无样本时 offset=0（旧 jar 不发该字段 → 行为与旧版一致）。
 */

const MAX_SAMPLES = 5

export class ClockSync {
  private samples: number[] = []

  /** 记录一条 服务器时刻/本地时刻 配对（毫秒）。 */
  observe(serverNowMs: number, localNow: number): void {
    this.samples.push(serverNowMs - localNow)
    if (this.samples.length > MAX_SAMPLES) this.samples.shift()
  }

  /** 最近样本的中位偏移；无样本为 0。 */
  offset(): number {
    const n = this.samples.length
    if (n === 0) return 0
    const sorted = [...this.samples].sort((a, b) => a - b)
    const mid = n >> 1
    const lo = sorted[n % 2 === 1 ? mid : mid - 1]!
    const hi = sorted[mid]!
    return n % 2 === 1 ? lo : (lo + hi) / 2
  }

  /** 把本地时刻换算成服务器时刻。 */
  now(localNow: number): number {
    return localNow + this.offset()
  }
}

/** 全局单例：socket 层喂样本，倒计时/时限展示读它。重连不清空（服务器时间不变）。 */
export const serverClock = new ClockSync()
