"use client";

import { useLocale, useTranslations } from "next-intl";
import { FormEvent, useEffect, useState } from "react";

import { Link, useRouter } from "@/i18n/navigation";
import { PageHeader } from "@/components/layout/PageHeader";
import { MembershipPanel } from "@/components/membership/MembershipPanel";
import { Select } from "@/components/ui/Select";
import { userFacingApiError } from "@/lib/api/user-error";

import {
  deleteAccount,
  getAccount,
  logout,
  resendVerification,
  updateAccount,
  verifyEmailCode,
  type Account,
} from "@/lib/api/auth";
import { useAuth } from "@/lib/auth/AuthProvider";
import { REPLY_LOCALES, REPLY_LOCALE_META, isReplyLocale } from "@/lib/locale";

function errorMessage(error: unknown, fallback: string, locale: string) {
  return userFacingApiError(error, fallback, locale);
}

export default function AccountSettingsPage() {
  const router = useRouter();
  const { context, loading, refresh } = useAuth();
  const t = useTranslations("workbench.settings");
  const locale = useLocale();
  const [account, setAccount] = useState<Account | null>(null);
  const [displayName, setDisplayName] = useState("");
  const [accountLocale, setAccountLocale] = useState<Account["locale"]>("zh-CN");
  const [elevation, setElevation] = useState<Account["default_elevation_level"]>("elevated");
  const [code, setCode] = useState("");
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [verifying, setVerifying] = useState(false);
  const [resending, setResending] = useState(false);
  const [deletePassword, setDeletePassword] = useState("");
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    if (context?.actor !== "user") return;
    void getAccount()
      .then((data) => {
        setAccount(data);
        setDisplayName(data.display_name ?? "");
        setAccountLocale(data.locale);
        setElevation(data.default_elevation_level);
      })
      .catch((err) => setError(errorMessage(err, t("readError"), locale)));
  }, [context?.actor]);

  if (loading) return <p className="text-sm text-ink-500">{t("loading")}</p>;
  if (context?.actor !== "user") {
    return (
      <div className="card bg-sheen mx-auto max-w-md px-6 py-10 text-center">
        <p className="text-sm text-ink-600">
          {t("loginPromptPrefix")}{" "}
          <Link className="font-medium text-brand-700 hover:text-brand-800" href="/auth/login">
            {t("loginLink")}
          </Link>{" "}
          {t("loginPromptSuffix")}
        </p>
      </div>
    );
  }

  async function saveProfile(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setNotice(null);
    setError(null);
    try {
      const updated = await updateAccount({
        display_name: displayName,
        locale: accountLocale,
        default_elevation_level: elevation,
      });
      setAccount(updated);
      setNotice(t("savedNotice"));
      await refresh();
    } catch (err) {
      setError(errorMessage(err, t("saveError"), locale));
    } finally {
      setSaving(false);
    }
  }

  async function submitCode(event: FormEvent) {
    event.preventDefault();
    setVerifying(true);
    setNotice(null);
    setError(null);
    try {
      const result = await verifyEmailCode({ code });
      setNotice(result.message);
      setCode("");
      await refresh();
      setAccount((current) => (current ? { ...current, email_verified: true } : current));
    } catch (err) {
      setError(errorMessage(err, t("verifyError"), locale));
    } finally {
      setVerifying(false);
    }
  }

  async function sendAgain() {
    setResending(true);
    setNotice(null);
    setError(null);
    try {
      const result = await resendVerification();
      setNotice(`${result.message} ${t("resendSuffix")}`);
    } catch (err) {
      setError(errorMessage(err, t("sendError"), locale));
    } finally {
      setResending(false);
    }
  }

  async function signOut() {
    await logout();
    await refresh();
    router.push("/auth/login");
  }

  async function removeAccount(event: FormEvent) {
    event.preventDefault();
    if (!deletePassword) {
      setError(t("deletePasswordRequired"));
      return;
    }
    setDeleting(true);
    setNotice(null);
    setError(null);
    try {
      await deleteAccount({ password: deletePassword });
      await refresh();
      router.push("/");
    } catch (err) {
      setError(errorMessage(err, t("deleteError"), locale));
      setDeleting(false);
    }
  }

  const verified = account?.email_verified ?? context.user?.email_verified;

  return (
    <div className="mx-auto w-full max-w-3xl space-y-section">
      <PageHeader
        title={t("title")}
        description={t("description")}
      />

      {notice ? (
        <div className="notice notice-success" role="status">
          <span>{notice}</span>
        </div>
      ) : null}
      {error ? (
        <div className="notice notice-danger" role="alert">
          <span>{error}</span>
        </div>
      ) : null}

      <form onSubmit={saveProfile} className="card card-pad space-y-4">
        <div>
          <h2 className="text-base font-semibold text-ink-900">{t("profileSection")}</h2>
          <p className="mt-1 max-w-prose text-xs leading-relaxed text-ink-500">
            {t("emailImmutableHint")}
          </p>
        </div>
        <label className="block">
          <span className="text-sm font-medium text-ink-800">{t("displayNameLabel")}</span>
          <input
            className="field mt-1.5"
            value={displayName}
            onChange={(event) => setDisplayName(event.target.value)}
            maxLength={128}
            placeholder={t("displayNamePlaceholder")}
          />
        </label>
        <div className="grid gap-4 sm:grid-cols-2">
          <label className="block">
            <span className="text-sm font-medium text-ink-800">{t("languageLabel")}</span>
            <Select
              className="mt-1.5 w-full"
              value={accountLocale}
              onChange={(event) => {
                const next = event.target.value;
                if (isReplyLocale(next)) setAccountLocale(next);
              }}
            >
              {REPLY_LOCALES.map((code) => (
                <option key={code} value={code}>
                  {REPLY_LOCALE_META[code].nativeName}
                </option>
              ))}
            </Select>
          </label>
          <label className="block">
            <span className="text-sm font-medium text-ink-800">{t("elevationLabel")}</span>
            <Select
              className="mt-1.5 w-full"
              value={elevation}
              onChange={(event) =>
                setElevation(event.target.value as Account["default_elevation_level"])
              }
            >
              <option value="conservative">{t("elevationConservative")}</option>
              <option value="standard">{t("elevationStandard")}</option>
              <option value="elevated">{t("elevationElevated")}</option>
            </Select>
            <span className="mt-1 block text-xs text-ink-500">
              {t("elevationHint")}
            </span>
          </label>
        </div>
        <div className="border-t border-surface-border pt-4">
          <button className="btn btn-md btn-primary" disabled={saving} type="submit">
            {saving ? t("saving") : t("saveButton")}
          </button>
        </div>
      </form>

      <section className="card card-pad">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0">
            <h2 className="text-base font-semibold text-ink-900">{t("emailSection")}</h2>
            <p className="mt-1 truncate text-sm text-ink-600">{context.user?.email}</p>
          </div>
          <span className={`badge ${verified ? "badge-success" : "badge-warn"}`}>
            {verified ? t("verified") : t("unverified")}
          </span>
        </div>
        {verified ? (
          <p className="mt-3 text-sm text-ink-500">{t("verifiedHint")}</p>
        ) : (
          <>
            <p className="mt-3 max-w-prose text-sm leading-relaxed text-ink-600">
              {t("verificationHint")}
            </p>
            <form className="mt-4 flex flex-wrap items-center gap-2" onSubmit={submitCode}>
              <input
                aria-label={t("codeAria")}
                className="field w-32 text-center font-mono text-lg tracking-[0.4em]"
                inputMode="numeric"
                autoComplete="one-time-code"
                maxLength={4}
                onChange={(event) =>
                  setCode(event.target.value.replace(/\D/g, "").slice(0, 4))
                }
                placeholder="0000"
                value={code}
              />
              <button
                className="btn btn-md btn-primary"
                disabled={verifying || code.length !== 4}
                type="submit"
              >
                {verifying ? t("verifying") : t("verifyButton")}
              </button>
              <button
                className="btn btn-md btn-ghost"
                disabled={resending}
                onClick={() => void sendAgain()}
                type="button"
              >
                {resending ? t("resending") : t("resendButton")}
              </button>
            </form>
          </>
        )}
      </section>

      <MembershipPanel />

      <section className="card card-pad">
        <h2 className="text-base font-semibold text-ink-900">{t("securitySection")}</h2>
        <p className="mt-1 max-w-prose text-xs leading-relaxed text-ink-500">
          {t("securityHint")}
        </p>
        <div className="mt-4 flex flex-wrap items-center gap-2">
          <Link className="btn btn-md btn-secondary" href="/auth/change-password">
            {t("changePassword")}
          </Link>
          <button
            className="btn btn-md btn-ghost text-danger-700 hover:bg-danger-50 hover:text-danger-700"
            onClick={() => void signOut()}
            type="button"
          >
            {t("logout")}
          </button>
        </div>
      </section>

      <section className="card card-pad border border-danger-200">
        <h2 className="text-base font-semibold text-danger-700">{t("dangerZone")}</h2>
        <p className="mt-1 max-w-prose text-sm leading-relaxed text-ink-600">
          {t("deleteAccountHint")}
        </p>
        <form className="mt-4 space-y-3" onSubmit={removeAccount}>
          <label className="block max-w-sm">
            <span className="text-sm font-medium text-ink-800">
              {t("deletePasswordLabel")}
            </span>
            <input
              className="field mt-1.5"
              type="password"
              autoComplete="current-password"
              value={deletePassword}
              onChange={(event) => setDeletePassword(event.target.value)}
              placeholder={t("deletePasswordPlaceholder")}
            />
          </label>
          <button
            className="btn btn-md btn-danger"
            disabled={deleting || !deletePassword}
            type="submit"
          >
            {deleting ? t("deleting") : t("deleteButton")}
          </button>
        </form>
      </section>
    </div>
  );
}
