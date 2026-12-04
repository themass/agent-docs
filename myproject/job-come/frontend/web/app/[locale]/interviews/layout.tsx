import { getTranslations, setRequestLocale } from "next-intl/server";
import type { Metadata } from "next";

import { AgentFrame } from "@/components/agents/AgentFrame";
import { PageJsonLd } from "@/components/seo/PageJsonLd";
import { pageMetadata } from "@/lib/seo/site";

const PATH = "/interviews";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ locale: string }>;
}): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "workbench.interviews" });
  return pageMetadata({ title: t("seoTitle"), description: t("seoDescription"), path: PATH, locale });
}

export default async function InterviewsLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations({ locale, namespace: "workbench.interviews" });
  return (
    <>
      <PageJsonLd path={PATH} name={t("seoTitle")} description={t("seoDescription")} />
      <AgentFrame agentId="interview">{children}</AgentFrame>
    </>
  );
}
