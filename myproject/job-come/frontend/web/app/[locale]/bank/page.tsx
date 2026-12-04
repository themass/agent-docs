"use client";

import { useTranslations } from "next-intl";
import { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";

import { Link } from "@/i18n/navigation";

import { PageHeader } from "@/components/layout/PageHeader";
import { EmptyState } from "@/components/ui/EmptyState";
import { IconArrowRight, IconBookmark, IconSpark } from "@/components/ui/Icon";
import { searchBank, type QuestionSummary } from "@/lib/api/coach";
import { userFacingApiError } from "@/lib/api/user-error";
import { useAuth } from "@/lib/auth/AuthProvider";
import { questionTypeLabel } from "@/lib/question-types";

/** Score colour only at the ends; a 6/10 is not worth a colour. */
function scoreBadge(score: number): string {
  if (score >= 8) return "badge badge-success";
  if (score <= 4) return "badge badge-warn";
  return "badge badge-neutral";
}

function BankInner() {
  const { context } = useAuth();
  const t = useTranslations("workbench.bank");
  const searchParams = useSearchParams();
  const profileId = context?.active_profile_id;
  const jobId = searchParams.get("job_id");
  const [query, setQuery] = useState("");
  const [items, setItems] = useState<QuestionSummary[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!profileId) return;
    setLoading(true);
    void searchBank(profileId, { query, job_id: jobId ?? undefined, limit: 30 })
      .then((res) => {
        setItems(res.questions);
        setError(null);
      })
      .catch((err) => setError(userFacingApiError(err, t("loadError"))))
      .finally(() => setLoading(false));
  }, [profileId, query, jobId]);

  return (
    <div className="mx-auto w-full max-w-4xl space-y-section">
      <PageHeader
        eyebrow={t("eyebrow")}
        title={t("title")}
        description={t("description")}
        actions={
          jobId ? (
            <Link href="/bank" className="btn btn-sm btn-secondary">
              {t("viewAll")}
            </Link>
          ) : null
        }
      />

      {jobId ? (
        <p className="notice notice-info">
          <IconBookmark className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{t("jobFilter")}</span>
        </p>
      ) : null}

      {!profileId ? (
        <EmptyState
          icon={<IconSpark />}
          title={t("profileEmptyTitle")}
          description={t("profileEmptyDescription")}
          action={
            <Link href="/resume-agent" className="btn btn-md btn-primary">
              {t("goUpload")}
              <IconArrowRight className="h-4 w-4" />
            </Link>
          }
        />
      ) : (
        <>
          <div className="relative max-w-md">
            <svg
              className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-400"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth={1.8}
              strokeLinecap="round"
              aria-hidden
            >
              <path d="m21 21-5.197-5.197m0 0A7.5 7.5 0 1 0 5.196 5.196a7.5 7.5 0 0 0 10.607 10.607Z" />
            </svg>
            <input
              className="field pl-9"
              placeholder={t("searchPlaceholder")}
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              aria-label={t("searchAria")}
            />
          </div>

          {error ? (
            <p className="notice notice-danger" role="alert">
              {error}
            </p>
          ) : null}

          {loading && items.length === 0 ? (
            <ul className="space-y-2">
              {[0, 1, 2].map((i) => (
                <li key={i} className="card card-pad">
                  <div className="skeleton h-4 w-3/4" />
                  <div className="skeleton mt-2.5 h-3 w-40" />
                </li>
              ))}
            </ul>
          ) : items.length === 0 ? (
            <EmptyState
              icon={<IconBookmark />}
              title={query ? t("noMatchTitle") : t("emptyTitle")}
              description={
                query
                  ? t("noMatchDescription")
                  : t("emptyDescription")
              }
              action={
                query ? (
                  <button type="button" className="btn btn-sm btn-secondary" onClick={() => setQuery("")}>
                    {t("clearSearch")}
                  </button>
                ) : (
                  <>
                    <Link href="/coach-agent" className="btn btn-sm btn-primary">
                      {t("goMock")}
                    </Link>
                    <Link href="/interviews" className="btn btn-sm btn-secondary">
                      {t("recordReal")}
                    </Link>
                  </>
                )
              }
            />
          ) : (
            <ul className="space-y-2">
              {items.map((q) => (
                <li key={q.id} className="card card-pad transition hover:shadow-raised">
                  <div className="flex flex-wrap items-start justify-between gap-x-4 gap-y-2">
                    <Link
                      href={`/bank/${q.id}`}
                      className="min-w-0 flex-1 text-sm font-medium leading-snug text-ink-900 hover:text-brand-700"
                    >
                      {q.stem}
                    </Link>
                    <Link
                      href={`/coach-agent?${new URLSearchParams({
                        ...(q.job_id || jobId ? { job_id: q.job_id || jobId || "" } : {}),
                        practice: q.id,
                      }).toString()}`}
                      className="btn btn-sm btn-secondary shrink-0"
                    >
                      {t("practiceAgain")}
                    </Link>
                  </div>
                  <p className="mt-2 flex flex-wrap items-center gap-1.5">
                    {q.company ? <span className="badge badge-neutral">{q.company}</span> : null}
                    <span className="badge badge-brand">
                      {questionTypeLabel(q.question_type, t)}
                    </span>
                    <span className="text-micro text-ink-500">{t("practiced", { count: q.attempt_count })}</span>
                    {q.best_score != null ? (
                      <span className={`${scoreBadge(q.best_score)} tabular-nums`}>
                        {t("bestScore", { score: q.best_score })}
                      </span>
                    ) : null}
                  </p>
                </li>
              ))}
            </ul>
          )}
        </>
      )}
    </div>
  );
}

export default function BankPage() {
  const t = useTranslations("workbench.bank");
  return (
    <Suspense fallback={<p className="text-sm text-ink-500">{t("loading")}</p>}>
      <BankInner />
    </Suspense>
  );
}
