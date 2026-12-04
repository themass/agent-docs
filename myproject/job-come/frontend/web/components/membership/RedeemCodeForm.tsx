"use client";

import { useTranslations } from "next-intl";
import { useState, type FormEvent } from "react";

import { redeemMembershipCode, type Membership } from "@/lib/api/membership";
import { userFacingApiError } from "@/lib/api/user-error";

export function RedeemCodeForm({
  onRedeemed,
  compact = false,
}: {
  onRedeemed: (membership: Membership) => void;
  compact?: boolean;
}) {
  const t = useTranslations("workbench.membership");
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!code.trim() || busy) return;
    setBusy(true);
    setError(null);
    setSuccess(null);
    try {
      const membership = await redeemMembershipCode(code);
      setCode("");
      setSuccess(t("redeemSuccess"));
      onRedeemed(membership);
    } catch (err) {
      setError(userFacingApiError(err, t("redeemError")));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} className={compact ? "space-y-2" : "space-y-2.5"}>
      <label className="block">
        <span className="label-meta mb-1.5 block">{t("redeemLabel")}</span>
        <div className="flex gap-2">
          <input
            value={code}
            onChange={(event) => setCode(event.target.value)}
            placeholder={t("redeemPlaceholder")}
            autoComplete="off"
            spellCheck={false}
            className="field font-mono tracking-wider"
            disabled={busy}
          />
          <button type="submit" className="btn btn-sm btn-primary shrink-0" disabled={busy || !code.trim()}>
            {busy ? t("redeeming") : t("redeem")}
          </button>
        </div>
      </label>
      <p className="text-xs leading-relaxed text-ink-500">
        {t("redeemHint")}
      </p>
      {error ? (
        <p className="notice notice-warn text-xs" role="alert">
          {error}
        </p>
      ) : null}
      {success ? (
        <p className="notice text-xs" role="status">
          {success}
        </p>
      ) : null}
    </form>
  );
}
