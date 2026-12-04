import { createNavigation } from "next-intl/navigation";

import { routing } from "./routing";

/**
 * Locale-aware replacements for `next/link` and `next/navigation`.
 *
 * Why this exists: with `localePrefix: 'as-needed'` a plain `<Link href="/about">`
 * on an `/en` page navigates to the Chinese page — the visible URL has no locale,
 * so the middleware resolves it to the default one. Every in-app link therefore
 * goes through here so it inherits the current locale.
 *
 * `usePathname()` from this module returns the path WITHOUT the locale segment,
 * which is what all the existing `isActiveHref`-style comparisons expect.
 */
export const { Link, redirect, usePathname, useRouter } = createNavigation(routing);
