/**
 * 运营层视图类型与纯展示函数（ops spec §5.1 打卡、§5.2 场地、§5.5 闯关）。
 *
 * 这里只有"服务端下发 → 三端渲染"的词汇表与纯函数；打勾/解锁的判定在服务端
 * （GameCampaignService.unlocked），本文件的 campaignGroups 只做同一口径的展示
 * 重算（严格顺序解锁：highestWon+1 可打），保证三端地图渲染逐位一致。
 */
import { TICKETS, type TicketId } from './coins'

// ---------------------------------------------------------------- 场地（§5.2）

/** GET /venues 的行（enabled，sortOrder 升序；与后端 GameOpsCatalog.Venue 对位） */
export type VenueView = {
  capacity: number
  preset: string
  ticket: string
  label: string
  fee: number
  reward: number
}

/**
 * 关卡目录的打包镜像（V005 种子 20 关逐行对齐：seq/chapter/label）。
 * campaign.state 只回 {seq,won,bestMoves}，章与中文名走这里——三端各持一份
 * 同值常量（Dart 端在 lib/rules/campaign.dart），admin 不改目录（R5：seq 封闭）。
 */
export const CAMPAIGN_LEVELS: readonly CampaignLevelView[] = Array.from({ length: 20 }, (_, i) => ({
  seq: i + 1,
  chapter: Math.floor(i / 5) + 1,
  label: `第 ${i + 1} 关`,
}))

// ---------------------------------------------------------------- 打卡（§5.1）

/** 奖励表：第 7 天封顶，之后回 day1（服务端按 streak 取模，前端只展示下发值） */
export const CHECKIN_REWARDS: readonly number[] = [20, 30, 40, 50, 60, 80, 120]

/** GET /coins 响应里的 checkin 段（服务端权威；nextReward 按 canCheckin 语义为"下一笔"） */
export type CheckinView = { streak: number; canCheckin: boolean; nextReward: number }

/**
 * 大厅打卡条文案（spec §5.1 / plan Task 9 字面量）：
 * 已打卡 → "今日已打卡 · 连击 N 天 · 明日 +R"；
 * 未打卡有连击 → "连击 N 天 · 打卡 +R"；
 * 首日未打卡 → "今日打卡 +R"。
 */
export function checkinBarText(v: CheckinView): string {
  if (!v.canCheckin) return `今日已打卡 · 连击 ${v.streak} 天 · 明日 +${v.nextReward}`
  if (v.streak <= 0) return `今日打卡 +${v.nextReward}`
  return `连击 ${v.streak} 天 · 打卡 +${v.nextReward}`
}

// ---------------------------------------------------------------- 闯关（§5.5）

/** game_campaign_level 行的客户端视图 */
export type CampaignLevelView = { seq: number; chapter: number; label: string }

/** campaign.state evt data 的 levels 元素（{seq,won,bestMoves}） */
export type CampaignStateView = { seq: number; won: boolean; bestMoves: number | null }

export type CampaignLevelState = 'locked' | 'available' | 'cleared'

export type CampaignItem = { level: CampaignLevelView; state: CampaignLevelState }

export type CampaignGroup = { chapter: number; items: CampaignItem[] }

/** store/AppShell 层的闯关缓存（campaign.state evt data 原样） */
export type CampaignSnapshot = { levels: CampaignStateView[]; next: number }

// ---------------------------------------------------------------- 门票显示模型（Task 10/11 共用）

export type TicketPrice = { fee: number; reward: number }

/**
 * Zone 门票三档的取价：venues=null（旧 jar / 拉取失败）逐值回退 TICKETS 打包常量，
 * 渲染与改动前一致；venues 已载入但 (capacity,ticket) 无启用行 = 运营停用 → null（禁用）。
 */
export function venueFee(
  venues: readonly VenueView[] | null,
  capacity: number,
  ticket: TicketId,
): TicketPrice | null {
  if (venues === null) return { fee: TICKETS[ticket].fee, reward: TICKETS[ticket].reward }
  const row = venues.find((v) => v.capacity === capacity && v.ticket === ticket)
  return row ? { fee: row.fee, reward: row.reward } : null
}

/**
 * 关卡地图分组：章按关卡列表的首现顺序成组；三态判定与服务端严格解锁同口径——
 * won → cleared；seq == 最高通关+1 → available（输过也算，不惩罚可重打）；其余 locked。
 */
export function campaignGroups(levels: readonly CampaignLevelView[], states: readonly CampaignStateView[]): CampaignGroup[] {
  const wonSeq = new Set(states.filter((s) => s.won).map((s) => s.seq))
  let highestWon = 0
  for (const s of states) if (s.won && s.seq > highestWon) highestWon = s.seq
  const groups: CampaignGroup[] = []
  for (const level of levels) {
    const state: CampaignLevelState = wonSeq.has(level.seq)
      ? 'cleared'
      : level.seq === highestWon + 1
        ? 'available'
        : 'locked'
    const last = groups[groups.length - 1]
    if (last && last.chapter === level.chapter) last.items.push({ level, state })
    else groups.push({ chapter: level.chapter, items: [{ level, state }] })
  }
  return groups
}
