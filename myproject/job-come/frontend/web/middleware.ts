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
 * Excluded on purpose:
 * - `/admin` — not localized, physically outside `[locale]` (ADR-013). If it were
 *   matched, the rewrite to `/zh-CN/admin` would 404.
 * - `/api`, `/health` — backend rewrites.
 * - `_next`, `favicon.ico`, any path with an extension — assets (icon.tsx,
 *   opengraph-image.tsx must keep answering).
 *
 * Pinned by tests/i18n-routing.test.ts.
 */
export default createMiddleware(routing);

export const config = {
  matcher: ["/((?!api|health|admin|_next|favicon.ico|.*\\..*).*)"],
};
