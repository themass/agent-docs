"use client";

import { useLocale, useTranslations } from "next-intl";
import { useEffect, useState } from "react";

import { MembershipDialog } from "@/components/membership/MembershipDialog";
import { ApiError } from "@/lib/api/errors";
import { getMembership, type Membership } from "@/lib/api/membership";
import {
  exportProfile,
  type ExportFormat,
  type ResumeTrack,
} from "@/lib/api/resume";
import { userFacingExportError } from "@/lib/api/user-error";
import { formatDateTime } from "@/lib/datetime";
import type { ResumeQualityReview } from "@/lib/hooks/useResumeQualityReview";
import { ExportReviewProgress } from "./ExportReviewProgress";

type Props = {
  quality: ResumeQualityReview;
  profileId: string;
  canExport: boolean;
  locale: ResumeTrack;
  elevationLevel: "conservative" | "standard" | "elevated";
  draftId: string | null;
  onExported?: () => void;
  onBackToElevate?: () => void;
};

type FormatCard = {
  id: ExportFormat;
  primary?: boolean;
};

const FORMATS: FormatCard[] = [
  { id: "pdf", primary: true },
  { id: "docx" },
  { id: "html" },
];

type DoneFile = { format: ExportFormat; url: string };

/**
 * Step 4. Reuse the optimization verdict and download; never launch a second check.
 * No content editing here; wording changes belong to step 3.
 */
