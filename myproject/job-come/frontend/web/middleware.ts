import { NextResponse, type NextRequest } from "next/server";
import createMiddleware from "next-intl/middleware";

import { routing } from "./i18n/routing";

/**
 * The whole locale-routing trick lives here.
 *
 * With `localePrefix: 'as-needed'`, every localized route physically lives under
 * `[locale]/`; this middleware internally rewrites unprefixed paths like
 * `/resume-template` to `/zh-CN/resume-template` — no redirect, visible URL and
 * canonical stay exactly what search engines already indexed (the ADR-013 bet).
 * `/en/*` is the only public prefix, and language choice is explicit (a cookie),
 * never Accept-Language.
 *
 * `admin` IS matched: it physically lives under `[locale]` like everything else
 * (it needs the same document shell + providers), and its layout redirects any
 * non-default locale back to the unprefixed `/admin`. Not translating admin
 * (ADR-013) is therefore a layout rule, not a routing exclusion — excluding it
 * here would 404 the internal rewrite.
 *
 * Excluded: `/api`, `/health` (backend rewrites) and `_next` / `favicon.ico` /
 * any path with an extension (icon.tsx, opengraph-image.tsx must keep answering).
 *
 * `guides` is Chinese-only (ADR-013: English needs a rewritten topic catalog,
 * not machine translation). Any prefixed guides URL (`/en/guides/*`, `/ja/guides/*`, …)
 * therefore 307s to the unprefixed Chinese URL instead of serving Simplified
 * Chinese copy under another `lang`.
 *
 * Pinned by tests/i18n-messages.test.ts (locale registry + guides redirect shape).
 */
const intlMiddleware = createMiddleware(routing);

export default function middleware(request: NextRequest) {
  const { pathname } = request.nextUrl;
  for (const locale of routing.locales) {
    if (locale === routing.defaultLocale) continue;
    const prefix = `/${locale}`;
    if (pathname === `${prefix}/guides` || pathname.startsWith(`${prefix}/guides/`)) {
      const url = request.nextUrl.clone();
      url.pathname = pathname.slice(prefix.length);
      return NextResponse.redirect(url);
    }
  }
  return intlMiddleware(request);
}

export const config = {
  matcher: ["/((?!api|health|_next|favicon.ico|.*\\..*).*)"],
};
