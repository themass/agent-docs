import { defineRouting } from "next-intl/routing";

/**
 * UI locales, Chinese unprefixed.
 *
 * `localePrefix: 'as-needed'` is the SEO bet from ADR-013: every Chinese URL that
 * search engines already indexed keeps its exact bytes — no 301 chain, no sitemap
 * restructure — and every other language arrives as an additive `/<locale>/*`
 * subtree. The default locale is deliberately `zh-CN`: `/` always renders Chinese,
 * and no middleware rule may bounce an unprefixed request into a locale prefix (the
 * matcher below only matches prefixed paths, so a cookie choice can never hijack `/`).
 *
 * Add a locale in three places: this list, `lib/locale.ts`, and `messages/<locale>.json`.
 * The symmetry test fails until all three agree.
 */
export const routing = defineRouting({
  // `en`, not `en-US`: localePrefix is derived from the code, and the product
  // decision (ADR-013 开放问题 1) fixes English URLs as `/en/*`. The other codes
  // are plain ISO 639-1 language tags, matching the backend reply-locale table.
  locales: ["zh-CN", "zh-TW", "en", "ja", "ko", "fr", "es", "de"],
  defaultLocale: "zh-CN",
  localePrefix: "as-needed",
  /**
   * Language choice is explicit (ADR-013 #4). Without this, next-intl would read
   * the NEXT_LOCALE cookie / Accept-Language on `/` and redirect a returning
   * visitor onto a prefixed tree — breaking the guarantee that `/` always
   * renders Chinese at its indexed URL. The switcher writes the cookie itself,
   * but only a click on a prefixed link may change the visible locale.
   */
  localeDetection: false,
});

export type Locale = (typeof routing.locales)[number];
