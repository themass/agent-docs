/**
 * Ad unit registry: the five display units created in the AdSense console on
 * 2026-11-29 (display_1..display_5, responsive in-page display), one key per
 * placement. A unit id reused across keys would blend their reporting, so the
 * registry is the single place the ids live and tests/ads-placement.test.ts
 * pins them.
 *
 * `adSlotForPath` is the whitelist of pages that may carry an ad: public SEO
 * surfaces only. Everything inside the product — mock interviews, reports,
 * resumes, settings, billing — is deliberately absent, because those pages show
 * the user's private data and an ad beside it costs trust (and brushes Google's
 * own ads-near-content rules). `/not-found` carries its unit through the
 * component directly; it is a status page, not a path that resolves here.
 */
export const AD_SLOT_IDS = {
  /** `/resume-template`, `/resume-format`: below the page header. */
  toolTop: "1848837390",
  /** Same two pages: end of the body, before the closing CTA card. */
  toolBottom: "9535755725",
  /** `/guides` and every `/guides/<slug>` article: end of the body. */
  guideBottom: "4741052057",
  /** `/` and `/about`: below the hero. */
  landing: "5750881396",
  /** 404 page. */
  notFound: "8194753893",
  /** In-feed unit inside the agent conversations (free accounts only). */
  chatFeed: "8066440588",
} as const;

/** Format key for the in-feed unit, straight from the console snippet; fluid layout
 *  is what makes the ad match the message list instead of a fixed rectangle. */
export const AD_FEED_LAYOUT_KEY = "-gw-3+1f-3d+2z";

export type AdPlacement = keyof typeof AD_SLOT_IDS;

const EXACT: Record<string, AdPlacement> = {
  "/": "landing",
  "/about": "landing",
  "/resume-template": "toolTop",
  "/resume-format": "toolTop",
  "/guides": "guideBottom",
  // The agent chats carry the in-feed unit (free accounts only, after every second
  // turn — lib/ads/feed.ts). The consent banner follows, because adSurfaceAt does.
  "/resume-agent": "chatFeed",
  "/coach-agent": "chatFeed",
};

/** Which placement a path gets, if any. The single whitelist both slots and the
 * consent banner read: the banner only asks about ad cookies where an ad can appear. */
export function adSurfaceAt(path: string): AdPlacement | null {
  return EXACT[path] ?? (path.startsWith("/guides/") ? "guideBottom" : null);
}

export function adSlotForPath(path: string): string | null {
  const key = adSurfaceAt(path);
  return key ? AD_SLOT_IDS[key] : null;
}
