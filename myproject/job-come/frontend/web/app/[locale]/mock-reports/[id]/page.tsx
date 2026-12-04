"use client";

import { useLocale, useTranslations } from "next-intl";
import { useEffect, useState } from "react";

import { useParams } from "next/navigation";

import { Link } from "@/i18n/navigation";
import {
  getMockReport,
  retryMockReport,
  type MockReport,
  type MockReportQuestion,
  type MockReportSummaryItem,
} from "@/lib/api/coach";
import { useAuth } from "@/lib/auth/AuthProvider";
import { ApiError } from "@/lib/api/errors";
import { userFacingApiError } from "@/lib/api/user-error";
import { nextPoll, START, type PollStop } from "@/lib/report-poll";
import { formatDateTime } from "@/lib/datetime";

const DIMENSION_KEYS = ["structure", "relevance", "depth", "communication", "reflection"] as const;

const SEVERITY_TONE: Record<string, string> = {
  must: "badge-warn",
  suggest: "badge-neutral",
  nit: "badge-neutral",
};

function ScoreRow({ scores }: { scores: MockReportQuestion["scores"] }) {
  const t = useTranslations("workbench.mockReports");
  return (
    // Two columns on a phone: five tiles at 375px are ~66px each, and the Chinese
    // labels wrap to three lines while the numbers stop lining up.
    <dl className="grid grid-cols-2 gap-2 text-center text-xs sm:grid-cols-5">
      {DIMENSION_KEYS.map((key) => {
        const value = scores[key];
        return (
          <div key={key} className="rounded-md bg-ink-50 px-2 py-2">
            <dt className="text-ink-500">{t(`dimensions.${key}`)}</dt>
            <dd className="mt-1 text-sm font-semibold text-ink-900">
              {value == null ? t("unknown") : value}
            </dd>
          </div>
        );
      })}
    </dl>
  );
}

const TIER_TONE: Record<string, string> = {
  need_more: "badge-warn",
  targeted: "badge-warn",
  ready: "badge-brand",
  solid: "badge-success",
};

function SummaryList({ title, items }: { title: string; items: MockReportSummaryItem[] }) {
  const t = useTranslations("workbench.mockReports");
  if (items.length === 0) return null;
  return (
    <div>
      <h3 className="text-xs font-medium text-ink-500">{title}</h3>
      <ol className="mt-1.5 flex flex-col gap-2">
        {items.map((item, i) => (
          <li key={i} className="text-sm text-ink-800">
            <span className="font-medium">{i + 1}. </span>
            {item.text}
            {item.quote ? (
              <span className="mt-0.5 block text-xs text-ink-500">
                {t("quoteSaid", { quote: item.quote })}
              </span>
            ) : null}
          </li>
        ))}
      </ol>
    </div>
  );
}

/** What the report says before any detail: how it went, how ready the candidate looks, what went
 * well and what to fix first. The tier is the server's; it is a reading of this interview, not a
 * prediction of a real one. */
function Conclusion({ report }: { report: MockReport }) {
  const t = useTranslations("workbench.mockReports");
  const { readiness, summary } = report;
  if (!readiness && !summary) return null;
  return (
    <section className="card flex flex-col gap-4 p-5">
      {readiness ? (
        <div className="flex flex-col gap-1.5">
          <div className="flex flex-wrap items-center gap-2">
            <span className={`badge ${TIER_TONE[readiness.tier] ?? "badge-neutral"}`}>
              {readiness.label}
            </span>
            <h2 className="text-base font-semibold text-ink-900">{readiness.statement}</h2>
          </div>
          <ul className="flex flex-col gap-0.5 text-xs text-ink-500">
            {readiness.basis.map((line, i) => (
              <li key={i}>{line}</li>
            ))}
          </ul>
        </div>
      ) : null}
      {summary?.verdict ? <p className="text-sm leading-relaxed text-ink-800">{summary.verdict}</p> : null}
      {summary ? (
        <div className="grid gap-4 sm:grid-cols-2">
          <SummaryList title={t("strengthsTitle")} items={summary.strengths} />
          <SummaryList title={t("prioritiesTitle")} items={summary.priorities} />
        </div>
      ) : null}
      {(report.checks.rejected_quotes ?? 0) > 0 ? (
        <p className="text-xs text-ink-500">
          {t("rejectedQuotes", { count: report.checks.rejected_quotes ?? 0 })}
        </p>
      ) : null}
      {report.needs_review ? (
        <p className="text-xs text-ink-500">{t("needsReview")}</p>
      ) : null}
      <p className="text-xs text-ink-500">{t("disclaimer")}</p>
    </section>
  );
}

