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
 * Pinned by tests/i18n-routing.test.ts.
 */
export default createMiddleware(routing);

export const config = {
  matcher: ["/((?!api|health|_next|favicon.ico|.*\\..*).*)"],
};
