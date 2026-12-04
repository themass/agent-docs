"use client";

import { useLocale, useTranslations } from "next-intl";
import { useEffect, useState } from "react";

import { getMembership, type Membership } from "@/lib/api/membership";
import { userFacingApiError } from "@/lib/api/user-error";
import { formatDateTime } from "@/lib/datetime";

import { RedeemCodeForm } from "./RedeemCodeForm";

function tierBadge(tier: Membership["tier"], t: (key: string) => string) {
  if (tier === "admin") return <span className="badge badge-brand">{t("tier.admin")}</span>;
  if (tier === "vip") return <span className="badge badge-success">{t("tier.vip")}</span>;
  return <span className="badge badge-neutral">{t("tier.free")}</span>;
}

export function MembershipPanel() {
  const t = useTranslations("workbench.membership");
  const locale = useLocale();
  const [membership, setMembership] = useState<Membership | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getMembership()
      .then(setMembership)
      .catch((err) => setError(userFacingApiError(err, t("loadError"))));
  }, []);

  return (
    <section className="card card-pad">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="min-w-0">
          <h2 className="text-sm font-semibold text-ink-900">{t("panelTitle")}</h2>
          <p className="mt-1 text-xs text-ink-500">{t("panelDescription")}</p>
        </div>
        {membership ? tierBadge(membership.tier, t) : null}
      </div>

      {error ? (
        <p className="notice notice-warn mt-3 text-xs" role="alert">{error}</p>
      ) : membership ? (
        <div className="mt-4 grid gap-4 md:grid-cols-2">
          <div className="space-y-2 text-sm text-ink-700">
            {membership.tier === "admin" ? (
              <p>{t("adminDownloads")}</p>
            ) : membership.tier === "vip" ? (
              <p>{t("vipUntilPrefix")}<span className="font-medium">{formatDateTime(membership.vip_expires_at, locale)}</span>{t("vipUntilSuffix")}</p>
            ) : membership.free_download_available ? (
              <p>{t("freeAvailable")}</p>
            ) : (
              <p>{t("freeUsedPrefix")}{formatDateTime(membership.free_download_used_at, locale)}{t("freeUsedSuffix")}</p>
            )}
            {membership.tier !== "admin" ? (
              <p className="text-xs text-ink-500">
                {t("priceLine", { price: membership.monthly_price_cny, days: membership.monthly_days })}
              </p>
            ) : null}
            {membership.tier !== "admin" && membership.purchase_url ? (
              <a
                href={membership.purchase_url}
                target="_blank"
                rel="noopener noreferrer"
                className="btn btn-sm btn-secondary"
              >
                {t("buyCode")}
                <span aria-hidden>↗</span>
              </a>
            ) : null}
          </div>
          {membership.tier !== "admin" ? (
            <RedeemCodeForm onRedeemed={setMembership} />
          ) : null}
        </div>
      ) : (
        <p className="mt-4 text-sm text-ink-500">{t("reading")}</p>
      )}
    </section>
  );
}