function QuestionBlock({ item, index }: { item: MockReportQuestion; index: number }) {
  const t = useTranslations("workbench.mockReports");
  return (
    <section className="card flex flex-col gap-3 p-5">
      <header>
        <p className="text-xs text-ink-500">{t("questionIndex", { index: index + 1 })}</p>
        <h2 className="mt-1 text-sm font-semibold text-ink-900">{item.stem || t("questionUnavailable")}</h2>
      </header>

      <div>
        <p className="text-xs font-medium text-ink-500">{t("yourAnswer")}</p>
        <p className="mt-1 whitespace-pre-wrap text-sm text-ink-800">
          {item.answer || (item.skipped ? t("skipped") : t("unanswered"))}
        </p>
      </div>

      {item.follow_ups.length > 0 && (
        <div className="flex flex-col gap-3 border-l-2 border-surface-border pl-3">
          {item.follow_ups.map((follow) => (
            <div key={follow.question_id}>
              <p className="text-xs text-ink-500">{t("followUp")}</p>
              <p className="text-sm font-medium text-ink-900">{follow.stem}</p>
              <p className="mt-1 whitespace-pre-wrap text-sm text-ink-800">
                {follow.answer || t("unanswered")}
              </p>
            </div>
          ))}
        </div>
      )}

      <ScoreRow scores={item.scores} />

      {Object.entries(item.evidence).length > 0 && (
        <ul className="flex flex-col gap-1 text-xs text-ink-600">
          {Object.entries(item.evidence).map(([key, quote]) => (
            <li key={key}>
              <span className="font-medium">
                {t("dimensionEvidence", { dimension: (DIMENSION_KEYS as readonly string[]).includes(key) ? t(`dimensions.${key}`) : key })}
              </span>
              {t("evidenceQuote", { quote })}
            </li>
          ))}
        </ul>
      )}

      {item.praise && (
        <p className="text-sm text-ink-800">
          <span className="font-medium">{t("praise")}</span>
          {item.praise}
        </p>
      )}

      {item.fixes.length > 0 && (
        <div className="flex flex-col gap-2">
          <p className="text-xs font-medium text-ink-500">{t("fixes")}</p>
          {item.fixes.map((fix, i) => (
            <div key={i} className="flex gap-2 text-sm text-ink-800">
              <span className={`badge ${SEVERITY_TONE[fix.severity] ?? "badge-neutral"} shrink-0`}>
                {t(`severity.${fix.severity}`)}
              </span>
              <span className="whitespace-pre-wrap">{fix.text}</span>
            </div>
          ))}
        </div>
      )}

      {item.reference.length > 0 && (
        <div className="flex flex-col gap-2 rounded-md bg-ink-50 p-3">
          <p className="text-xs font-medium text-ink-500">{t("referenceTitle")}</p>
          {item.reference.map((fact, i) => (
            <p key={i} className="text-sm text-ink-800">
              {fact.text}
              <span className="ml-2 text-xs text-ink-500">
                {fact.status === "sourced" && fact.source
                  ? t("sourced", { source: fact.source })
                  : t("pendingFact")}
              </span>
            </p>
          ))}
        </div>
      )}
    </section>
  );
}

