"use client";

import { useTranslations } from "next-intl";
import { Suspense } from "react";
import { useSearchParams } from "next/navigation";

import { Link } from "@/i18n/navigation";

import { AgentWorkbench } from "@/components/agent/AgentWorkbench";
import { EmailVerificationBanner } from "@/components/auth/EmailVerificationBanner";
import { IconArrowRight, IconCheck } from "@/components/ui/Icon";
import { useAuth } from "@/lib/auth/AuthProvider";

function ApplyAgentInner() {
  const { context, loading } = useAuth();
  const t = useTranslations("workbench.apply");
  const steps = t.raw("steps") as string[];
  const boundaries = t.raw("boundaries") as string[];
  const searchParams = useSearchParams();
  const profileId = context?.active_profile_id ?? null;
  const jobId = searchParams.get("job_id");

  return (
    <div className="flex min-h-0 flex-1 flex-col space-y-3">
      <EmailVerificationBanner />
      {loading ? <p className="text-sm text-ink-500">{t("loading")}</p> : null}

      <AgentWorkbench
        pageKey={`apply-agent-${jobId ?? "general"}`}
        title={t("title")}
        subtitle={jobId ? t("subtitleJob") : t("subtitleGeneral")}
        profileId={profileId}
        jobId={jobId}
        roleId="apply-pipeline"
        disabled={context?.actor !== "user"}
        placeholder={t("placeholder")}
      >
        <div className="space-y-4">
          <section className="card card-pad">
            <h2 className="text-sm font-semibold text-ink-900">{t("pipelineTitle")}</h2>
            <ol className="mt-3 space-y-2">
              {steps.map((step, i) => (
                <li key={step} className="flex gap-2.5 text-sm text-ink-700">
                  <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-brand-50 text-micro font-semibold tabular-nums text-brand-700 ring-1 ring-inset ring-brand-100">
                    {i + 1}
                  </span>
                  <span className="leading-relaxed">{step}</span>
                </li>
              ))}
            </ol>
          </section>

          {!jobId ? (
            <section className="card-sunken bg-sheen card-pad">
              <p className="text-sm font-medium text-ink-800">{t("noJobTitle")}</p>
              <p className="mt-1 text-sm leading-relaxed text-ink-600">{t("noJobDescription")}</p>
              <Link href="/jobs" className="btn btn-sm btn-primary mt-3">
                {t("goAddJob")}
                <IconArrowRight className="h-3.5 w-3.5" />
              </Link>
            </section>
          ) : null}

          <section className="card-sunken card-pad">
            <p className="label-meta">{t("boundary")}</p>
            <ul className="mt-2 space-y-1.5">
              {boundaries.map((item) => (
                <li key={item} className="flex gap-2 text-sm text-ink-600">
                  <IconCheck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-success-600" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </section>
        </div>
      </AgentWorkbench>
    </div>
  );
}

export default function ApplyAgentPage() {
  const t = useTranslations("workbench.apply");
  return (
    <Suspense fallback={<p className="text-sm text-ink-500">{t("loading")}</p>}>
      <ApplyAgentInner />
    </Suspense>
  );
}
