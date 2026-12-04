"use client";

import { useLocale, useTranslations } from "next-intl";
import { useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";

import { AuthShell } from "@/components/auth/AuthShell";
import { Link, useRouter } from "@/i18n/navigation";
import { verifyEmail } from "@/lib/api/auth";
import { userFacingApiError } from "@/lib/api/user-error";
import { useAuth } from "@/lib/auth/AuthProvider";

type State = "pending" | "ok" | "failed";

function VerifyEmailContent() {
  const params = useSearchParams();
  const router = useRouter();
  const locale = useLocale();
  const t = useTranslations("auth.verifyEmail");
  const { refresh } = useAuth();
  const token = params.get("token") ?? "";
  const [state, setState] = useState<State>("pending");
  const [message, setMessage] = useState<string | null>(null);

  useEffect(() => {
    if (!token) {
      setState("failed");
      setMessage(t("missingTokenError"));
      return;
    }
    void verifyEmail({ token })
      .then(async (res) => {
        setState("ok");
        setMessage(res.message);
        await refresh();
        setTimeout(() => router.push("/resume-agent"), 1500);
      })
      .catch((err) => {
        setState("failed");
        setMessage(userFacingApiError(err, t("errorFallback"), locale));
      });
  }, [token, refresh, router, locale, t]);

  if (state === "pending") {
    return (
      <div className="flex items-center gap-2.5" role="status">
        <svg viewBox="0 0 24 24" aria-hidden className="h-4 w-4 animate-spin text-brand-500" fill="none">
          <circle cx="12" cy="12" r="9" stroke="currentColor" strokeOpacity="0.2" strokeWidth="3" />
          <path d="M21 12a9 9 0 0 0-9-9" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
        </svg>
        <span className="text-sm text-ink-600">{t("verifying")}</span>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      <div
        className={`notice ${state === "ok" ? "notice-success" : "notice-danger"}`}
        role={state === "ok" ? "status" : "alert"}
      >
        <span>{message}</span>
      </div>
      {state === "ok" ? (
        <p className="text-xs text-ink-500">{t("redirecting")}</p>
      ) : (
        <Link href="/settings/account" className="btn btn-md btn-primary w-full">
          {t("goToSettings")}
        </Link>
      )}
    </div>
  );
}

export default function VerifyEmailPage() {
  const t = useTranslations("auth.verifyEmail");
  return (
    <AuthShell
      title={t("title")}
      subtitle={t("subtitle")}
      footer={
        <Link href="/resume-agent" className="font-medium text-brand-700 hover:text-brand-800">
          {t("backToWorkbench")}
        </Link>
      }
    >
      <Suspense fallback={<div className="skeleton h-10 w-full" />}>
        <VerifyEmailContent />
      </Suspense>
    </AuthShell>
  );
}
