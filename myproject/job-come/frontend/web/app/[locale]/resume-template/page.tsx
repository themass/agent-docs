import type { Metadata } from "next";
import Image from "next/image";
import { getTranslations, setRequestLocale } from "next-intl/server";

import { AdScript } from "@/components/ads/AdScript";
import { AdSlot } from "@/components/ads/AdSlot";
import { PageHeader } from "@/components/layout/PageHeader";
import { PageJsonLd } from "@/components/seo/PageJsonLd";
import { Link } from "@/i18n/navigation";
import { brandForLocale } from "@/lib/brand";
import { isChineseLocale } from "@/lib/locale";
import {
  faqJsonLd,
  pageMetadata,
  SITE_KEYWORDS_FORMAT_EN,
  SITE_KEYWORDS_FORMAT_ZH,
} from "@/lib/seo/site";

type TemplateItem = {
  id: string;
  name: string;
  scene: string;
  detail: string;
  best: string;
};

type ChoiceItem = {
  label: string;
  body: string;
};

type FaqItem = {
  q: string;
  a: string;
};

export async function generateMetadata({
  params,
}: {
  params: Promise<{ locale: string }>;
}): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "resumeTemplate" });
  return pageMetadata({
    title: t("seoTitle"),
    description: t("seoDescription"),
    path: "/resume-template",
    locale,
    keywords: isChineseLocale(locale)
      ? [...SITE_KEYWORDS_FORMAT_ZH]
      : [...SITE_KEYWORDS_FORMAT_EN],
  });
}

export default async function ResumeTemplatePage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations({ locale, namespace: "resumeTemplate" });
  const brand = brandForLocale(locale);

  const templates = t.raw("templates") as TemplateItem[];
  const choices = t.raw("choices") as ChoiceItem[];
  const faq = t.raw("faq") as FaqItem[];
  const seoTitle = t("seoTitle");
  const seoDescription = t("seoDescription");

  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-8 py-2">
      <PageJsonLd path="/resume-template" name={seoTitle} description={seoDescription} />
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(faqJsonLd(faq)) }}
      />

      <PageHeader
        eyebrow={t("eyebrow")}
        title={t("title")}
        description={t("description", { productName: brand.productName })}
      />

      <AdScript />
      <AdSlot placement="toolTop" />

      <section className="space-y-6">
        {templates.map((template, index) => (
          <article key={template.id} className="card overflow-hidden">
            <div className="border-b border-surface-border bg-surface-muted px-4 py-2.5">
              <h2 className="text-sm font-semibold text-ink-900">{template.name}</h2>
              <p className="mt-0.5 text-xs text-ink-600">
                {t("bestForPrefix")}{template.best}
              </p>
            </div>
            <div className="grid gap-4 p-4 sm:grid-cols-[minmax(0,240px)_minmax(0,1fr)]">
              <Image
                src={`/templates/${template.id}.png`}
                alt={t("imageAlt", { name: template.name })}
                width={794}
                height={1123}
                className="w-full rounded border border-surface-border"
                sizes="(max-width: 640px) 100vw, 240px"
                priority={index === 0}
                fetchPriority={index === 0 ? "high" : undefined}
              />
              <div className="space-y-2">
                <p className="text-sm leading-relaxed text-ink-700">{template.scene}</p>
                <p className="text-sm leading-relaxed text-ink-600">{template.detail}</p>
              </div>
            </div>
          </article>
        ))}
      </section>

      <section className="card space-y-3 px-5 py-4">
        <h2 className="text-sm font-semibold text-ink-900">{t("howToChooseTitle")}</h2>
        <ul className="space-y-1.5">
          {choices.map((choice) => (
            <li key={choice.label} className="text-sm leading-relaxed text-ink-600">
              <span className="font-medium text-ink-800">{choice.label}</span>
              {choice.body}
            </li>
          ))}
        </ul>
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

      <AdSlot placement="toolBottom" />

      <section className="card flex flex-wrap items-center justify-between gap-3 px-5 py-4">
        <div className="min-w-0">
          <p className="text-sm font-medium text-ink-800">{t("closingTitle")}</p>
          <p className="text-sm leading-relaxed text-ink-600">
            {t("closingDescription")}
          </p>
        </div>
        <Link href="/resume-agent" className="btn btn-md btn-primary shrink-0">
          {t("closingCta")}
        </Link>
      </section>
    </div>
  );
}
