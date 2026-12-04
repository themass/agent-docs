"use client";

import { useLocale, useTranslations } from "next-intl";
import { useEffect, useState } from "react";

import { Link } from "@/i18n/navigation";
import { PageHeader } from "@/components/layout/PageHeader";
import { EmptyState } from "@/components/ui/EmptyState";
import { IconArrowRight, IconInbox, IconSpark } from "@/components/ui/Icon";
import { Select } from "@/components/ui/Select";
import {
  listApplications,
  patchApplication,
  type ApplicationRow,
  type ApplicationStatus,
} from "@/lib/api/jobs";
import { userFacingApiError } from "@/lib/api/user-error";
import { useAuth } from "@/lib/auth/AuthProvider";

/**
 * Column accent is a 2px top rule rather than a filled header: six filled
 * headers side by side turn the board into a colour chart and drown the cards.
 */
const COLUMNS: { id: ApplicationStatus; labelKey: string; accent: string }[] = [
  { id: "evaluated", labelKey: "evaluated", accent: "bg-ink-300" },
  { id: "skipped", labelKey: "skipped", accent: "bg-ink-200" },
  { id: "applied", labelKey: "applied", accent: "bg-brand-400" },
  { id: "interviewing", labelKey: "interviewing", accent: "bg-brand-600" },
  { id: "rejected", labelKey: "rejected", accent: "bg-danger-200" },
  { id: "offer", labelKey: "offer", accent: "bg-success-600" },
];

const REC_BADGE: Record<string, string> = {
  go: "badge badge-success",
  caution: "badge badge-warn",
  no: "badge badge-neutral",
};

