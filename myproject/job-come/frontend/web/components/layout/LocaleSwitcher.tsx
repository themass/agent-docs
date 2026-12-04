"use client";

import { useLocale } from "next-intl";

import { Link, usePathname } from "@/i18n/navigation";
import { routing } from "@/i18n/routing";

/**
 * The explicit language switch (ADR-013 #4: language choice is a user action,
 * never Accept-Language).
 *
 * Two locales means two links, which beats a dropdown: no popover state, no
 * keyboard traps, and the inactive language is one tap away on every page. The
 * switch keeps the current path — reading `/en/resume-template` and flipping
 * language lands on the same page in the other language, not on a home page.
 *
 * Avoiding `useSearchParams()` keeps static prerendering intact on every page
 * that renders the root header without needing a Suspense boundary.
 */
export function LocaleSwitcher({ className }: { className?: string }) {
  const locale = useLocale();
  const pathname = usePathname();
  const other = routing.locales.find((candidate) => candidate !== locale);
  if (!other) return null;

  return (
    <Link
      href={pathname}
      locale={other}
      prefetch={false}
      className={className}
      aria-label={other === "en" ? "Switch to English" : "切换到中文"}
    >
      {other === "en" ? "English" : "中文"}
    </Link>
  );
}
