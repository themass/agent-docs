"use client";

import { useLocale, useTranslations } from "next-intl";

import { usePathname, useRouter } from "@/i18n/navigation";
import { LOCALE_META, UI_LOCALES, isUILocale } from "@/lib/locale";

/**
 * The explicit language switch (ADR-013 #4: language choice is a user action,
 * never Accept-Language).
 *
 * A native `<select>` rather than a popover: with more than two UI languages a
 * dropdown is the only compact control, and the native element brings keyboard
 * support, screen-reader semantics and mobile pickers for free. The switch keeps
 * the current path — reading `/ja/resume-template` and flipping language lands on
 * the same page in the other language, not on a home page.
 *
 * Avoiding `useSearchParams()` keeps static prerendering intact on every page
 * that renders the root header without needing a Suspense boundary.
 */
export function LocaleSwitcher({ className }: { className?: string }) {
  const locale = useLocale();
  const t = useTranslations("chrome");
  const pathname = usePathname();
  const router = useRouter();

  return (
    <label className={`relative inline-flex items-center ${className ?? ""}`}>
      <span className="sr-only">{t("switchLanguage")}</span>
      <select
        value={locale}
        onChange={(event) => {
          const next = event.target.value;
          if (isUILocale(next) && next !== locale) {
            router.replace(pathname, { locale: next, scroll: false });
          }
        }}
        className="cursor-pointer appearance-none bg-transparent pr-1 text-sm font-medium text-current focus:outline-none focus-visible:ring-2 focus-visible:ring-brand-400"
        aria-label={t("switchLanguage")}
        title={t("switchLanguage")}
      >
        {UI_LOCALES.map((code) => (
          <option key={code} value={code}>
            {LOCALE_META[code].nativeName}
          </option>
        ))}
      </select>
      <svg
        aria-hidden
        viewBox="0 0 20 20"
        className="pointer-events-none h-3.5 w-3.5 opacity-60"
        fill="currentColor"
      >
        <path d="M5.5 7.5 10 12l4.5-4.5" stroke="currentColor" strokeWidth="1.5" fill="none" strokeLinecap="round" />
      </svg>
    </label>
  );
}
