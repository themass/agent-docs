import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";

import { AdScript } from "@/components/ads/AdScript";
import { AdSlot } from "@/components/ads/AdSlot";
import { TrackLink } from "@/components/analytics/TrackLink";
import { PageHeader } from "@/components/layout/PageHeader";
import { PageJsonLd } from "@/components/seo/PageJsonLd";
import { Link } from "@/i18n/navigation";
import { ANALYTICS_EVENT } from "@/lib/analytics";
import { DEFAULT_UI_LOCALE, isChineseLocale } from "@/lib/locale";
import { GUIDES } from "@/lib/seo/content";
import {
  FREE_DOWNLOADS_PER_ACCOUNT,
  FREE_MOCK_RUNS_PER_MONTH,
  MEMBERSHIP_DAYS,
  MEMBERSHIP_PRICE_CNY,
} from "@/lib/seo/pricing";
import {
  faqJsonLd,
  pageMetadata,
  SITE_KEYWORDS_EN,
  SITE_KEYWORDS_ZH,
} from "@/lib/seo/site";

export const revalidate = 86400;

type StepItem = { title: string; body: string };
type CapabilityItem = { name: string; body: string; href: string; linkText: string };
type FaqItem = { q: string; a: string };

export async function generateMetadata({
  params,
}: {
  params: Promise<{ locale: string }>;
}): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "home" });
  const title = t("seoTitle");
  const description = t("seoDescription");
  return {
    ...pageMetadata({
      title,
      description,
      path: "/",
      locale,
      keywords: isChineseLocale(locale) ? [...SITE_KEYWORDS_ZH] : [...SITE_KEYWORDS_EN],
    }),
    title: { absolute: title },
  };
}

export default async function HomePage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations({ locale, namespace: "home" });

  const steps = t.raw("steps") as StepItem[];
  const capabilities = t.raw("capabilities") as CapabilityItem[];
  const faq = t.raw("faq") as FaqItem[];

  const pricing = [
    {
      tier: t("pricingFreeTier"),
      price: t("pricingFreePrice"),
      items: [
        t("pricingFreeItem1"),
        t("pricingFreeItem2", { downloads: FREE_DOWNLOADS_PER_ACCOUNT }),
        t("pricingFreeItem3", { runs: FREE_MOCK_RUNS_PER_MONTH }),
        t("pricingFreeItem4"),
      ],
      note: t("pricingFreeNote"),
    },
    {
      tier: t("pricingMemberTier"),
      price: t("pricingMemberPrice", { price: MEMBERSHIP_PRICE_CNY, days: MEMBERSHIP_DAYS }),
      items: [
        t("pricingMemberItem1"),
        t("pricingMemberItem2"),
        t("pricingMemberItem3"),
      ],
      note: t("pricingMemberNote"),
    },
  ];

  const seoTitle = t("seoTitle");
  const seoDescription = t("seoDescription");

  return (
    <div className="mx-auto flex max-w-2xl flex-col gap-8 py-2">
      <PageJsonLd path="/" name={seoTitle} description={seoDescription} />
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(faqJsonLd(faq)) }}
      />

      <PageHeader
        eyebrow={t("heroEyebrow")}
        title={t("heroTitle")}
        description={t("heroDescription")}
        actions={
          <TrackLink
            href="/resume-agent"
            event={ANALYTICS_EVENT.HOME_START}
            className="btn btn-md btn-primary shrink-0"
          >
            {t("heroCta")}
          </TrackLink>
        }
      />

      <AdScript />
      <AdSlot placement="landing" />

      <section className="card space-y-3 px-5 py-4">
        <h2 className="text-sm font-semibold text-ink-900">{t("howItWorksTitle")}</h2>
        <ol className="space-y-3">
          {steps.map((step, i) => (
            <li key={step.title} className="flex gap-3">
              <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-brand-50 text-xs font-semibold text-brand-700">
                {i + 1}
              </span>
              <div className="min-w-0 space-y-0.5">
                <p className="text-sm font-medium text-ink-800">{step.title}</p>
                <p className="text-sm leading-relaxed text-ink-600">{step.body}</p>
              </div>
            </li>
          ))}
        </ol>
      </section>

      <section className="space-y-3">
        <h2 className="text-sm font-semibold text-ink-900">{t("capabilitiesTitle")}</h2>
        <div className="grid gap-3 sm:grid-cols-2">
          {capabilities.map((c) => (
            <div key={c.name} className="card flex flex-col gap-2 px-5 py-4">
              <h3 className="text-sm font-medium text-ink-800">{c.name}</h3>
              <p className="flex-1 text-sm leading-relaxed text-ink-600">{c.body}</p>
              <Link href={c.href} className="text-sm font-medium text-brand-700 hover:underline">
                {c.linkText} →
              </Link>
            </div>
          ))}
        </div>
      </section>

      {locale === DEFAULT_UI_LOCALE ? (
        <section className="space-y-3">
          <h2 className="text-sm font-semibold text-ink-900">{t("guidesTitle")}</h2>
          <p className="text-sm leading-relaxed text-ink-600">
            {t("guidesDescription")}
          </p>
          <div className="grid gap-3 sm:grid-cols-2">
            {GUIDES.map((guide) => (
              <Link
                key={guide.slug}
                href={`/guides/${guide.slug}`}
                className="card flex flex-col gap-1.5 px-5 py-4 transition hover:border-brand-300"
              >
                <h3 className="text-sm font-medium text-ink-800">{guide.title}</h3>
                <p className="flex-1 text-sm leading-relaxed text-ink-600">{guide.description}</p>
              </Link>
            ))}
          </div>
        </section>
      ) : null}

      <section className="card space-y-3 px-5 py-4">
        <h2 className="text-sm font-semibold text-ink-900">{t("pricingTitle")}</h2>
        <div className="grid gap-3 sm:grid-cols-2">
          {pricing.map((p) => (
            <div key={p.tier} className="space-y-2 rounded-lg border border-surface-border p-4">
              <div className="flex items-baseline justify-between gap-2">
                <p className="text-sm font-semibold text-ink-900">{p.tier}</p>
                <p className="text-sm font-semibold text-brand-700">{p.price}</p>
              </div>
              <ul className="space-y-1">
                {p.items.map((item) => (
                  <li key={item} className="text-sm leading-relaxed text-ink-600">
                    {item}
                  </li>
                ))}
              </ul>
              <p className="pt-1 text-xs leading-relaxed text-ink-500">{p.note}</p>
            </div>
          ))}
        </div>
        <p className="text-xs leading-relaxed text-ink-500">
          {t("pricingFootnote")}
        </p>
      </section>

      <section className="card space-y-3 px-5 py-4">
        <h2 className="text-sm font-semibold text-ink-900">{t("faqTitle")}</h2>
        <dl className="space-y-3">
          {faq.map((item) => (
            <div key={item.q} className="space-y-0.5">
              <dt className="text-sm font-medium text-ink-800">{item.q}</dt>
              <dd className="text-sm leading-relaxed text-ink-600">{item.a}</dd>
            </div>
          ))}
        </dl>
      </section>

      <section className="card flex flex-wrap items-center justify-between gap-3 px-5 py-4">
        <div className="min-w-0">
          <p className="text-sm font-medium text-ink-800">{t("closingTitle")}</p>
          <p className="text-sm leading-relaxed text-ink-600">{t("closingDescription")}</p>
        </div>
        <TrackLink
          href="/resume-agent"
          event={ANALYTICS_EVENT.HOME_START}
          className="btn btn-md btn-primary shrink-0"
        >
          {t("closingCta")}
        </TrackLink>
      </section>
    </div>
  );
}
