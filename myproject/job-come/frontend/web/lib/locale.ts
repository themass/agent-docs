/**
 * Locale registry for the UI.
 *
 * The list here MUST mirror `i18n/routing.ts` (a test asserts it). It exists
 * separately because server helpers (`brandForLocale`, SEO alternates, sitemap)
 * and client chrome (language switcher) need plain data without importing the
 * next-intl routing module into bundles that do not route.
 *
 * `zh-CN` is the unprefixed default. Every other locale owns a `/<locale>/*`
 * subtree. Chinese-family locales share Chinese brand copy; everything else
 * falls back to the English product copy until a locale-specific brand block
 * is added.
 */
export const UI_LOCALES = [
  "zh-CN",
  "zh-TW",
  "en",
  "ja",
  "ko",
  "fr",
  "es",
  "de",
] as const;

export type UILocale = (typeof UI_LOCALES)[number];

type LocaleMeta = {
  /** Name of the language in the language itself — what a language picker shows. */
  nativeName: string;
  /** Open Graph `og:locale` value. */
  ogLocale: string;
  /** True for zh-CN / zh-TW: Chinese brand copy and Simplified-Chinese guides. */
  chinese: boolean;
};

export const LOCALE_META: Record<UILocale, LocaleMeta> = {
  "zh-CN": { nativeName: "简体中文", ogLocale: "zh_CN", chinese: true },
  "zh-TW": { nativeName: "繁體中文", ogLocale: "zh_TW", chinese: true },
  en: { nativeName: "English", ogLocale: "en_US", chinese: false },
  ja: { nativeName: "日本語", ogLocale: "ja_JP", chinese: false },
  ko: { nativeName: "한국어", ogLocale: "ko_KR", chinese: false },
  fr: { nativeName: "Français", ogLocale: "fr_FR", chinese: false },
  es: { nativeName: "Español", ogLocale: "es_ES", chinese: false },
  de: { nativeName: "Deutsch", ogLocale: "de_DE", chinese: false },
};

export const DEFAULT_UI_LOCALE: UILocale = "zh-CN";

/**
 * Backend reply/content locale codes (`SUPPORTED_REPLY_LOCALES`). Distinct from
 * `UI_LOCALES`: the backend uses full BCP-47 tags (`en-US`), the URL prefix uses
 * short tags (`en`), and a user can set a reply language that differs from the UI.
 */
export const REPLY_LOCALES = [
  "zh-CN",
  "zh-TW",
  "en-US",
  "ja-JP",
  "ko-KR",
  "fr-FR",
  "es-ES",
  "de-DE",
] as const;

export type ReplyLocale = (typeof REPLY_LOCALES)[number];

export const REPLY_LOCALE_META: Record<ReplyLocale, { nativeName: string }> = {
  "zh-CN": { nativeName: "简体中文" },
  "zh-TW": { nativeName: "繁體中文" },
  "en-US": { nativeName: "English" },
  "ja-JP": { nativeName: "日本語" },
  "ko-KR": { nativeName: "한국어" },
  "fr-FR": { nativeName: "Français" },
  "es-ES": { nativeName: "Español" },
  "de-DE": { nativeName: "Deutsch" },
};

export function isReplyLocale(value: string | null | undefined): value is ReplyLocale {
  return !!value && (REPLY_LOCALES as readonly string[]).includes(value);
}

export function isUILocale(value: string | null | undefined): value is UILocale {
  return !!value && (UI_LOCALES as readonly string[]).includes(value);
}

export function isChineseLocale(locale: string | null | undefined): boolean {
  return !!locale && locale.toLowerCase().startsWith("zh");
}

/**
 * Legal pages are translated for convenience only. The Chinese text is the
 * authoritative version; this notice is shown on every non-Chinese legal page.
 */
const LEGAL_TRANSLATION_NOTICE: Record<Exclude<UILocale, "zh-CN" | "zh-TW">, string> = {
  en:
    "This translation is provided for convenience. If there is any inconsistency with the Chinese version, the Chinese version prevails.",
  ja:
    "この翻訳は便宜のために提供されています。中国語版との間に相違がある場合は、中国語版が優先されます。",
  ko:
    "이 번역은 편의를 위해 제공됩니다. 중국어 버전과 차이가 있는 경우 중국어 버전이 우선합니다.",
  fr:
    "Cette traduction est fournie à titre indicatif. En cas de divergence avec la version chinoise, la version chinoise prévaut.",
  es:
    "Esta traducción se ofrece únicamente para su comodidad. En caso de discrepancia con la versión en chino, prevalecerá la versión en chino.",
  de:
    "Diese Übersetzung dient nur der besseren Verständlichkeit. Bei Abweichungen von der chinesischen Fassung ist die chinesische Fassung maßgeblich.",
};

export function legalTranslationNotice(locale: string): string | null {
  if (isChineseLocale(locale)) return null;
  return LEGAL_TRANSLATION_NOTICE[locale as keyof typeof LEGAL_TRANSLATION_NOTICE] ?? null;
}
