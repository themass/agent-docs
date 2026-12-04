import { getTranslations, setRequestLocale } from "next-intl/server";
import type { Metadata } from "next";

import { PageJsonLd } from "@/components/seo/PageJsonLd";
import { pageMetadata } from "@/lib/seo/site";

const PATH = "/campaign";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ locale: string }>;
}): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "workbench.campaign" });
  return pageMetadata({ title: t("seoTitle"), description: t("seoDescription"), path: PATH, locale });
}

export default async function CampaignLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations({ locale, namespace: "workbench.campaign" });
  return (
    <>
      <PageJsonLd path={PATH} name={t("seoTitle")} description={t("seoDescription")} />
      {children}
    </>
  );
}
