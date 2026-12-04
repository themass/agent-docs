import { useTranslations } from "next-intl";

import { AdScript } from "@/components/ads/AdScript";
import { AdSlot } from "@/components/ads/AdSlot";
import { Link } from "@/i18n/navigation";

export default function NotFound() {
  const t = useTranslations("notFound");
  return (
    <div className="flex min-h-[50vh] flex-col items-center justify-center gap-3 text-center">
      <p className="text-sm font-semibold text-ink-500">404</p>
      <h1 className="text-xl font-semibold text-ink-900">{t("title")}</h1>
      <p className="text-sm text-ink-500">{t("body")}</p>
      <Link href="/" className="btn btn-sm btn-primary mt-2">
        {t("home")}
      </Link>
      <AdScript />
      <AdSlot placement="notFound" />
    </div>
  );
}
