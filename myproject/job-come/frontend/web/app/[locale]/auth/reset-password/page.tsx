"use client";

import { useLocale, useTranslations } from "next-intl";
import { useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";

import { AuthField } from "@/components/auth/AuthField";
import { AuthShell } from "@/components/auth/AuthShell";
import { Link, useRouter } from "@/i18n/navigation";
import { resetPassword } from "@/lib/api/auth";
import { userFacingApiError } from "@/lib/api/user-error";

function ResetPasswordForm() {
  const router = useRouter();
  const locale = useLocale();
  const t = useTranslations("auth.resetPassword");
  const params = useSearchParams();
  const token = params.get("token") ?? "";
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [ok, setOk] = useState(false);
  const [busy, setBusy] = useState(false);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!token) {
      setMessage(t("missingTokenError"));
      setOk(false);
      return;
    }
    setBusy(true);
    setMessage(null);
    try {
      const res = await resetPassword({ token, password });
      setMessage(res.message);
      setOk(true);
      setTimeout(() => router.push("/auth/login"), 1500);
    } catch (err) {
      setMessage(userFacingApiError(err, t("errorFallback"), locale));
      setOk(false);
    } finally {
      setBusy(false);
    }
  }

  if (!token) {
    return (
      <div className="notice notice-danger" role="alert">
        <span>{t("invalidLinkNotice")}</span>
      </div>
    );
  }

  return (
    <form className="space-y-4" onSubmit={onSubmit}>
      <AuthField
        label={t("newPasswordLabel")}
        hint={t("newPasswordHint")}
        type="password"
        required
        minLength={8}
        autoComplete="new-password"
        value={password}
        onChange={(e) => setPassword(e.target.value)}
      />

      {message ? (
        <div className={`notice ${ok ? "notice-success" : "notice-danger"}`} role="status">
          <span>{message}</span>
        </div>
      ) : null}

      <button type="submit" disabled={busy} className="btn btn-md btn-primary-emphasis w-full">
        {busy ? t("submitBusy") : t("submitIdle")}
      </button>
    </form>
  );
}

export default function ResetPasswordPage() {
  const t = useTranslations("auth.resetPassword");
  return (
    <AuthShell
      title={t("title")}
      footer={
        <Link href="/auth/login" className="font-medium text-brand-700 hover:text-brand-800">
          {t("backToLogin")}
        </Link>
      }
    >
      <Suspense fallback={<div className="skeleton h-24 w-full" />}>
        <ResetPasswordForm />
      </Suspense>
    </AuthShell>
  );
}
