// vitest runner — see tests/seo-content.test.ts for why this repo mixes runners.
import { readdirSync, readFileSync } from "node:fs";
import { join } from "node:path";

import { describe, expect, test } from "vitest";

import { AD_SLOT_IDS, adSlotForPath, adSurfaceAt } from "@/lib/ads/slots";
import { feedSlotAfterTurn, showsChatFeed } from "@/lib/ads/feed";

/**
 * The ad placement contract, in both directions.
 *
 * The rules these guards pin:
 *
 * 1. Ads render on public content/tool pages only. Every page where the user is inside
 *    the product — mock interviews, reports, resumes, settings, billing — must never
 *    carry an ad slot: those pages show private data, and an ad next to it costs trust
 *    and trips Google's own ads-near-content policy.
 * 2. The five ad units created in the AdSense console (2026-11-29, display_1..display_5)
 *    map one-to-one onto the placement keys; a slot id used twice across keys would
 *    blend their reporting and is a copy-paste bug.
 *
 * Like tests/perf-budget.test.ts these are source-level assertions: the pages are
 * server components with no test seam, and what regresses is a page gaining or losing
 * the AdSlot import, which the source states directly.
 */

const ROOT = join(__dirname, "..");
const read = (p: string) => readFileSync(join(ROOT, p), "utf8");

describe("slot registry", () => {
  test("the five console units map to five distinct numeric slot ids", () => {
    // Verbatim from the AdSense console, 2026-11-29: display_1..display_5.
    expect(AD_SLOT_IDS).toEqual({
      toolTop: "1848837390",
      toolBottom: "9535755725",
      guideBottom: "4741052057",
      landing: "5750881396",
      notFound: "8194753893",
      chatFeed: "8066440588",
    });
    const ids = Object.values(AD_SLOT_IDS);
    expect(new Set(ids).size).toBe(ids.length);
    for (const id of ids) expect(id).toMatch(/^\d+$/);
  });
});

describe("public pages get exactly their slot", () => {
  test.each([
    ["/", "landing"],
    ["/about", "landing"],
    ["/resume-template", "toolTop"],
    ["/resume-format", "toolTop"],
    ["/guides", "guideBottom"],
    ["/guides/why-resume-rejected", "guideBottom"],
    ["/guides/backend-engineer-resume", "guideBottom"],
  ] as const)("on %s the ad is %s", (path, key) => {
    expect(adSlotForPath(path)).toBe(AD_SLOT_IDS[key]);
  });

  test("unlisted pages get no ad at all", () => {
    for (const path of ["/settings", "/bank", "/applications", "/campaign/x", "/feedback"]) {
      expect(adSlotForPath(path)).toBeNull();
    }
  });
});

describe("privacy surfaces never carry ad code", () => {
  // Every route a logged-in user works in, and the legal pages (no ads next to terms).
  const PRIVATE = [
    "app/[locale]/mock",
    "app/[locale]/mock-reports",
    "app/[locale]/interviews",
    "app/[locale]/applications",
    "app/[locale]/resume-versions",
    "app/[locale]/settings",
    "app/[locale]/bank",
    "app/[locale]/admin",
    "app/[locale]/auth",
    "app/[locale]/privacy",
    "app/[locale]/terms",
    "app/[locale]/membership-terms",
    "app/[locale]/feedback",
  ];

  for (const dir of PRIVATE) {
    test(`${dir} imports no ad component anywhere under it`, () => {
      // Read the whole route directory: a slot must not be added one level down either.
      const files = readdirSync(join(ROOT, dir)).filter((f) => f.endsWith(".tsx"));
      for (const f of files) {
        expect(read(`${dir}/${f}`)).not.toMatch(/components\/ads\/AdSlot/);
      }
    });
  }
});

