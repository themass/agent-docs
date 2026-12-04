import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";

import { LegalDocument, type LegalSection } from "@/components/legal/LegalDocument";
import { CONTACT_EMAIL, OPERATOR_NAME } from "@/lib/legal";
import { pageMetadata } from "@/lib/seo/site";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ locale: string }>;
}): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "legal.privacy" });
  return pageMetadata({
    title: t("title"),
    description: t("description"),
    path: "/privacy",
    locale,
  });
}

export default async function PrivacyPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations({ locale, namespace: "legal.privacy" });
  const tl = await getTranslations({ locale, namespace: "legal" });

  const sections: LegalSection[] = [
    {
      title: t("s1Title"),
      paragraphs: [
        t("s1P1", { operatorName: OPERATOR_NAME, contactEmail: CONTACT_EMAIL }),
      ],
    },
    {
      title: t("s2Title"),
      paragraphs: [t("s2P1"), t("s2P2"), t("s2P3"), t("s2P4"), t("s2P5")],
    },
    {
      title: t("s3Title"),
      paragraphs: [t("s3P1"), t("s3P2"), t("s3P3"), t("s3P4")],
    },
    {
      title: t("s4Title"),
      paragraphs: [t("s4P1"), t("s4P2")],
    },
    {
      title: t("s5Title"),
      paragraphs: [t("s5P1"), t("s5P2")],
    },
    {
      title: t("s6Title"),
      paragraphs: [t("s6P1")],
    },
    {
      title: t("s7Title"),
      paragraphs: [t("s7P1")],
    },
    {
      title: t("s8Title"),
      paragraphs: [t("s8P1")],
    },
    {
      title: t("s9Title"),
      paragraphs: [t("s9P1")],
    },
    {
      title: t("s10Title"),
      paragraphs: [t("s10P1")],
    },
  ];

  return (
    <LegalDocument
      title={t("title")}
      sections={sections}
      updatedAt={tl("updatedDate")}
    />
  );
}
