"use client";

import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";

import { Link } from "@/i18n/navigation";

import { EmailVerificationBanner } from "@/components/auth/EmailVerificationBanner";
import { RequirementEvidenceList } from "@/components/job/RequirementEvidenceList";
import { PageHeader } from "@/components/layout/PageHeader";
import { EmptyState } from "@/components/ui/EmptyState";
import { IconArrowRight, IconInbox, IconSpark, IconTarget, IconWarn } from "@/components/ui/Icon";
import {
  listJobs,
  parseJob,
  parseJobUrl,
  scoreFit,
  type FitScore,
  type Job,
} from "@/lib/api/jobs";
import { userFacingApiError } from "@/lib/api/user-error";
import { withFit } from "@/lib/job-fit";
import { useAuth } from "@/lib/auth/AuthProvider";

/** Recommendation drives the badge tone; score alone is too noisy to colour on. */
const REC_BADGE: Record<string, string> = {
  go: "badge badge-success",
  caution: "badge badge-warn",
  no: "badge badge-neutral",
};

type IngestMode = "url" | "text";

export default function JobsPage() {
  const { context } = useAuth();
  const t = useTranslations("workbench.jobs");
  const profileId = context?.active_profile_id ?? null;
  const [mode, setMode] = useState<IngestMode>("url");
  const [url, setUrl] = useState("");
  const [dynamicRead, setDynamicRead] = useState(false);
  const [raw, setRaw] = useState("");
  const [busy, setBusy] = useState(false);
  const [scoringId, setScoringId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [active, setActive] = useState<{ job: Job; fit: FitScore | null } | null>(null);

  useEffect(() => {
    if (!profileId) return;
    void listJobs(profileId).then(setJobs).catch(() => setJobs([]));
  }, [profileId]);

  async function ingest(kind: IngestMode) {
    if (!profileId) return;
    setBusy(true);
    setError(null);
    try {
      const job =
        kind === "url"
          ? await parseJobUrl(profileId, url.trim(), dynamicRead)
          : await parseJob(profileId, raw.trim());
      // The job is saved by now. It goes into the list before scoring, so a failed or interrupted
      // score leaves the job there to be scored again, not lost.
      setJobs((prev) => [job, ...prev.filter((j) => j.id !== job.id)]);
      const fit = await scoreFit(profileId, job.id);
      const merged = withFit(job, fit);
      setActive({ job: merged, fit });
      setJobs((prev) => [merged, ...prev.filter((j) => j.id !== merged.id)]);
    } catch (err) {
      const msg = userFacingApiError(err, t("parseError"));
      setError(
        kind === "url"
          ? `${msg}${t("urlHintSuffix")}`
          : msg,
      );
    } finally {
      setBusy(false);
    }
  }

  /** Scores a job that is already saved (its score was never filled in, or it failed). */
  async function scoreSaved(job: Job) {
    if (!profileId) return;
    setScoringId(job.id);
    setError(null);
    try {
      const fit = await scoreFit(profileId, job.id);
      setJobs((prev) => prev.map((j) => (j.id === job.id ? withFit(j, fit) : j)));
    } catch (err) {
      setError(userFacingApiError(err, t("scoreError")));
    } finally {
      setScoringId(null);
    }
  }

  const canSubmit = mode === "url" ? url.trim().length >= 8 : raw.trim().length >= 20;

  return (
    <div className="mx-auto w-full max-w-4xl space-y-section">
      <EmailVerificationBanner />
      <PageHeader
        eyebrow={t("eyebrow")}
        title={t("title")}
        description={t("description")}
      />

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
          <section className="card overflow-hidden">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-surface-border px-4 py-3 sm:px-5">
              <div className="min-w-0">
                <h2 className="text-sm font-semibold text-ink-900">{t("addJobTitle")}</h2>
                <p className="mt-0.5 text-xs text-ink-500">{t("addJobDescription")}</p>
              </div>
              <div className="segment">
                <button
                  type="button"
                  onClick={() => setMode("url")}
                  className={`segment-item ${mode === "url" ? "segment-item-active" : ""}`}
                >
                  {t("modeUrl")}
                </button>
                <button
                  type="button"
                  onClick={() => setMode("text")}
                  className={`segment-item ${mode === "text" ? "segment-item-active" : ""}`}
                >
                  {t("modeText")}
                </button>
              </div>
            </div>

            <div className="space-y-3 px-4 py-4 sm:px-5">
              {mode === "url" ? (
                <>
                  <input
                    value={url}
                    onChange={(e) => setUrl(e.target.value)}
                    placeholder="https://"
                    className="field"
                    aria-label={t("urlAria")}
                  />
                  <label className="flex items-start gap-2 text-xs text-ink-600">
                    <input
                      type="checkbox"
                      checked={dynamicRead}
                      disabled={busy}
                      onChange={(event) => setDynamicRead(event.target.checked)}
                      className="mt-0.5 h-3.5 w-3.5 rounded border-surface-border-strong text-brand-600"
                    />
                    <span>
                      {t("dynamicRead")}
                      <span className="text-ink-500">{t("dynamicReadNote")}</span>
                    </span>
                  </label>
                </>
              ) : (
                <textarea
                  value={raw}
                  onChange={(e) => setRaw(e.target.value)}
                  rows={9}
                  className="field resize-y font-normal"
                  placeholder={t("textPlaceholder")}
                  aria-label={t("textAria")}
                />
              )}

              <div className="flex flex-wrap items-center gap-3">
                <button
                  type="button"
                  disabled={busy || !canSubmit}
                  onClick={() => void ingest(mode)}
                  className="btn btn-md btn-primary"
                >
                  {busy ? (
                    <>
                      <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-white/35 border-t-white" />
                      {t("parsing")}
                    </>
                  ) : (
                    <>
                      <IconTarget className="h-4 w-4" />
                      {mode === "url" ? t("submitUrl") : t("submitText")}
                    </>
                  )}
                </button>
                {!canSubmit && !busy ? (
                  <span className="text-xs text-ink-500">
                    {mode === "url" ? t("urlIncomplete") : t("textTooShort")}
                  </span>
                ) : null}
              </div>

              {error ? (
                <p className="notice notice-danger" role="alert">
                  <IconWarn className="mt-0.5 h-4 w-4 shrink-0" />
                  <span>{error}</span>
                </p>
              ) : null}
            </div>
          </section>

          {active ? <FitCard job={active.job} fit={active.fit} /> : null}

          <section className="space-y-3">
            <div className="flex items-baseline justify-between gap-3">
              <h2 className="text-sm font-semibold text-ink-800">{t("savedTitle")}</h2>
              {jobs.length ? (
                <span className="text-xs text-ink-500">{t("savedCount", { count: jobs.length })}</span>
              ) : null}
            </div>
            {jobs.length === 0 ? (
              <EmptyState
                compact
                icon={<IconInbox />}
                title={t("emptyJobsTitle")}
                description={t("emptyJobsDescription")}
              />
            ) : (
              <ul className="space-y-2">
                {jobs.map((job) => (
                  <li key={job.id} className="card card-pad transition hover:shadow-raised">
                    <div className="flex flex-wrap items-start justify-between gap-x-4 gap-y-2">
                      <div className="min-w-0">
                        <p className="truncate text-sm font-medium text-ink-900">
                          {job.company} · {job.title}
                        </p>
                        <p className="mt-1 flex flex-wrap items-center gap-2 text-xs text-ink-500">
                          {job.fit_score != null ? (
                            <span className="badge badge-neutral tabular-nums">
                              {t("fitScore", { score: job.fit_score })}
                            </span>
                          ) : (
                            <span className="flex items-center gap-2">
                              <span className="badge badge-neutral">{t("unscored")}</span>
                              <button
                                type="button"
                                disabled={scoringId !== null}
                                onClick={() => void scoreSaved(job)}
                                className="btn btn-sm btn-secondary"
                              >
                                {scoringId === job.id ? t("scoring") : t("score")}
                              </button>
                            </span>
                          )}
                          {job.fit_recommendation ? (
                            <span className={REC_BADGE[job.fit_recommendation] ?? "badge badge-neutral"}>
                              {t(`rec.${job.fit_recommendation}`)}
                            </span>
                          ) : null}
                        </p>
                      </div>
                      <Link
                        href={`/resume-agent?job_id=${encodeURIComponent(job.id)}`}
                        className="btn btn-sm btn-secondary shrink-0"
                      >
                        {t("optimizeForJob")}
                        <IconArrowRight className="h-3.5 w-3.5" />
                      </Link>
                    </div>
                    {job.provenance ? (
                      <p className="mt-2.5 break-all border-t border-surface-border pt-2.5 text-micro text-ink-500">
                        {t("provenance", {
                          url: job.provenance.final_url,
                          time: job.provenance.fetched_at,
                          method: job.provenance.method === "browser" ? t("provenanceDynamic") : t("provenanceStatic"),
                        })}
                        <span className="text-ink-500">{t("untrustedNote")}</span>
                      </p>
                    ) : null}
                  </li>
                ))}
              </ul>
            )}
          </section>
        </>
      )}
    </div>
  );
}


