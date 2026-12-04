"use client";

import { useLocale, useTranslations } from "next-intl";
import { useState } from "react";

import { AuthField } from "@/components/auth/AuthField";
import { AuthShell } from "@/components/auth/AuthShell";
import { Link } from "@/i18n/navigation";
import { forgotPassword } from "@/lib/api/auth";
import { userFacingApiError } from "@/lib/api/user-error";

export default function ForgotPasswordPage() {
  const locale = useLocale();
  const t = useTranslations("auth.forgotPassword");
  const [email, setEmail] = useState("");
  const [sent, setSent] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setSent(null);
    setError(null);
    try {
      const res = await forgotPassword({ email });
      setSent(res.message);
    } catch (err) {
      setError(userFacingApiError(err, t("errorFallback"), locale));
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthShell
      title={t("title")}
      subtitle={t("subtitle")}
      footer={
        <Link href="/auth/login" className="font-medium text-brand-700 hover:text-brand-800">
          {t("backToLogin")}
        </Link>
      }
    >
      <form className="space-y-4" onSubmit={onSubmit}>
        <AuthField
          label={t("emailLabel")}
          type="email"
          required
          autoComplete="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
        />

        {sent ? (
          <div className="notice notice-success" role="status">
            <div className="min-w-0">
              <p className="font-medium">{sent}</p>
              <p className="mt-0.5 text-xs leading-relaxed opacity-80">
                {t("spamHint")}
              </p>
            </div>
          </div>
        ) : null}

        {error ? (
          <div className="notice notice-danger" role="alert">
            <span>{error}</span>
          </div>
        ) : null}

        <button type="submit" disabled={busy} className="btn btn-md btn-primary-emphasis w-full">
          {busy ? t("submitBusy") : sent ? t("submitResend") : t("submitIdle")}
        </button>
      </form>
    </AuthShell>
  );
}
