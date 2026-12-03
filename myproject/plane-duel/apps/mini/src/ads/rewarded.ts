/**
 * 小程序广告腿（§廿二.4，Task 22）：流量主"弱信任"两段式。
 *
 *   ① ad.start {adRef} → 服务端回 ad.challenge {challenge, expiresInMs}（不占日额度）
 *   ② 播完（close.isEnded）→ coin.adReward {challenge}；服务端校验 challenge
 *      + 弱间隔（AD_TOO_FAST）+ 日额度（QUOTA_EXCEEDED → AD_LIMIT）。
 *
 * adRef 客户端自造，只随广告 SDK 对账用（GameHub 注释），服务端不判定。
 * 未看完不发 reward——challenge 留着自然过期。错误文案走服务端 message 的 err.<code> key
 * （经 store error 路径显示）；本地 toast 也只传词条 key，由调用方 t() 渲染（i18n 2026-12-04）。
 *
 * wx 广告 API 用注入依赖（fake wx 单测）；真机上 adUnitId 未开通时
 * load 失败走降级提示，不阻塞游戏。
 */

export type WxAdLike = {
  load(): Promise<unknown>
  show(): Promise<unknown>
  onClose(cb: (res: { isEnded: boolean }) => void): void
  offClose(cb: (res: { isEnded: boolean }) => void): void
}

export type RewardDeps = {
  createAd: () => WxAdLike
  sendCmd: (cmd: string, data: Record<string, unknown>) => void
  /** 订阅一次性 ad.challenge；返回退订 */
  onChallenge: (cb: (challenge: string) => void) => () => void
  toast: (msgKey: string) => void
  /** challenge 等待上限（服务端 TTL 60s，这里更短——用户等不了） */
  challengeTimeoutMs?: number
  setTimeoutImpl?: (fn: () => void, ms: number) => () => void
}
export type RewardOutcome = 'rewarded' | 'not-ended' | 'no-challenge' | 'ad-error'

let adRefSeq = 0
function makeAdRef(nowMs: number): string {
  adRefSeq += 1
  return `mini-${nowMs.toString(36)}-${adRefSeq.toString(36)}`
}

/**
 * 一次完整的看广告流程。调用点（coins 页）在用户点按钮的手势里同步触到 show()
 * 之前的 prepare；show 由广告 SDK 自己管理层级。
 */
export function watchRewarded(deps: RewardDeps, nowMs: number): Promise<RewardOutcome> {
  const timeoutMs = deps.challengeTimeoutMs ?? 5000
  const later = deps.setTimeoutImpl ?? ((fn, ms) => {
    const id = setTimeout(fn, ms)
    return () => clearTimeout(id)
  })
  return new Promise<RewardOutcome>((resolve) => {
    let done = false
    let unsub: (() => void) | null = null
    let challenge: string | null = null

    const finish = (o: RewardOutcome): void => {
      if (done) return
      done = true
      unsub?.()
      resolve(o)
    }

    unsub = deps.onChallenge((c) => {
      challenge = c
      cancelTimeout()
      void play()
    })

    const cancelTimeout = later(() => {
      if (!done) {
        deps.toast('ad.timeout')
        finish('no-challenge')
      }
    }, timeoutMs)

    deps.sendCmd('ad.start', { adRef: makeAdRef(nowMs) })

    async function play(): Promise<void> {
      if (done) return
      const ad = deps.createAd()
      let settled = false
      const onClose = (res: { isEnded: boolean }): void => {
        if (settled) return
        settled = true
        ad.offClose(onClose)
        if (res.isEnded && challenge !== null) {
          // 服务端弱间隔/日额度错误经 error 事件进 store，页面 toast 显示
          deps.sendCmd('coin.adReward', { challenge })
          finish('rewarded')
        } else {
          deps.toast('ad.watchFull')
          finish('not-ended')
        }
      }
      ad.onClose(onClose)
      try {
        await ad.load()
        // load 后 show 必须仍在用户手势链路里：本函数在按钮 tap 的同一事件循环内被调用
        await ad.show()
      } catch {
        if (!settled) {
          ad.offClose(onClose)
          deps.toast('ad.loadFail')
          finish('ad-error')
        }
      }
    }
  })
}

// ============================================================ 插屏（result→大厅）

/**
 * 插屏只在"结算 → 返回大厅"触发（§廿二.4：不打断对局），本地频控
 * ≥3 局 && 距上次 ≥5 分钟；计数存 uni storage。服务端不参与（插屏无金币）。
 */
export const INTERSTITIAL_KEY = 'plane-duel:interstitial'
export type InterstitialStat = { games: number; lastShownAtMs: number }

export function bumpGames(s: InterstitialStat | null): InterstitialStat {
  return { games: (s?.games ?? 0) + 1, lastShownAtMs: s?.lastShownAtMs ?? 0 }
}

export function interstitialDue(s: InterstitialStat | null, nowMs: number, minGames = 3, minGapMs = 5 * 60_000): boolean {
  if (s === null || s.games < minGames) return false
  return nowMs - s.lastShownAtMs >= minGapMs
}

/** 展示插屏（result→大厅出口专用）。失败静默：插屏只是节奏，不是功能。 */
export function showInterstitial(adUnitId: string): void {
  try {
    const g = globalThis as unknown as {
      wx?: { createInterstitialAd?: (o: { adUnitId: string }) => { show(): Promise<unknown> } }
    }
    const factory = g.wx?.createInterstitialAd
    if (!factory) return
    factory({ adUnitId }).show().catch(() => {
      /* 未开通/频次受限：静默 */
    })
  } catch {
    /* 老基础库没有 createInterstitialAd：静默 */
  }
}
