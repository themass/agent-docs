import type { NextConfig } from "next";
import createNextIntlPlugin from "next-intl/plugin";
import path from "node:path";
import { fileURLToPath } from "node:url";

const rootDir = path.dirname(fileURLToPath(import.meta.url));

// Backend API origin for the dev proxy. Override with JC_API_PROXY_TARGET
// when the default port (8001) is unavailable locally (e.g. port conflicts).
const apiProxyTarget = process.env.JC_API_PROXY_TARGET || "http://127.0.0.1:8001";

/**
 * Shared-cache isolation.
 *
 * Every app route here is statically prerendered, so Next emits
 * `Cache-Control: s-maxage=31536000` on all of them — including the signed-in
 * surfaces. Nothing between the browser and Next caches today (nginx has no
 * proxy_cache), so that header is inert. It stops being inert the moment a CDN
 * fronts the domain: `s-maxage` is a license for a *shared* cache to store the
 * response for a year, and any user data a future server-render adds to those
 * pages would then be reusable by the next visitor.
 *
 * The safe place to fix that is the origin, not the CDN console: a CDN
 * misconfiguration should hit a `no-store` we send, never have to discover on its
 * own that a route is private. Public SEO pages keep Next's own shared caching —
 * they are the pages a CDN is being added for.
 */
export const PUBLIC_SEO_ROUTES: readonly string[] = [
  "/", "/about", "/guides", "/resume-template", "/resume-format",
];

/** Signed-in surfaces. `/auth` is included deliberately: login pages should not be
 *  stored by anyone, and it is cheaper to be uniform than to reason about which of
 *  its subroutes is public.
 *
 *  Each dir is listed unprefixed AND under every locale: next-intl rewrites
 *  `/applications` to `/zh-CN/applications` in middleware, and a `/en` variant is
 *  reachable by URL, so the header rule has to match the shape the user typed AND
 *  the shape the locale segment produces. */
const PRIVATE_ROUTE_DIRS: readonly string[] = [
  "resume-agent", "coach-agent", "apply-agent", "applications", "interviews",
  "mock", "mock-reports", "resume-versions", "settings", "bank", "admin", "auth",
];
const LOCALES: readonly string[] = ["zh-CN", "zh-TW", "en", "ja", "ko", "fr", "es", "de"];

function privateSources(dir: string): string[] {
  return [`/${dir}/:path*`, ...LOCALES.map((locale) => `/${locale}/${dir}/:path*`)];
}

const nextConfig: NextConfig = {
  outputFileTracingRoot: rootDir,
  // Backend preview stream has a 240s whole-request budget (two language tracks).
  // Export review has its own 180s client watchdog; the proxy must not be the shorter deadline.
  experimental: { proxyTimeout: 300_000 },
  async headers() {
    const noStore = [{ key: "Cache-Control", value: "private, no-store" }];
    return PRIVATE_ROUTE_DIRS.flatMap((dir) =>
      privateSources(dir).map((source) => ({ source, headers: noStore })),
    );
  },
  async rewrites() {
    return [
      {
        source: "/health/:path*",
        destination: `${apiProxyTarget}/health/:path*`,
      },
      {
        source: "/api/v1/:path*",
        destination: `${apiProxyTarget}/api/v1/:path*`,
      },
    ];
  },
};

/**
 * next-intl's build hook points the server bundle at `i18n/request.ts` (message
 * loading per request locale). Without it every localized render fails with
 * "Couldn't find next-intl config file" — discovered the first time a page
 * actually asks for messages.
 */
const withNextIntl = createNextIntlPlugin("./i18n/request.ts");

export default withNextIntl(nextConfig);