export default function MockReportPage() {
  const params = useParams<{ id: string }>();
  const sessionId = params.id;
  const { context, loading: authLoading } = useAuth();
  const t = useTranslations("workbench.mockReports");
  const locale = useLocale();
  const signedIn = context?.actor === "user";
  const [report, setReport] = useState<MockReport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [pollStopped, setPollStopped] = useState<PollStop | null>(null);
  const [retrying, setRetrying] = useState(false);
  const [retryError, setRetryError] = useState<string | null>(null);

  useEffect(() => {
    if (!signedIn) return;
    let cancelled = false;
    getMockReport(sessionId)
      .then((data) => {
        if (!cancelled) setReport(data);
      })
      .catch((err) => {
        if (!cancelled) setError(userFacingApiError(err, t("loadError"), locale));
      });
    return () => {
      cancelled = true;
    };
  }, [signedIn, sessionId]);

  // A report still being generated is asked for again, one request after the last answer (never two
  // at once), more slowly while the server is struggling, and not at all once a request is refused
  // for good or the wait has gone on far too long. The page says so when it stops.
  const pending = report?.status === "pending";
  useEffect(() => {
    if (!pending) return;
    let cancelled = false;
    let timer: number | undefined;
    let state = START;
    setPollStopped(null);

    const poll = () => {
      getMockReport(sessionId)
        .then((data) => {
          if (cancelled) return;
          setReport(data);
          schedule({ ok: true });
        })
        .catch((err: unknown) => {
          if (cancelled) return;
          schedule({ ok: false, status: err instanceof ApiError ? err.status : null });
        });
    };
    const schedule = (outcome: Parameters<typeof nextPoll>[1]) => {
      const step = nextPoll(state, outcome);
      state = step.state;
      if (step.stopped) {
        setPollStopped(step.stopped);
        return;
      }
      timer = window.setTimeout(poll, step.delayMs ?? 0);
    };

    timer = window.setTimeout(poll, nextPoll(START, { ok: true }).delayMs ?? 0);
    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [pending, sessionId]);

  async function onRetry() {
    setRetrying(true);
    setRetryError(null);
    try {
      setReport(await retryMockReport(sessionId));
    } catch (err) {
      setRetryError(userFacingApiError(err, t("retryError"), locale));
    } finally {
      setRetrying(false);
    }
  }

  if (authLoading) return <p className="text-sm text-ink-500">{t("loading")}</p>;
  if (!signedIn) {
    return (
      <div className="card bg-sheen mx-auto max-w-md px-6 py-10 text-center">
        <p className="text-sm text-ink-600">
          {t("loginPrefix")}{" "}
          <Link className="font-medium text-brand-700 hover:text-brand-800" href="/auth/login">
            {t("loginLink")}
          </Link>{" "}
          {t("loginSuffix")}
        </p>
      </div>
    );
  }
  if (error) return <p className="text-sm text-ink-600">{error}</p>;
  if (!report) return <p className="text-sm text-ink-500">{t("loadingReport")}</p>;
  if (report.status !== "ready") {
    return (
      <div className="card mx-auto max-w-2xl p-6" aria-live="polite">
        <p className="text-sm font-medium text-ink-900">
          {report.status === "pending"
            ? t("statusPending")
            : report.status === "failed"
              ? t("statusFailed")
              : t("statusUnavailable")}
        </p>
        <p className="mt-1 text-sm text-ink-700">{report.message ?? t("unavailableFallback")}</p>
        {report.status === "pending" && !pollStopped ? (
          <p className="mt-1 text-xs text-ink-500">{t("autoRefresh")}</p>
        ) : null}
        {report.status === "pending" && pollStopped ? (
          <p className="mt-1 text-xs text-ink-500">
            {pollStopped === "rejected" ? t("pollRejected") : t("pollTimeout")}
          </p>
        ) : null}
        {report.status === "failed" && !report.can_retry ? (
          <p className="mt-1 text-xs text-ink-500">{t("retryExhausted")}</p>
        ) : null}
        {retryError ? (
          <p className="notice notice-danger mt-3 text-xs" role="alert">
            {retryError}
          </p>
        ) : null}
        <div className="mt-4 flex flex-wrap gap-2">
          {report.status === "failed" && report.can_retry ? (
            <button
              type="button"
              disabled={retrying}
              onClick={() => void onRetry()}
              className="btn btn-primary btn-sm"
            >
              {retrying ? t("retrying") : t("retry")}
            </button>
          ) : null}
          <Link className="btn btn-secondary btn-sm inline-flex" href="/coach-agent">
            {t("backToCoach")}
          </Link>
        </div>
      </div>
    );
  }

  const averages = DIMENSION_KEYS.map((key) => ({
    key,
    label: t(`dimensions.${key}`),
    value: report.overall[key],
  }));

  return (
    <div className="mx-auto flex w-full max-w-4xl flex-col gap-5">
      <header className="flex flex-col gap-2">
        <h1 className="text-lg font-semibold text-ink-900">{t("title")}</h1>
        <p className="text-xs text-ink-500">{t("reviewNotice")}</p>
        <p className="text-xs text-ink-500">
          {t("metaLine", {
            style: report.style ? t(`style.${report.style}`) : t("style.standard"),
            ended: report.ended_reason ? t(`ended.${report.ended_reason}`) : "—",
            time: formatDateTime(report.started_at, locale),
          })}
        </p>
      </header>

      <Conclusion report={report} />

      <section className="card p-5">
        <h2 className="text-sm font-semibold text-ink-900">{t("scoresTitle")}</h2>
        <dl className="mt-3 grid grid-cols-2 gap-2 text-center sm:grid-cols-5">
          {averages.map((item) => (
            <div key={item.key} className="rounded-md bg-ink-50 px-2 py-3">
              <dt className="text-xs text-ink-500">{item.label}</dt>
              <dd className="mt-1 text-lg font-semibold text-ink-900">
                {item.value == null ? "—" : item.value}
              </dd>
            </div>
          ))}
        </dl>
        <p className="mt-2 text-xs text-ink-500">{t("scoreFootnote")}</p>
        {(report.checks.rejected_evidence ?? 0) > 0 && (
          <p className="mt-3 text-xs text-ink-500">
            {t("rejectedEvidence", { count: report.checks.rejected_evidence ?? 0 })}
          </p>
        )}
        {(report.checks.pending_facts ?? 0) > 0 && (
          <p className="mt-1 text-xs text-ink-500">
            {t("pendingFacts", { count: report.checks.pending_facts ?? 0 })}
          </p>
        )}
      </section>

      {report.trend && report.trend.first_five != null && report.trend.last_five != null ? (
        <section className="card p-5">
          <h2 className="text-sm font-semibold text-ink-900">{t("trendTitle")}</h2>
          <p className="mt-2 text-sm text-ink-800">
            {t("trendLine", { first: report.trend.first_five, last: report.trend.last_five })}
            <span className="ml-1 text-ink-500">
              {report.trend.last_five - report.trend.first_five >= 1
                ? t("trendUp")
                : report.trend.last_five - report.trend.first_five <= -1
                  ? t("trendDown")
                  : t("trendFlat")}
            </span>
          </p>
        </section>
      ) : null}

      {report.coverage && report.coverage.total > 0 ? (
        <section className="card p-5">
          <h2 className="text-sm font-semibold text-ink-900">{t("coverageTitle")}</h2>
          <p className="mt-2 text-sm text-ink-800">
            {t("coverageLine", {
              total: report.coverage.total,
              asked: report.coverage.asked,
              meet: report.coverage.meet,
            })}
          </p>
        </section>
      ) : null}

      {report.suggestions.length > 0 ? (
        <section className="card flex flex-col gap-3 p-5">
          <h2 className="text-sm font-semibold text-ink-900">{t("suggestionsTitle")}</h2>
          {report.suggestions.map((item) => (
            <div key={item.dimension} className="flex flex-col gap-1 rounded-md bg-ink-50 p-3">
              <p className="text-sm font-medium text-ink-900">
                {t("suggestionMeta", { label: item.label, average: item.average })}
              </p>
              <p className="text-sm text-ink-800">{t("practiceLine", { practice: item.practice })}</p>
              {item.question_id ? (
                <Link
                  href={`/bank/${encodeURIComponent(item.question_id)}`}
                  className="text-xs font-medium text-brand-700 hover:text-brand-800"
                >
                  {t("backToQuestion")}
                </Link>
              ) : null}
            </div>
          ))}
        </section>
      ) : null}

      {report.brief ? (
        <p className="text-xs text-ink-500">{t("briefFootnote")}</p>
      ) : (
        report.questions.map((item, index) => (
          <QuestionBlock key={item.question_id} item={item} index={index} />
        ))
      )}
    </div>
  );
}
