"use client";

import { useLocale, useTranslations } from "next-intl";
import { useState } from "react";

import { AuthField } from "@/components/auth/AuthField";
import { AuthShell } from "@/components/auth/AuthShell";
import { Link, useRouter } from "@/i18n/navigation";
import { register } from "@/lib/api/auth";
import { userFacingApiError } from "@/lib/api/user-error";
import { useAuth } from "@/lib/auth/AuthProvider";

export default function RegisterPage() {
  const router = useRouter();
  const locale = useLocale();
  const t = useTranslations("auth.register");
  const { refresh } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await register({ email, password, display_name: displayName || undefined });
      await refresh();
      router.push("/resume-agent");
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
        <>
          {t("hasAccount")}{" "}
          <Link href="/auth/login" className="font-medium text-brand-700 hover:text-brand-800">
            {t("loginLink")}
          </Link>
        </>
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
        <AuthField
          label={t("displayNameLabel")}
          hint={t("displayNameHint")}
          autoComplete="nickname"
          value={displayName}
          onChange={(e) => setDisplayName(e.target.value)}
        />
        <AuthField
          label={t("passwordLabel")}
          hint={t("passwordHint")}
          type="password"
          required
          minLength={8}
          autoComplete="new-password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
        />

        {error ? (
          <div className="notice notice-danger" role="alert">
            <span>{error}</span>
          </div>
        ) : null}

        <button type="submit" disabled={busy} className="btn btn-md btn-primary-emphasis w-full">
          {busy ? t("submitBusy") : t("submitIdle")}
        </button>
        <p className="text-xs leading-relaxed text-ink-500">
          {t("verifyNotice")}
        </p>
      </form>
    </AuthShell>
  );
}
