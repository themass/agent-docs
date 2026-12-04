import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { hasLocale, NextIntlClientProvider } from "next-intl";
import { setRequestLocale } from "next-intl/server";

import { AppHeader } from "@/components/layout/AppHeader";
import { SiteFooter } from "@/components/layout/SiteFooter";
import { ConsentBanner } from "@/components/consent/ConsentBanner";
import { DeferredFeedbackLauncher } from "@/components/feedback/DeferredFeedbackLauncher";
import { AnalyticsScript } from "@/components/analytics/AnalyticsScript";
import { AuthProvider } from "@/lib/auth/AuthProvider";
import { NotificationProvider } from "@/lib/notifications/NotificationProvider";

import { brandForLocale, PRODUCT_NAME_EN } from "@/lib/brand";
import { isChineseLocale } from "@/lib/locale";
import {
  localeAlternates,
  localeUrl,
  rootJsonLd,
  SITE_KEYWORDS_EN,
  SITE_KEYWORDS_ZH,
  SITE_URL,
} from "@/lib/seo/site";
import { googleVerification, verificationMeta } from "@/lib/seo/verification";
import { routing } from "@/i18n/routing";

import "../globals.css";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ locale: string }>;
}): Promise<Metadata> {
  const { locale } = await params;
  const brand = brandForLocale(locale);
  const url = localeUrl("/", locale);

  return {
    metadataBase: new URL(SITE_URL),
    title: {
      default: brand.documentTitle,
      template: brand.documentTitleTemplate,
    },
    description: brand.description,
    keywords: isChineseLocale(locale) ? [...SITE_KEYWORDS_ZH] : [...SITE_KEYWORDS_EN],
    applicationName: brand.productName,
    alternates: {
      canonical: url,
      languages: localeAlternates("/"),
    },
    openGraph: {
      title: brand.documentTitle,
      description: brand.description,
      siteName: PRODUCT_NAME_EN,
      locale: brand.ogLocale,
      type: "website",
      url,
    },
    twitter: {
      card: "summary_large_image",
      title: brand.documentTitle,
      description: brand.description,
    },
    // Search engine ownership tokens — empty until each console hands one out, and
    // without them we can only ever be indexed by accident. See lib/seo/verification.ts.
    verification: googleVerification,
    other: verificationMeta,
    robots: {
      index: true,
      follow: true,
      googleBot: { index: true, follow: true },
    },
  };
}

/** Every locale is prerendered, as the current unprefixed build does — no dynamic
 *  rendering sneaks user data into a shared cache, and SEO pages keep their SSG. */
export function generateStaticParams() {
  return routing.locales.map((locale) => ({ locale }));
}

export default async function LocaleLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  if (!hasLocale(routing.locales, locale)) notFound();
  // Static rendering contract (Next 15 + next-intl): without this, pages opt out of
  // prerendering and every SEO page becomes dynamic.
  setRequestLocale(locale);

  return (
    <html lang={locale} className="h-full">
      <body className="flex h-full min-h-screen flex-col bg-surface-sunken font-sans antialiased">
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{ __html: JSON.stringify(rootJsonLd(locale)) }}
        />
        <AnalyticsScript />
        <NextIntlClientProvider>
          <AuthProvider>
            <NotificationProvider>
              <AppHeader />
              <main className="mx-auto flex min-h-0 w-full max-w-shell flex-1 flex-col overflow-y-auto px-3 py-3 sm:px-4 sm:py-4">
                {children}
              </main>
              <SiteFooter />
              <DeferredFeedbackLauncher />
              <ConsentBanner />
            </NotificationProvider>
          </AuthProvider>
        </NextIntlClientProvider>
      </body>
    </html>
  );
}
