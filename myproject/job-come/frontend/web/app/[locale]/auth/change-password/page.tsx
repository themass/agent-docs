"use client";

import { useLocale, useTranslations } from "next-intl";
import { useState } from "react";

import { AuthField } from "@/components/auth/AuthField";
import { AuthShell } from "@/components/auth/AuthShell";
import { Link, useRouter } from "@/i18n/navigation";
import { changePassword } from "@/lib/api/auth";
import { userFacingApiError } from "@/lib/api/user-error";
import { useAuth } from "@/lib/auth/AuthProvider";

export default function ChangePasswordPage() {
  const router = useRouter();
  const locale = useLocale();
  const t = useTranslations("auth.changePassword");
  const { context } = useAuth();
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setMsg(null);
    try {
      const res = await changePassword({
        current_password: current,
        new_password: next,
      });
      setMsg(res.message);
      setTimeout(() => router.push("/settings/account"), 1500);
    } catch (err) {
      setError(userFacingApiError(err, t("errorFallback"), locale));
    } finally {
      setBusy(false);
    }
  }

  if (context?.actor !== "user") {
    return (
      <AuthShell title={t("title")} subtitle={t("loginRequiredSubtitle")}>
        <Link href="/auth/login" className="btn btn-md btn-primary w-full">
          {t("goToLogin")}
        </Link>
      </AuthShell>
    );
  }

  return (
    <AuthShell
      title={t("title")}
      subtitle={t("subtitle")}
      footer={
        <Link
          href="/settings/account"
          className="font-medium text-brand-700 hover:text-brand-800"
        >
          {t("backToSettings")}
        </Link>
      }
    >
      <form onSubmit={onSubmit} className="space-y-4">
        <AuthField
          label={t("currentPasswordLabel")}
          type="password"
          required
          autoComplete="current-password"
          value={current}
          onChange={(e) => setCurrent(e.target.value)}
        />
        <AuthField
          label={t("newPasswordLabel")}
          hint={t("newPasswordHint")}
          type="password"
          required
          minLength={8}
          autoComplete="new-password"
          value={next}
          onChange={(e) => setNext(e.target.value)}
        />

        {msg ? (
          <div className="notice notice-success" role="status">
            <span>{msg}</span>
          </div>
        ) : null}
        {error ? (
          <div className="notice notice-danger" role="alert">
            <span>{error}</span>
          </div>
        ) : null}

        <button type="submit" disabled={busy} className="btn btn-md btn-primary-emphasis w-full">
          {busy ? t("submitBusy") : t("submitIdle")}
        </button>
      </form>
    </AuthShell>
  );
}