function FitCard({ job, fit }: { job: Job; fit: FitScore | null }) {
  const t = useTranslations("workbench.jobs");
  const rec = fit?.recommendation ?? job.fit_recommendation;
  const score = fit?.score ?? job.fit_score ?? null;
  const hints = fit?.elevate_hints?.length ? fit.elevate_hints : job.elevate_hints ?? [];
  const gaps = fit?.gaps?.length ? fit.gaps : job.fit_gaps;
  const summary = fit?.summary ?? job.fit_summary;
  const evidenceVersion = fit?.evidence_profile_version ?? job.evidence_profile_version;
  const evidence = fit?.requirement_evidence ?? job.requirement_evidence ?? [];

  return (
    <section className="card bg-sheen animate-fade-up overflow-hidden">
      <div className="flex flex-wrap items-start justify-between gap-x-6 gap-y-3 border-b border-surface-border px-4 py-4 sm:px-5">
        <div className="min-w-0">
          <p className="label-meta">{t("justEvaluated")}</p>
          <h2 className="mt-1 text-lg font-semibold tracking-tight text-ink-900">
            {job.company} · {job.title}
          </h2>
          {rec ? (
            <p className="mt-1.5">
              <span className={REC_BADGE[rec] ?? "badge badge-neutral"}>
                {t(`rec.${rec}`)}
              </span>
            </p>
          ) : null}
        </div>
        <div className="shrink-0 text-right">
          <p className="label-meta">{t("matchLabel")}</p>
          <p className="text-4xl font-semibold tabular-nums tracking-tight text-brand-700">
            {score ?? "—"}
          </p>
        </div>
      </div>

      <div className="space-y-4 px-4 py-4 sm:px-5">
        {summary ? <p className="max-w-prose text-sm leading-relaxed text-ink-700">{summary}</p> : null}

        {fit?.legitimacy === "suspicious" ? (
          <p className="notice notice-warn">
            <IconWarn className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{t("suspicious")}</span>
          </p>
        ) : null}

        <div className="grid gap-4 sm:grid-cols-2">
          {gaps.length ? (
            <div className="card-sunken card-pad">
              <p className="label-meta">{t("gaps")}</p>
              <ul className="mt-2 space-y-1.5">
                {gaps.map((g) => (
                  <li key={g} className="flex gap-2 text-sm text-ink-700">
                    <span className="mt-[0.45rem] h-1 w-1 shrink-0 rounded-full bg-warn-600" />
                    <span>{g}</span>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
          {hints.length ? (
            <div className="card-sunken card-pad">
              <p className="label-meta">{t("elevateDirections")}</p>
              <p className="mt-1 text-micro text-ink-500">{t("elevateHint")}</p>
              <ul className="mt-2 space-y-1.5">
                {hints.map((h) => (
                  <li key={h} className="flex gap-2 text-sm text-ink-700">
                    <span className="mt-[0.45rem] h-1 w-1 shrink-0 rounded-full bg-brand-500" />
                    <span>{h}</span>
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
        </div>

        <RequirementEvidenceList items={evidence} profileVersion={evidenceVersion} />

        <div className="flex flex-wrap items-center gap-3 pt-1">
          <Link
            href={`/resume-agent?job_id=${encodeURIComponent(job.id)}`}
            className="btn btn-md btn-primary-emphasis"
          >
            {t("optimizeResumeForJob")}
            <IconArrowRight className="h-4 w-4" />
          </Link>
          <p className="text-xs text-ink-500">
            {t("boardPrefix")}
            <Link href="/applications" className="font-medium text-brand-700 hover:text-brand-800">
              {t("boardLink")}
            </Link>
            {t("boardSuffix")}
          </p>
        </div>
      </div>
    </section>
  );
}
