import { getTranslations, setRequestLocale } from "next-intl/server";
import type { Metadata } from "next";

import { AgentFrame } from "@/components/agents/AgentFrame";
import { pageMetadata } from "@/lib/seo/site";

const PATH = "/mock-reports";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ locale: string }>;
}): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "workbench.mockReports" });
  return pageMetadata({ title: t("seoTitle"), description: t("seoDescription"), path: PATH, locale });
}

export default async function Layout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  setRequestLocale(locale);
  return <AgentFrame agentId="interview">{children}</AgentFrame>;
}
