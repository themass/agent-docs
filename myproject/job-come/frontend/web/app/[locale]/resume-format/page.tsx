import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";

import { AdScript } from "@/components/ads/AdScript";
import { AdSlot } from "@/components/ads/AdSlot";
import { PageHeader } from "@/components/layout/PageHeader";
import { PageJsonLd } from "@/components/seo/PageJsonLd";
import { Link } from "@/i18n/navigation";
import { brandForLocale } from "@/lib/brand";
import {
  faqJsonLd,
  pageMetadata,
  SITE_KEYWORDS_FORMAT_EN,
  SITE_KEYWORDS_FORMAT_ZH,
} from "@/lib/seo/site";

type FormatItem = { ext: string; note: string };
type TemplateNoteItem = { name: string; note: string };
type StepItem = { title: string; body: string };
type FaqItem = { q: string; a: string };

export async function generateMetadata({
  params,
}: {
  params: Promise<{ locale: string }>;
}): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "resumeFormat" });
  return pageMetadata({
    title: t("seoTitle"),
    description: t("seoDescription"),
    path: "/resume-format",
    locale,
    keywords: [
      ...SITE_KEYWORDS_FORMAT_ZH,
      ...SITE_KEYWORDS_FORMAT_EN,
      "舟卡",
      "JobCome",
    ],
  });
}

export default async function ResumeFormatPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations({ locale, namespace: "resumeFormat" });
  const brand = brandForLocale(locale);

  const inputFormats = t.raw("inputFormats") as FormatItem[];
  const outputFormats = t.raw("outputFormats") as FormatItem[];
  const templates = t.raw("templates") as TemplateNoteItem[];
  const steps = t.raw("steps") as StepItem[];
  const faq = t.raw("faq") as FaqItem[];
  const seoTitle = t("seoTitle");
  const seoDescription = t("seoDescription");

  return (
    <div className="mx-auto flex max-w-2xl flex-col gap-8 py-2">
      <PageJsonLd path="/resume-format" name={seoTitle} description={seoDescription} />
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(faqJsonLd(faq)) }}
      />

      <PageHeader
        eyebrow={t("eyebrow")}
        title={t("title")}
        description={t("description", { productName: brand.productName })}
      />

      <section className="card space-y-3 px-5 py-4">
        <h2 className="text-sm font-semibold text-ink-900">{t("supportedFormatsTitle")}</h2>
        <div className="space-y-3">
          <div>
            <p className="label-meta mb-1.5">{t("canUploadLabel")}</p>
            <ul className="space-y-1">
              {inputFormats.map((f) => (
                <li key={f.ext} className="text-sm leading-relaxed text-ink-600">
                  <span className="font-medium text-ink-800">{f.ext}</span>
                  <span className="text-ink-500">　·　{f.note}</span>
                </li>
              ))}
            </ul>
          </div>
          <div>
            <p className="label-meta mb-1.5">{t("canExportLabel")}</p>
            <ul className="space-y-1">
              {outputFormats.map((f) => (
                <li key={f.ext} className="text-sm leading-relaxed text-ink-600">
                  <span className="font-medium text-ink-800">{f.ext}</span>
                  <span className="text-ink-500">　·　{f.note}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
        <p className="pt-1 text-xs leading-relaxed text-ink-500">
          {t("formatsFootnote")}
        </p>
      </section>

      <section className="card space-y-3 px-5 py-4">
        <h2 className="text-sm font-semibold text-ink-900">{t("stepsTitle")}</h2>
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

      <AdScript />
      <AdSlot placement="toolTop" />

      <section className="card space-y-3 px-5 py-4">
        <h2 className="text-sm font-semibold text-ink-900">{t("templatesTitle")}</h2>
        <ul className="space-y-1.5">
          {templates.map((item) => (
            <li key={item.name} className="text-sm leading-relaxed text-ink-600">
              <span className="font-medium text-ink-800">{item.name}</span>
              <span className="text-ink-500">　·　{item.note}</span>
            </li>
          ))}
        </ul>
        <p className="pt-1 text-xs leading-relaxed text-ink-500">
          {t("templatesFootnote")}
        </p>
      </section>

      <section className="card space-y-2 px-5 py-4">
        <h2 className="text-sm font-semibold text-ink-900">{t("diffTitle")}</h2>
        <p className="text-sm leading-relaxed text-ink-600">
          {t("diffP1")}
        </p>
        <p className="text-sm leading-relaxed text-ink-600">
          {t("diffP2")}
        </p>
        <p className="text-sm leading-relaxed text-ink-600">
          <span className="font-medium text-ink-800">{t("diffHowToChooseLabel")}</span>
          {t("diffHowToChooseBody")}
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