export default function ApplicationsPage() {
  const { context } = useAuth();
  const t = useTranslations("workbench.applications");
  const locale = useLocale();
  const profileId = context?.active_profile_id;
  const [rows, setRows] = useState<ApplicationRow[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);

  useEffect(() => {
    if (!profileId || context?.actor !== "user") return;
    void listApplications(profileId)
      .then(setRows)
      .catch((err) => setError(userFacingApiError(err, t("loadError"), locale)));
  }, [profileId, context?.actor]);

  async function onPatch(row: ApplicationRow, patch: Parameters<typeof patchApplication>[2]) {
    if (!profileId) return;
    setBusyId(row.id);
    setError(null);
    try {
      const next = await patchApplication(profileId, row.id, patch);
      setRows((prev) => prev.map((r) => (r.id === next.id ? next : r)));
    } catch (err) {
      setError(userFacingApiError(err, t("updateError"), locale));
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div className="space-y-section">
      <PageHeader
        eyebrow={t("eyebrow")}
        title={t("title")}
        description={t("description")}
        actions={
          rows.length ? (
            <span className="badge badge-neutral tabular-nums">{t("opportunityCount", { count: rows.length })}</span>
          ) : null
        }
      />

      {context?.actor !== "user" ? (
        <EmptyState
          icon={<IconSpark />}
          title={t("loginTitle")}
          description={t("loginDescription")}
          action={
            <Link href="/auth/login" className="btn btn-md btn-primary">{t("goLogin")}
              <IconArrowRight className="h-4 w-4" />
            </Link>
          }
        />
      ) : !profileId ? (
        <EmptyState
          icon={<IconSpark />}
          title={t("profileTitle")}
          action={
            <Link href="/resume-agent" className="btn btn-md btn-primary">{t("goUpload")}
            </Link>
          }
        />
      ) : (
        <>
          {error ? (
            <p className="notice notice-danger" role="alert">
              {error}
            </p>
          ) : null}

          {rows.length === 0 ? (
            <EmptyState
              icon={<IconInbox />}
              title={t("emptyTitle")}
              description={t("emptyDescription")}
              action={
                <Link href="/jobs" className="btn btn-md btn-primary">{t("addFirstJob")}
                  <IconArrowRight className="h-4 w-4" />
                </Link>
              }
            />
          ) : (
            // Phone: one full-width column, no sideways scroll and no per-column
            // scrollbar. A thumb cannot tell "pan the board" from "scroll this column",
            // and the two gestures are the same swipe here. From sm the rail returns.
            <div className="scroll-area -mx-1 flex flex-col gap-3 px-1 pb-3 sm:flex-row sm:overflow-x-auto">
              {COLUMNS.map((col) => {
                const items = rows.filter((r) => (r.status ?? "evaluated") === col.id);
                return (
                  <section
                    key={col.id}
                    className="card flex w-full shrink-0 flex-col overflow-hidden sm:w-[240px]"
                  >
                    <span className={`h-0.5 w-full shrink-0 ${col.accent}`} aria-hidden />
                    <h2 className="flex shrink-0 items-center justify-between gap-2 px-3 py-2.5 text-sm font-semibold text-ink-800">
                      {t(`columns.${col.labelKey}`)}
                      <span className="badge badge-neutral tabular-nums">{items.length}</span>
                    </h2>
                    {/* Stacked, the column is the page: no second scrollbar. From sm
                        it becomes a rail again and caps its own height. */}
                    <ul className="scroll-area max-h-none space-y-2 px-2 pb-2 sm:max-h-[60vh] sm:overflow-y-auto">
                      {items.map((r) => (
                        <ApplicationCard
                          key={r.id}
                          row={r}
                          busy={busyId === r.id}
                          onStatus={(status) => void onPatch(r, { status })}
                          onFollowUp={(value) => void onPatch(r, { follow_up_on: value })}
                        />
                      ))}
                      {items.length === 0 ? (
                        <li className="rounded-lg border border-dashed border-surface-border py-5 text-center text-micro text-ink-500">{t("columnEmpty")}
                        </li>
                      ) : null}
                    </ul>
                  </section>
                );
              })}
            </div>
          )}
        </>
      )}
    </div>
  );
}

function ApplicationCard({
  row,
  busy,
  onStatus,
  onFollowUp,
}: {
  row: ApplicationRow;
  busy: boolean;
  onStatus: (status: ApplicationStatus) => void;
  onFollowUp: (value: string) => void;
}) {
  const t = useTranslations("workbench.applications");
  const rec = row.fit_recommendation;
  return (
    <li
      className={`card-sunken p-2.5 transition ${busy ? "opacity-60" : "hover:bg-surface hover:shadow-xs"}`}
    >
      <p className="text-sm font-medium leading-snug text-ink-900">{row.company ?? "—"}</p>
      <p className="mt-0.5 truncate text-xs text-ink-600">{row.title ?? row.job_id}</p>

      <p className="mt-2 flex flex-wrap items-center gap-1.5">
        {row.fit_score != null ? (
          <span className="badge badge-neutral tabular-nums">{row.fit_score}</span>
        ) : (
          <span className="badge badge-neutral">{t("unscored")}</span>
        )}
        {rec ? (
          <span className={REC_BADGE[rec] ?? "badge badge-neutral"}>{t(`recommendation.${rec}`)}</span>
        ) : null}
      </p>

      <div className="mt-2.5 space-y-1.5">
        <label className="block">
          <span className="label-meta">{t("statusLabel")}</span>
          <Select
            className="mt-1 w-full"
            selectClassName="px-2 py-1 text-xs"
            disabled={busy}
            value={row.status ?? "evaluated"}
            onChange={(e) => onStatus(e.target.value as ApplicationStatus)}
          >
            {COLUMNS.map((c) => (
              <option key={c.id} value={c.id}>
                {t(`columns.${c.labelKey}`)}
              </option>
            ))}
          </Select>
        </label>
        <label className="block">
          <span className="label-meta">{t("followUpLabel")}</span>
          <input
            type="date"
            className="field mt-1 px-2 py-1 text-xs"
            disabled={busy}
            value={row.follow_up_on ?? ""}
            onChange={(e) => onFollowUp(e.target.value)}
          />
        </label>
      </div>

      <div className="mt-2.5 flex flex-col gap-1 border-t border-surface-border pt-2">
        <Link
          href={`/resume-agent?job_id=${encodeURIComponent(row.job_id)}`}
          className="text-xs font-medium text-brand-700 hover:text-brand-800"
        >{t("optimizeResume")}
        </Link>
        <Link
          href={`/coach-agent?job_id=${encodeURIComponent(row.job_id)}`}
          className="text-xs font-medium text-brand-700 hover:text-brand-800"
        >{t("mockInterview")}
        </Link>
      </div>
    </li>
  );
}
