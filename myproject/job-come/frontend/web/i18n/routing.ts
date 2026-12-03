import { defineRouting } from "next-intl/routing";

/**
 * Two UI locales, Chinese unprefixed.
 *
 * `localePrefix: 'as-needed'` is the SEO bet from ADR-013: every Chinese URL that
 * search engines already indexed keeps its exact bytes — no 301 chain, no sitemap
 * restructure — and English arrives as the additive `/en/*` subtree. The default
 * locale is deliberately `zh-CN`: `/` always renders Chinese, and no middleware
 * rule may bounce an unprefixed request into a locale prefix (the matcher below
 * only matches prefixed paths, so a cookie choice can never hijack `/`).
 */
export const routing = defineRouting({
  // `en`, not `en-US`: localePrefix is derived from the code, and the product
  // decision (ADR-013 开放问题 1) fixes English URLs as `/en/*`.
  locales: ["zh-CN", "en"],
  defaultLocale: "zh-CN",
  localePrefix: "as-needed",
});

export type Locale = (typeof routing.locales)[number];
