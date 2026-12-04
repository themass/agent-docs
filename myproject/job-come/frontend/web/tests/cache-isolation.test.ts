import { describe, expect, test } from "vitest";

import nextConfig, { PUBLIC_SEO_ROUTES } from "../next.config";

/**
 * Shared-cache isolation guard (2026-11-30, raised while planning Cloudflare).
 *
 * Every app route is statically prerendered, so Next emits `Cache-Control:
 * s-maxage=31536000` on it — including `/settings/account`, `/applications`,
 * `/resume-agent`. Today that header is harmless because nothing between the
 * browser and Next caches (nginx has no proxy_cache configured), but `s-maxage`
 * is an explicit license for a *shared* cache. The moment a CDN sits in front of
 * the domain, any user data a future server-render adds to those pages can be
 * stored for a year and handed to the next visitor.
 *
 * The guard is the origin header, not CDN console settings: a CDN misconfiguration
 * must hit a `no-store` from us, not discover the route is private on its own.
 */

const PRIVATE = [
  "/resume-agent",
  "/coach-agent",
  "/apply-agent",
  "/applications",
  "/interviews",
  "/mock",
  "/mock-reports",
  "/resume-versions",
  "/settings",
  "/bank",
  "/admin",
  "/auth",
];

async function headerFor(path: string): Promise<string | undefined> {
  const rules = await nextConfig.headers?.();
  if (!rules) return undefined;
  const flat = rules.flatMap((rule) => (Array.isArray(rule) ? rule : [rule]));
  for (const rule of flat) {
    if (typeof rule.source !== "string") continue;
    const base = rule.source.replace(/\/:path\*$/, "").replace(/\*$/, "");
    if (path === base || path.startsWith(`${base}/`)) {
      const hit = rule.headers?.find((h: { key: string }) => h.key.toLowerCase() === "cache-control");
      if (hit) return hit.value;
    }
  }
  return undefined;
}

describe("private route cache policy", () => {
  test.each(PRIVATE)("the signed-in surface %s is never shared-cacheable", async (path) => {
    const value = await headerFor(path);
    expect(value, `${path} must set Cache-Control before any CDN fronts the domain`).toBeDefined();
    expect(value).toContain("private");
    expect(value).toContain("no-store");
    expect(value ?? "").not.toMatch(/s-maxage/);
  });

  test.each(PRIVATE)(
    "the prefixed locale variant of %s is never shared-cacheable",
    async (path) => {
      for (const locale of ["en", "ja", "de"]) {
        const value = await headerFor(`/${locale}${path}`);
        expect(value, `/${locale}${path} must set Cache-Control`).toBeDefined();
        expect(value).toContain("no-store");
      }
    },
  );

  test("the public SEO pages keep shared caching", async () => {
    for (const path of ["/", "/about", "/resume-template", "/resume-format", "/guides/x"]) {
      const value = await headerFor(path);
      expect(value, `${path} is public; do not force it back to the origin`).toBeUndefined();
    }
  });

  test("the SEO allowlist names exactly the pages ads-placement treats as public", () => {
    // PUBLIC_SEO_ROUTES is the single place that says "shared caches may store this".
    // It must not silently grow into the signed-in surfaces.
    expect([...PUBLIC_SEO_ROUTES].sort()).toEqual(
      ["/", "/about", "/guides", "/resume-format", "/resume-template"].sort(),
    );
  });
});
