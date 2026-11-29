import type { MembershipTier } from "@/lib/api/membership";

/**
 * The in-chat feed ad: cadence and visibility, as pure decisions the tests can pin.
 *
 * Cadence: the thread hands us the 0-based index of the turn just rendered; the feed
 * goes after every second completed turn (turns 2, 4, 6, …) — the user asked for
 * 「2 轮对话之后加一条」, and two rounds is enough context for the ad to relate to the
 * conversation without threading ads between every reply.
 *
 * Visibility: free accounts only. A member paying 25 元/30 天 must never see an ad in
 * the product they paid for; that would invert the value of membership. `null` (not
 * fetched yet, or the fetch failed) means no ad — an unknown tier never shows one.
 */
export function feedSlotAfterTurn(turnIndex: number): boolean {
  return (turnIndex + 1) % 2 === 0;
}

export function showsChatFeed(membership: { tier: MembershipTier } | null): boolean {
  return membership?.tier === "free";
}