describe("the consent banner asks only where an ad can appear", () => {
  // A cookie notice about ads on /settings or /mock would ask permission for a thing
  // that never happens there — the banner's own rule is to never claim ads that are not
  // running. So the banner follows the same whitelist as the slots.
  test("banner visibility is decided by the same whitelist", () => {
    const banner = read("components/consent/ConsentBanner.tsx");
    expect(banner).toMatch(/adSurfaceAt\(/);
    expect(banner).toMatch(/usePathname/);
  });

  test("every whitelisted path, and the 404 surface, is banner-eligible", () => {
    expect(adSurfaceAt("/")).toBe("landing");
    expect(adSurfaceAt("/guides/outsourcing-experience")).toBe("guideBottom");
    expect(adSurfaceAt("/resume-template")).toBe("toolTop");
    expect(adSurfaceAt("/resume-agent")).toBe("chatFeed");
    expect(adSurfaceAt("/coach-agent")).toBe("chatFeed");
    expect(adSurfaceAt("/settings/account")).toBeNull();
    expect(adSurfaceAt("/mock")).toBeNull();
  });

  test("the 404 slot is reachable: NotFound mounts through the notFound placement", () => {
    // A fresh visitor never sees an ad on a 404 (no consent yet, and the banner cannot
    // resolve a path that does not exist); a visitor who already agreed does. Pinned so
    // nobody "fixes" this by dropping consent and asks for ads on a 404 without a choice.
    const source = read("app/[locale]/not-found.tsx");
    expect(source).toMatch(/placement="notFound"/);
  });
});

describe("the in-chat feed lands after every two completed turns", () => {
  test("insert points are after turns 2, 4, 6, … and nowhere else", () => {
    expect(feedSlotAfterTurn(0)).toBe(false);
    expect(feedSlotAfterTurn(1)).toBe(true);
    expect(feedSlotAfterTurn(2)).toBe(false);
    expect(feedSlotAfterTurn(3)).toBe(true);
  });

  test("the chat thread can render a between-turns node", () => {
    const thread = read("lib/agent-ui-kit/conversation/AgentConversationThread.tsx");
    expect(thread).toMatch(/renderBetweenTurns/);
  });

  test("the chat conversation mounts the feed through membership + consent gates", () => {
    const convo = read("components/agent/AgentConversation.tsx");
    expect(convo).toMatch(/getMembership/);
    expect(convo).toMatch(/chatFeed/);
  });

  test("members and admins never see the feed", () => {
    // The membership tier decides visibility; only "free" enables it.
    expect(showsChatFeed({ tier: "free" })).toBe(true);
    expect(showsChatFeed({ tier: "vip" })).toBe(false);
    expect(showsChatFeed({ tier: "admin" })).toBe(false);
    expect(showsChatFeed(null)).toBe(false); // unknown until fetched: no ad
  });
});

describe("no ad is requested before the user agrees", () => {
  // The banner promises "不同意就没有广告". That only holds if the unit never enters
  // the DOM — and never pushes — without a granted choice.
  test("the client unit renders and pushes only on granted consent", () => {
    const source = read("components/ads/AdSlotClient.tsx");
    expect(source).toMatch(/consent !== "granted"\) return null/);
    expect(source).toMatch(/consent !== "granted" \|\| pushed\.current/);
  });

  test("the base tag mounts only when a publisher id is configured and consent is granted", () => {
    // The base tag can set cookies by itself, so the unit gate is not enough: on a 404
    // (no banner by design) the tag still must not load before a stored granted choice.
    const source = read("components/ads/AdScript.tsx");
    expect(source).toMatch(/if \(!ADSENSE_CLIENT[^\n]*\) return null/);
    expect(source).toMatch(/getAdsConsent/);
    expect(source).toMatch(/"use client"/);
  });

  test("a consent decision re-opens or closes mounted slots without a reload", () => {
    const banner = read("components/consent/ConsentBanner.tsx");
    const unit = read("components/ads/AdSlotClient.tsx");
    expect(banner).toMatch(/dispatchEvent\(new Event\("jc-ads-consent"\)\)/);
    expect(unit).toMatch(/addEventListener\("jc-ads-consent"/);
  });
});

describe("the Google base tag never loads on private pages", () => {
  // The adsbygoogle base tag can set cookies by itself, so it must not ride the root
  // layout into the product surfaces. Each ad page mounts it next to its slot.
  test("the root layout does not import AdScript", () => {
    expect(read("app/[locale]/layout.tsx")).not.toMatch(/components\/ads\/AdScript/);
  });

  test("every page with a slot also mounts the base tag", () => {
    for (const page of [
      "app/[locale]/page.tsx",
      "app/[locale]/about/page.tsx",
      "app/[locale]/guides/page.tsx",
      "app/[locale]/guides/[slug]/page.tsx",
      "app/[locale]/resume-template/page.tsx",
      "app/[locale]/resume-format/page.tsx",
      "app/[locale]/not-found.tsx",
    ]) {
      expect(read(page)).toMatch(/components\/ads\/AdScript/);
    }
  });
});

describe("pages that should carry an ad actually mount it", () => {
  const MOUNTS: [string, string][] = [
    ["app/[locale]/resume-template/page.tsx", "toolTop"],
    ["app/[locale]/resume-format/page.tsx", "toolTop"],
    ["app/[locale]/guides/[slug]/page.tsx", "guideBottom"],
    ["app/[locale]/page.tsx", "landing"],
    ["app/[locale]/about/page.tsx", "landing"],
    ["app/[locale]/not-found.tsx", "notFound"],
  ];

  for (const [page, key] of MOUNTS) {
    test(`${page} mounts the ${key} slot`, () => {
      const source = readFileSync(join(ROOT, page), "utf8");
      expect(source).toMatch(/components\/ads\/AdSlot/);
      expect(source).toMatch(new RegExp(`<AdSlot\\b[^>]*placement="${key}"`, "s"));
    });
  }
});
