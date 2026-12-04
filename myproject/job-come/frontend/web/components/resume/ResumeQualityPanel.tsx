"use client";

import { useTranslations } from "next-intl";

import type { ResumeQualityReview } from "@/lib/hooks/useResumeQualityReview";
import { ExportReviewProgress } from "./ExportReviewProgress";

type Props = {
  quality: ResumeQualityReview;
  onRegenerate: () => void;
  onEditProfile: () => void;
};

/** Content feedback belongs beside the draft, before format selection. */
export function ResumeQualityPanel({ quality, onRegenerate, onEditProfile }: Props) {
  const t = useTranslations("workbench.resume.quality");
  const { review, reviewBusy, reviewError, acknowledged, skipped, reviewProgress,
    reviewStartedAt, runReview, skipReview, setAcknowledged } = quality;
  const errors = (review?.issues ?? []).filter(
    (i) => String(i.severity ?? i.code ?? "error").toLowerCase() !== "warning",
  );
  const warnings = (review?.issues ?? []).filter(
    (i) => String(i.severity ?? i.code ?? "error").toLowerCase() === "warning",
  );
  // Three outcomes, and only one of them is a statement about the resume.
  //
  // `unavailable` means the check could not run (gateway down, model off, unreadable
  // response). The user neither caused it nor can fix it, so it is reported as "not
  // checked" rather than as a problem with their document.
  // A request that never came back is the same situation as a reviewer that could not
  // reach a verdict, so the two are handled as one state.
  const unavailable =
    review?.status === "unavailable" || review?.reviewed === false || reviewError != null;
  const clean = review != null && !unavailable && errors.length === 0;
  const diag = review?.diagnostics ?? null;
  const keywords = diag?.keyword_coverage;
  const cov = review?.coverage ?? null;
  // Only worth showing when something is actually missing; a full-coverage draft needs
  // no reassurance panel competing with the download buttons.
  const showCoverage = Boolean(cov && (cov.projects_missing || cov.dropped.length > 0));

  return (
    <div className="space-y-3">
      {/* Content review starts beside the newly generated draft. */}
      <section className="card card-pad" aria-live="polite">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 className="text-sm font-semibold text-ink-900">{t("title")}</h2>
          {review || reviewError || skipped ? (
            <button
              type="button"
              onClick={() => void runReview()}
              disabled={reviewBusy}
              className="btn btn-sm btn-ghost text-brand-700 hover:text-brand-800"
            >
              {reviewBusy ? t("checking") : t("recheck")}
            </button>
          ) : null}
        </div>
        <p className="mt-1 max-w-prose text-xs leading-relaxed text-ink-500">
          {t("intro")}
        </p>

        <div className="mt-2 flex flex-wrap gap-2">
          <button type="button" onClick={onEditProfile} className="btn btn-sm btn-secondary">{t("editFacts")}</button>
          <button type="button" onClick={onRegenerate} className="btn btn-sm btn-secondary">{t("regenerate")}</button>
        </div>

        {/* Progress is driven by server stages, never by elapsed time. */}
        {reviewBusy && !review ? (
          <ExportReviewProgress
            progress={reviewProgress}
            startedAt={reviewStartedAt}
            busy={reviewBusy}
            onSkip={skipReview}
          />
        ) : null}

        {/* An unreachable endpoint says nothing about the resume, so it is not an
            alert. Same copy family as the server-side `unavailable` verdict. */}
        {reviewError ? (
          <div className="notice notice-warn mt-3">
            <span aria-hidden className="mt-px shrink-0">ℹ</span>
            <div className="min-w-0">
              <p className="font-medium">{t("reviewErrorTitle")}</p>
              <p className="mt-0.5 text-xs leading-relaxed opacity-80">
                {t("reviewErrorBody", { error: reviewError })}
              </p>
            </div>
          </div>
        ) : null}

        {skipped && !review && !reviewError ? (
          <p className="mt-3 text-xs leading-relaxed text-ink-500">
            {t("skipped")}
          </p>
        ) : null}

        {review ? (
          <>
            <div
              className={`notice mt-3 ${
                clean ? "notice-success" : unavailable ? "notice-info" : "notice-warn"
              }`}
            >
              <span
                aria-hidden
                className={`mt-px inline-flex h-4 w-4 shrink-0 items-center justify-center rounded-full text-micro font-bold text-white ${
                  clean ? "bg-success-600" : unavailable ? "bg-ink-400" : "bg-warn-600"
                }`}
              >
                {clean ? "✓" : unavailable ? "i" : "!"}
              </span>
              <div className="min-w-0">
                <p className="font-medium">
                  {clean
                    ? t("passed")
                    : unavailable
                      ? t("unavailableTitle")
                      : t("issuesFound", { count: errors.length })}
                </p>
                {review.notes ? (
                  <p className="mt-0.5 text-xs leading-relaxed opacity-80">{review.notes}</p>
                ) : null}
                {unavailable ? (
                  <p className="mt-0.5 text-xs leading-relaxed opacity-80">
                    {t("unavailableBody")}
                  </p>
                ) : null}
              </div>
            </div>

            {/* Issues the reviewer raised about the draft. When the reviewer never ran,
                the only entries are internal diagnostics (`reviewer_unavailable` and
                friends) in English, which would read as defects in the resume. The
                notice above already explains the situation. */}
            {!unavailable && errors.length > 0 ? (
              <div className="mt-3.5">
                <p className="text-xs font-semibold text-danger-700">
                  {t("errorsHeading", { count: errors.length })}
                </p>
                <ul className="mt-2 space-y-1.5">
                  {errors.map((issue, idx) => (
                    <li
                      key={`err-${idx}`}
                      className="rounded-lg bg-danger-50/60 px-3 py-2 ring-1 ring-inset ring-danger-100"
                    >
                      {issue.field ? (
                        <span className="font-mono text-micro text-ink-500">{issue.field}</span>
                      ) : null}
                      <p className="mt-0.5 text-xs leading-relaxed text-ink-800">
                        {issue.message ?? issue.code ?? t("fallbackError")}
                      </p>
                    </li>
                  ))}
                </ul>
              </div>
            ) : null}

            {!unavailable && warnings.length > 0 ? (
              <div className="mt-3.5">
                <p className="text-xs font-semibold text-warn-700">
                  {t("warningsHeading", { count: warnings.length })}
                </p>
                <ul className="mt-2 space-y-1.5">
                  {warnings.map((issue, idx) => (
                    <li
                      key={`warn-${idx}`}
                      className="rounded-lg bg-warn-50/50 px-3 py-2 ring-1 ring-inset ring-warn-100"
                    >
                      {issue.field ? (
                        <span className="font-mono text-micro text-ink-500">{issue.field}</span>
                      ) : null}
                      <p className="mt-0.5 text-xs leading-relaxed text-ink-800">
                        {issue.message ?? issue.code ?? t("fallbackWarning")}
                      </p>
                    </li>
                  ))}
                </ul>
              </div>
            ) : null}

            {/* Two real options, both offered. Going back is the better one, which is
                why it leads -- but "download anyway" exists, because the findings can
                be wrong (merging two highlights legitimately breaks attribution) and
                only the user knows which. Acknowledging is one click, not a modal:
                the point is that the findings were seen, not that leaving is hard. */}
            {!unavailable && errors.length > 0 ? (
              <div className="mt-3.5 flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={onRegenerate}
                  className="btn btn-sm btn-primary"
                >
                  {t("regenerate")}
                </button>
                {acknowledged ? (
                  <span className="text-xs text-ink-500">{t("acknowledged")}</span>
                ) : (
                  <button
                    type="button"
                    onClick={() => setAcknowledged(true)}
                    className="btn btn-sm btn-ghost text-ink-600"
                  >
                    {t("ackButton")}
                  </button>
                )}
              </div>
            ) : null}
          </>
        ) : null}
      </section>

      {/* Screening readiness: measured, not judged. Separate from the honesty gate
          because "will a recruiter read this" and "is this true" are different
          questions, and only the second one may block a download. */}
      {diag ? (
        <section className="card card-pad">
          <h2 className="text-sm font-semibold text-ink-900">{t("diagTitle")}</h2>
          <p className="mt-1 max-w-prose text-xs leading-relaxed text-ink-500">
            {t("diagIntro")}
          </p>
          <dl className="mt-3 grid grid-cols-2 gap-2.5 sm:grid-cols-4">
            <div className="card-sunken px-3 py-2.5">
              <dt className="label-meta">{t("estimatedPages")}</dt>
              <dd className="mt-0.5 text-sm font-semibold text-ink-900">
                {t("pagesValue", { count: diag.estimated_pages })}
              </dd>
            </div>
            <div className="card-sunken px-3 py-2.5">
              <dt className="label-meta">{t("bulletCount")}</dt>
              <dd className="mt-0.5 text-sm font-semibold text-ink-900">{t("bulletCountValue", { count: diag.bullet_count })}</dd>
            </div>
            <div className="card-sunken px-3 py-2.5">
              <dt className="label-meta">{t("longestBullet")}</dt>
              <dd className="mt-0.5 text-sm font-semibold text-ink-900">
                {t("charsValue", { count: diag.longest_bullet_chars })}
              </dd>
            </div>
            <div className="card-sunken px-3 py-2.5">
              <dt className="label-meta">{t("keywordCoverage")}</dt>
              <dd className="mt-0.5 text-sm font-semibold text-ink-900">
                {keywords && keywords.total > 0
                  ? `${keywords.present}/${keywords.total}`
                  : t("noJob")}
              </dd>
            </div>
          </dl>
          {diag.notes.length > 0 ? (
            <ul className="mt-3 space-y-1.5">
              {diag.notes.map((note, idx) => (
                <li
                  key={`diag-${idx}`}
                  className="rounded-lg bg-ink-50 px-3 py-2 text-xs leading-relaxed text-ink-700"
                >
                  {note}
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-3 text-xs text-ink-500">{t("diagClean")}</p>
          )}
        </section>
      ) : null}

      {/* Content coverage. "Did the document keep my career" is the complaint users
          actually voice, and it is neither an honesty question nor a layout one, so it
          gets its own block. Advisory: merging duplicate highlights is legitimate. */}
      {showCoverage && cov ? (
        <section className="card card-pad">
          <div className="flex flex-wrap items-baseline justify-between gap-2">
            <h2 className="text-sm font-semibold text-ink-900">{t("coverageTitle")}</h2>
            <span className="badge badge-warn">
              {t("coverageBadge", { covered: cov.covered, source: cov.source_highlights })}
            </span>
          </div>
          <p className="mt-1 max-w-prose text-xs leading-relaxed text-ink-500">
            {t("coverageIntro")}
          </p>
          {cov.projects_missing ? (
            <div className="notice notice-warn mt-3">
              <span className="text-xs">
                {t("missingProjects")}
              </span>
            </div>
          ) : null}
          {cov.dropped.length > 0 ? (
            <ul className="mt-3 space-y-1.5">
              {cov.dropped.slice(0, 6).map((item, idx) => (
                <li key={`drop-${idx}`} className="card-sunken px-3 py-2">
                  <span className="label-meta">{item.where}</span>
                  <p className="mt-0.5 text-xs leading-relaxed text-ink-700">{item.text}</p>
                </li>
              ))}
            </ul>
          ) : null}
          {cov.dropped.length > 6 ? (
            <p className="mt-2 text-xs text-ink-500">
              {t("coverageMore", { count: cov.dropped.length - 6 })}
            </p>
          ) : null}
          <button
            type="button"
            onClick={onRegenerate}
            className="btn btn-sm btn-secondary mt-3"
          >
            {t("backToRegenerate")}
          </button>
        </section>
      ) : null}

    </div>
  );
}
