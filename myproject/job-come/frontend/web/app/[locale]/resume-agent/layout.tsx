import { getTranslations, setRequestLocale } from "next-intl/server";
import type { Metadata } from "next";

import { AgentFrame } from "@/components/agents/AgentFrame";
import { PageJsonLd } from "@/components/seo/PageJsonLd";
import { pageMetadata } from "@/lib/seo/site";

const PATH = "/resume-agent";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ locale: string }>;
}): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "workbench.resumeAgent" });
  return pageMetadata({
    title: t("seoTitle"),
    description: t("seoDescription"),
    path: PATH,
    locale,
    keywords: t.raw("seoKeywords") as string[],
  });
}

export default async function ResumeAgentLayout({
  children,
  params,
}: {
  children: React.ReactNode;
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations({ locale, namespace: "workbench.resumeAgent" });
  return (
    <div className="jc-workbench-page flex min-h-0 flex-1 flex-col">
      <PageJsonLd path={PATH} name={t("seoTitle")} description={t("seoDescription")} />
      <AgentFrame agentId="resume">{children}</AgentFrame>
    </div>
  );
}
