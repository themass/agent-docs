import { useLocale } from "next-intl";

import { AD_FEED_LAYOUT_KEY, AD_SLOT_IDS, type AdPlacement } from "@/lib/ads/slots";
import { ADSENSE_CLIENT } from "@/lib/legal";

import { AdSlotClient } from "./AdSlotClient";

/**
 * One display ad unit at a placement that the whitelist (lib/ads/slots.ts) allows.
 *
 * With no publisher id configured (`NEXT_PUBLIC_ADSENSE_CLIENT` empty — the
 * default), nothing renders at all: no `<ins>`, no request, nothing the privacy
 * policy has to explain. Same switch pattern as AnalyticsScript.
 *
 * Per ADR-013, current AdSense display units were created for Chinese pages, so
 * non-zh-CN locales render no ad unit.
 *
 * The 90px floor on the client unit is only a minimum so an empty slot does not
 * collapse the page; Google's responsive format picks the real height.
 */
export function AdSlot({ placement }: { placement: AdPlacement }) {
  const locale = useLocale();
  if (!ADSENSE_CLIENT || locale !== "zh-CN") return null;
  if (placement === "chatFeed") {
    // In-feed: fluid so the unit matches the message list's width and rhythm.
    return (
      <AdSlotClient
        slot={AD_SLOT_IDS.chatFeed}
        format="fluid"
        layoutKey={AD_FEED_LAYOUT_KEY}
        minHeight="0"
      />
    );
  }
  return <AdSlotClient slot={AD_SLOT_IDS[placement]} />;
}
