/**
 * 场地目录 → 门票档显示模型（ops plan Task 10，Review Focus #5）。
 *
 * Zone 的门票三档原来直接读 TICKETS 打包常量；现在 venues 载入后用行值，
 * 拉不到（旧 jar 404 / UNSUPPORTED / 网络错）时 venues=null → 逐值回退 TICKETS，
 * 渲染与改动前完全一致。venues 已载入但某 (capacity,ticket) 没有启用行 =
 * 该场地被运营停用 → null，档位禁用。
 */
import { TICKETS, type TicketId, type VenueView } from '@plane-duel/shared'

export type TicketPrice = { fee: number; reward: number }

export function venueFee(
  venues: readonly VenueView[] | null,
  capacity: number,
  ticket: TicketId,
): TicketPrice | null {
  if (venues === null) return { fee: TICKETS[ticket].fee, reward: TICKETS[ticket].reward }
  const row = venues.find((v) => v.capacity === capacity && v.ticket === ticket)
  return row ? { fee: row.fee, reward: row.reward } : null
}
