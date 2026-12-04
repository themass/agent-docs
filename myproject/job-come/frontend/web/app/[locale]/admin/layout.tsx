import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { hasLocale } from "next-intl";
import { setRequestLocale } from "next-intl/server";

import { routing } from "@/i18n/routing";

import { AdminAccessGate } from "./AdminAccessGate";

export const metadata: Metadata = {
  robots: { index: false, follow: false },
};

/**
 * Admin is not translated (ADR-013): an internal tool with half-translated chrome
 * is worse than untranslated chrome.
 *
 * It still physically lives under `[locale]` so it shares the document shell and
 * providers, and the middleware resolves its unprefixed `/admin` to the default
 * locale. So the only way to arrive with another locale is hand-typing
 * `/en/admin`; that goes back to the unprefixed `/admin` (which the middleware
 * resolves to zh-CN) instead of rendering untranslated UI under `lang="en"`.
 */
export default async function AdminLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  if (!hasLocale(routing.locales, locale)) {
    // The middleware already rejects unknown locales; the locale layout runs the
    // same guard, kept here so a direct render cannot bypass it.
    redirect("/");
  }
  if (locale !== routing.defaultLocale) redirect("/admin");
  setRequestLocale(locale);
  return <AdminAccessGate>{children}</AdminAccessGate>;
}
