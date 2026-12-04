import { useTranslations } from "next-intl";

import { Link } from "@/i18n/navigation";
import { CONTACT_EMAIL, OPERATOR_NAME } from "@/lib/legal";

/**
 * Server component: the footer's copy is fully static, so it loads messages
 * server-side and ships no client bundle. Uses locale-aware `Link` so links
 * keep the current locale prefix (`/en/...` on English pages, unprefixed on zh-CN).
 */
export function SiteFooter() {
  const t = useTranslations("footer");
  const tc = useTranslations("common");
  return (
    <footer className="mt-6 shrink-0 border-t border-surface-border bg-surface px-4 py-4 text-xs text-ink-500">
      <div className="mx-auto flex max-w-shell flex-wrap items-center justify-between gap-x-6 gap-y-2">
        <p>
          © {new Date().getFullYear()} {tc("productName")} · {OPERATOR_NAME}
        </p>
        <nav className="flex flex-wrap gap-x-4 gap-y-1" aria-label={t("resources")}>
          {/* Guides are Chinese-only (ADR-013), so this link deliberately stays
              unprefixed on English pages instead of hopping through /en/guides. */}
          <a href="/guides" className="hover:text-ink-900">{t("guides")}</a>
          <Link href="/resume-format" className="hover:text-ink-900">{t("resumeFormat")}</Link>
          <Link href="/resume-template" className="hover:text-ink-900">{t("resumeTemplate")}</Link>
        </nav>
        <nav className="flex flex-wrap gap-x-4 gap-y-1" aria-label={t("legal")}>
          <Link href="/privacy" className="hover:text-ink-900">{t("privacy")}</Link>
          <Link href="/terms" className="hover:text-ink-900">{t("terms")}</Link>
          <Link href="/membership-terms" className="hover:text-ink-900">{t("membershipTerms")}</Link>
          <a href={`mailto:${CONTACT_EMAIL}`} className="hover:text-ink-900">{t("contact")}</a>
        </nav>
      </div>
    </footer>
  );
}
