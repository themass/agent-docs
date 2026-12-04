import type { Metadata } from "next";
import { getTranslations, setRequestLocale } from "next-intl/server";

import { LegalDocument, type LegalSection } from "@/components/legal/LegalDocument";
import { CONTACT_EMAIL } from "@/lib/legal";
import { pageMetadata } from "@/lib/seo/site";

export async function generateMetadata({
  params,
}: {
  params: Promise<{ locale: string }>;
}): Promise<Metadata> {
  const { locale } = await params;
  const t = await getTranslations({ locale, namespace: "legal.membershipTerms" });
  return pageMetadata({
    title: t("title"),
    description: t("description"),
    path: "/membership-terms",
    locale,
  });
}

export default async function MembershipTermsPage({
  params,
}: {
  params: Promise<{ locale: string }>;
}) {
  const { locale } = await params;
  setRequestLocale(locale);
  const t = await getTranslations({ locale, namespace: "legal.membershipTerms" });
  const tl = await getTranslations({ locale, namespace: "legal" });

  const sections: LegalSection[] = [
    {
      title: t("s1Title"),
      paragraphs: [t("s1P1"), t("s1P2")],
    },
    {
      title: t("s2Title"),
      paragraphs: [t("s2P1"), t("s2P2")],
    },
    {
      title: t("s3Title"),
      paragraphs: [t("s3P1"), t("s3P2")],
    },
    {
      title: t("s4Title"),
      paragraphs: [
        t("s4P1"),
        t("s4P2"),
        t("s4P3", { contactEmail: CONTACT_EMAIL }),
      ],
    },
    {
      title: t("s5Title"),
      paragraphs: [t("s5P1")],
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
