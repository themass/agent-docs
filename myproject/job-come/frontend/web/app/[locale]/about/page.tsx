import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";

import { AdScript } from "@/components/ads/AdScript";
import { AdSlot } from "@/components/ads/AdSlot";
import { PageHeader } from "@/components/layout/PageHeader";
import { Link } from "@/i18n/navigation";
import {
  ABOUT_COMPANY_NAME,
  ABOUT_CONTACT_EMAIL,
  ABOUT_CONTACT_EXTRA,
  brandForLocale,
} from "@/lib/brand";
import { pageMetadata } from "@/lib/seo/site";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ locale: string }>;
}): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "about" });
  const brand = brandForLocale(locale);
  return pageMetadata({
    title: t("seoTitle"),
    description: brand.description,
    path: "/about",
    locale,
  });
}

export default async function AboutPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations({ locale, namespace: "about" });
  const brand = brandForLocale(locale);

  return (
    <div className="mx-auto flex max-w-2xl flex-col gap-8 py-2">
      <PageHeader
        eyebrow={t("eyebrow")}
        title={t("title")}
        description={brand.tagline}
      />

      <AdScript />
      <AdSlot placement="landing" />

      <section className="card space-y-2 px-5 py-4">
        <h2 className="text-sm font-semibold text-ink-900">{t("productSectionTitle")}</h2>
        <p className="text-sm leading-relaxed text-ink-600">{brand.description}</p>
        {/* Both public pages link to each other: a landing page reachable only from the
            sitemap is an orphan, and orphans carry almost no weight. */}
        <p className="pt-1 text-xs text-ink-500">
          {t("formatHintPrefix")}{" "}
          <Link
            href="/resume-format"
            className="font-medium text-brand-700 hover:text-brand-800"
          >
            {t("formatHintLink")}
          </Link>
          {t("formatHintSuffix")}
        </p>
      </section>

      <section className="card space-y-2 px-5 py-4">
        <h2 className="text-sm font-semibold text-ink-900">{t("companySectionTitle")}</h2>
        <p className="text-sm font-medium text-ink-800">{ABOUT_COMPANY_NAME}</p>
        <p className="text-sm leading-relaxed text-ink-600">{brand.aboutIntro}</p>
      </section>

      <section className="card space-y-2 px-5 py-4">
        <h2 className="text-sm font-semibold text-ink-900">{t("contactSectionTitle")}</h2>
        <p className="text-sm text-ink-600">
          {t("emailLabel")}<span className="font-medium text-ink-800">{ABOUT_CONTACT_EMAIL}</span>
        </p>
        {ABOUT_CONTACT_EXTRA ? (
          <p className="text-sm text-ink-600">{ABOUT_CONTACT_EXTRA}</p>
        ) : null}
        <p className="pt-1 text-xs text-ink-500">
          {t("feedbackHintPrefix")}{" "}
          <Link href="/feedback" className="font-medium text-brand-700 hover:text-brand-800">
            {t("feedbackHintLink")}
          </Link>{" "}
          {t("feedbackHintSuffix")}
        </p>
      </section>
    </div>
  );
}