export function ResumeExportStep({
  quality,
  profileId,
  canExport,
  locale,
  elevationLevel,
  draftId,
  onExported,
  onBackToElevate,
}: Props) {
  const t = useTranslations("workbench.resume.export");
  const intlLocale = useLocale();
  const { review, reviewBusy, reviewError, acknowledged, skipped, skipReview, setAcknowledged } = quality;
  const [busyFormat, setBusyFormat] = useState<ExportFormat | null>(null);
  const [exportError, setExportError] = useState<string | null>(null);
  const [downloadNotice, setDownloadNotice] = useState<string | null>(null);
  const [files, setFiles] = useState<DoneFile[]>([]);
  const [membership, setMembership] = useState<Membership | null>(null);
  const [quotaDialogOpen, setQuotaDialogOpen] = useState(false);
  useEffect(() => {
    setFiles([]);
    setExportError(null);
  }, [profileId, locale, elevationLevel, draftId]);
  useEffect(() => {
    if (canExport) void refreshMembership();
  }, [canExport]);

  const formatLabel = (format: ExportFormat) => t(`formats.${format}.label`);

  async function refreshMembership() {
    try {
      setMembership(await getMembership());
    } catch {
      setMembership(null);
    }
  }

  async function runExport(format: ExportFormat) {
    // The free download is a single lifetime allowance: make the user choose before it is spent.
    if (membership?.free_download_available && membership.tier !== "admin") {
      const formatName = formatLabel(format);
      if (!window.confirm(t("confirmFreeDownload", { format: formatName }))) {
        return;
      }
    }
    setBusyFormat(format);
    setExportError(null);
    setDownloadNotice(null);
    try {
      const job = await exportProfile(profileId, format, {
        locale,
        elevationLevel,
        draftId: draftId ?? undefined,
      });
      if (job.download_url) {
        setFiles((prev) => [
          { format, url: job.download_url as string },
          ...prev.filter((f) => f.format !== format),
        ]);
        onExported?.();
        setDownloadNotice(t("generatedNotice", { format: formatLabel(format) }));
        void refreshMembership();
      } else {
        setExportError(job.error_message ?? t("exportIncomplete", { status: job.status }));
      }
    } catch (err) {
      if (err instanceof ApiError && err.code === "download_quota_exhausted") {
        setQuotaDialogOpen(true);
        void refreshMembership();
      } else {
        setExportError(userFacingExportError(err, intlLocale));
      }
    } finally {
      setBusyFormat(null);
    }
  }

  if (!canExport) {
    return (
      <div className="card bg-sheen px-6 py-12 text-center">
        <p className="text-base font-semibold text-ink-900">{t("loginTitle")}</p>
        <p className="mx-auto mt-1.5 max-w-prose text-sm leading-relaxed text-ink-500">
          {t("loginBody")}
        </p>
      </div>
    );
  }

  if (!draftId) {
    return (
      <div className="card bg-sheen px-6 py-12 text-center">
        <p className="text-base font-semibold text-ink-900">{t("noDraftTitle")}</p>
        <p className="mx-auto mt-1.5 max-w-prose text-sm leading-relaxed text-ink-500">
          {t("noDraftBody")}
        </p>
        <button type="button" onClick={onBackToElevate} className="btn btn-md btn-primary mt-5">
          {t("backToElevate")}
        </button>
      </div>
    );
  }

  const errors = (review?.issues ?? []).filter(
    (i) => String(i.severity ?? i.code ?? "error").toLowerCase() !== "warning",
  );
  // What this file *is*, as opposed to how good it reads. These two need no model, so
  // they are shown even when the reviewer produced no verdict -- an unavailable
  // reviewer is precisely when "the writer never ran" would otherwise go unmentioned,
  // and a failed optimization downloads under the same filename as a successful one.
  const DELIVERY_CODES = ["generation_not_optimized", "placeholder_bullet"];
  const deliveryIssues = (review?.issues ?? []).filter((i) =>
    DELIVERY_CODES.includes(String(i.code ?? "")),
  );
  const unavailable = review?.status === "unavailable" || review?.reviewed === false || reviewError != null;
  // A delivery finding keeps this out of "直接选择格式下载": the headline must not say the
  // document is fine while a warning underneath says the AI writer never ran.
  const clean =
    review != null && !unavailable && errors.length === 0 && deliveryIssues.length === 0;
  const needsAck = !unavailable && errors.length > 0 && !acknowledged;
  const settled = !reviewBusy || review != null || reviewError != null || skipped;
  const downloadable = settled && !needsAck;

  const reviewSummary = reviewBusy
    ? t("reviewRunning")
    : clean
      ? t("reviewClean")
      : unavailable || skipped
        ? t("reviewIncomplete")
        : errors.length
          ? t("reviewPending", { count: errors.length })
          : t("reviewNotRun");

  return (
    <div className="space-y-3">
      {/* What exactly is about to leave the building. */}
      <section className="card card-pad">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="min-w-0">
            <h2 className="text-sm font-semibold text-ink-900">{t("upcoming")}</h2>
            <div className="mt-1.5 flex flex-wrap items-center gap-1.5">
              <span className="badge badge-neutral">{t(`tracks.${locale}`)}</span>
              <span className="badge badge-brand">
                {t("levelBadge", { level: t(`levels.${elevationLevel}`) })}
              </span>
            </div>
          </div>
          <button type="button" onClick={onBackToElevate} className="btn btn-sm btn-secondary">
            {t("editContent")}
          </button>
        </div>
      </section>

      <section className="card card-pad" aria-live="polite">
        <h2 className="text-sm font-semibold text-ink-900">{t("reviewTitle")}</h2>
        <p className="mt-2 text-xs leading-relaxed text-ink-600">{reviewSummary}</p>
        {reviewBusy && !review ? (
          <ExportReviewProgress
            progress={quality.reviewProgress}
            startedAt={quality.reviewStartedAt}
            busy={reviewBusy}
          />
        ) : null}
        {deliveryIssues.length > 0 ? (
          <div className="notice notice-warn mt-2" role="status">
            <ul className="space-y-1 text-xs leading-relaxed">
              {deliveryIssues.map((issue, i) => <li key={i}>{issue.message}</li>)}
            </ul>
          </div>
        ) : null}
        {errors.length > 0 && !unavailable ? (
          <ul className="mt-2 space-y-1 text-xs text-warn-700">
            {errors.map((issue, i) => <li key={i}>{issue.message}</li>)}
          </ul>
        ) : null}
        <div className="mt-3 flex flex-wrap gap-2">
          <button type="button" onClick={onBackToElevate} className="btn btn-sm btn-secondary">{t("viewDetails")}</button>
          {reviewBusy ? <button type="button" onClick={skipReview} className="btn btn-sm btn-ghost">{t("stopWaiting")}</button> : null}
          {needsAck ? <button type="button" onClick={() => setAcknowledged(true)} className="btn btn-sm btn-ghost">{t("ackDownload")}</button> : null}
        </div>
      </section>

      {/* Download. Only ever waits on the user reading the findings -- never on the
          check succeeding. An unavailable reviewer leaves this fully enabled. */}
      {membership ? (
        <DownloadQuotaNotice membership={membership} onUpgrade={() => setQuotaDialogOpen(true)} />
      ) : null}
      <section className={`card card-pad transition ${downloadable ? "" : "opacity-60"}`}>
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 className="text-sm font-semibold text-ink-900">{t("chooseFormat")}</h2>
          {needsAck ? (
            <span className="badge badge-warn">{t("ackHint", { count: errors.length })}</span>
          ) : !settled ? (
            <span className="badge badge-neutral">{t("reviewInProgress")}</span>
          ) : (
            <span className="text-xs text-ink-500">{t("formatsSame")}</span>
          )}
        </div>

        <div className="mt-3.5 grid gap-2.5 sm:grid-cols-3">
          {FORMATS.map((fmt) => {
            const done = files.find((f) => f.format === fmt.id);
            const busy = busyFormat === fmt.id;
            return (
              <div
                key={fmt.id}
                className={`flex flex-col rounded-xl p-3.5 ring-1 ring-inset transition ${
                  done
                    ? "bg-success-50/50 ring-success-200"
                    : fmt.primary && downloadable
                      ? "bg-brand-50/40 ring-brand-200"
                      : "bg-surface-sunken ring-surface-border"
                }`}
              >
                <div className="flex items-baseline justify-between gap-2">
                  <span className="text-base font-semibold text-ink-900">{t(`formats.${fmt.id}.label`)}</span>
                  <span className="label-meta">{t(`formats.${fmt.id}.tagline`)}</span>
                </div>
                <p className="mt-1.5 min-h-[3rem] text-xs leading-relaxed text-ink-600">
                  {t(`formats.${fmt.id}.detail`)}
                </p>
                {done ? (
                  <a href={done.url} className="btn btn-sm btn-success mt-2.5">
                    {t("download", { format: t(`formats.${fmt.id}.label`) })}
                    <span aria-hidden>↓</span>
                  </a>
                ) : (
                  <button
                    type="button"
                    disabled={!downloadable || busyFormat !== null}
                    onClick={() => void runExport(fmt.id)}
                    className={`btn btn-sm mt-2.5 ${fmt.primary ? "btn-primary" : "btn-secondary"}`}
                  >
                    {busy ? (
                      <>
                        <svg viewBox="0 0 24 24" aria-hidden="true" className="h-3.5 w-3.5 animate-spin" fill="none">
                          <circle cx="12" cy="12" r="9" stroke="currentColor" strokeOpacity="0.25" strokeWidth="3" />
                          <path d="M21 12a9 9 0 0 0-9-9" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
                        </svg>
                        {t("generating")}
                      </>
                    ) : (
                      t("generate", { format: t(`formats.${fmt.id}.label`) })
                    )}
                  </button>
                )}
              </div>
            );
          })}
        </div>

        {downloadNotice ? (
          <div className="notice notice-success mt-3.5 text-sm" role="status">
            <span>{downloadNotice}</span>
          </div>
        ) : null}
        {exportError ? (
          <div className="notice notice-danger mt-3.5 text-sm" role="alert">
            <span>{exportError}</span>
          </div>
        ) : null}

        {files.length > 0 ? (
          <p className="mt-3.5 text-xs text-ink-500">
            {t("filesDone", { count: files.length })}
          </p>
        ) : null}
      </section>

      <MembershipDialog
        open={quotaDialogOpen}
        reason="quota_exhausted"
        onClose={() => setQuotaDialogOpen(false)}
        onMembershipChanged={setMembership}
      />
    </div>
  );
}

function DownloadQuotaNotice({
  membership,
  onUpgrade,
}: {
  membership: Membership;
  onUpgrade: () => void;
}) {
  const t = useTranslations("workbench.resume.export");
  const locale = useLocale();
  if (membership.tier === "admin") return null;
  if (membership.tier === "vip") {
    return (
      <p className="text-xs text-ink-600">
        {t("vipExpiry", { date: formatDateTime(membership.vip_expires_at, locale) })}
      </p>
    );
  }
  if (membership.free_download_available) {
    return (
      <div className="notice notice-info mb-3 text-sm" role="status">
        <p className="font-semibold">{t("freeTitle")}</p>
        <p className="mt-1 text-xs">{t("freeBody")}</p>
      </div>
    );
  }
  return (
    <div className="notice notice-warn flex flex-wrap items-center justify-between gap-2 text-xs" role="status">
      <span>{t("exhausted")}</span>
      <button type="button" onClick={onUpgrade} className="btn btn-sm btn-primary">
        {t("upgrade")}
      </button>
    </div>
  );
}
