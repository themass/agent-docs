"use client";

import { useLocale, useTranslations } from "next-intl";
import { useEffect, useState } from "react";

import { Link } from "@/i18n/navigation";
import { PageHeader } from "@/components/layout/PageHeader";
import { EmptyState } from "@/components/ui/EmptyState";
import { IconArrowRight, IconCheck, IconDoc, IconInfo, IconSpark } from "@/components/ui/Icon";
import {
  listInterviews,
  listMockSessions,
  type MockSessionListItem,
  logQuestion,
  saveInterview,
  type InterviewSummary,
} from "@/lib/api/coach";
import { userFacingApiError } from "@/lib/api/user-error";
import { useAuth } from "@/lib/auth/AuthProvider";
import { formatDateTime } from "@/lib/datetime";

export default function InterviewsPage() {
  const { context } = useAuth();
  const t = useTranslations("workbench.interviews");
  const locale = useLocale();
  const [company, setCompany] = useState("");
  const [role, setRole] = useState("");
  const [date, setDate] = useState("");
  const [stems, setStems] = useState("");
  const [notes, setNotes] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [ok, setOk] = useState(false);
  // Keep completed question writes on retry; an archive failure must not duplicate them.
  const [savedQuestions, setSavedQuestions] = useState<Record<string, string>>({});
  const profileId = context?.active_profile_id;
  const [history, setHistory] = useState<InterviewSummary[]>([]);
  const [historyError, setHistoryError] = useState("");
  const [mockHistory, setMockHistory] = useState<MockSessionListItem[]>([]);
  const [mockError, setMockError] = useState("");

  useEffect(() => {
    setHistory([]);
    setHistoryError("");
    setMockHistory([]);
    setMockError("");
    if (!profileId) return;
    let active = true;
    listInterviews(profileId)
      .then((r) => {
        if (active) setHistory(r.interviews);
      })
      .catch((e) => {
        if (active) setHistoryError(userFacingApiError(e, t("readError"), locale));
      });
    listMockSessions(profileId)
      .then((r) => {
        if (active) setMockHistory(r.mock_sessions);
      })
      .catch((e) => {
        // Said, not hidden: an error here would otherwise read as "no finished interviews".
        if (active) setMockError(userFacingApiError(e, t("readMockError"), locale));
      });
    return () => {
      active = false;
    };
  }, [profileId]);

  async function save() {
    if (!profileId || busy) return;
    setBusy(true);
    setMessage("");
    setOk(false);
    const done = { ...savedQuestions };
    try {
      const lines = [...new Set(stems.split("\n").map((x) => x.trim()).filter(Boolean))];
      if (lines.some((x) => x.length < 4 || x.length > 4000)) {
        throw new Error(t("stemLengthError"));
      }
      const ids: string[] = [];
      for (const stem of lines) {
        const key = JSON.stringify([profileId, company, role, stem]);
        if (!done[key]) {
          const q = await logQuestion(profileId, {
            stem,
            source: "real",
            company,
            role_title: role,
          });
          done[key] = q.id;
          setSavedQuestions({ ...done });
        }
        ids.push(done[key]);
      }
      await saveInterview(profileId, {
        company,
        role_title: role,
        interview_date: date,
        notes,
        question_ids: ids,
      });
      setOk(true);
      setMessage(t("saveSuccess"));
      setStems("");
      setNotes("");
      setSavedQuestions({});
      // Archive is already committed; a refresh failure must not invite a duplicate save.
      try {
        setHistory((await listInterviews(profileId)).interviews);
        setHistoryError("");
      } catch {
        setHistoryError(t("refreshFailed"));
      }
    } catch (e) {
      setOk(false);
      setMessage(userFacingApiError(e, t("saveError"), locale));
    } finally {
      setBusy(false);
    }
  }

  if (context?.actor !== "user") {
    return (
      <div className="mx-auto w-full max-w-3xl space-y-section">
        <PageHeader eyebrow={t("eyebrow")} title={t("title")} />
        <EmptyState
          icon={<IconSpark />}
          title={t("loginArchiveTitle")}
          description={t("loginArchiveDescription")}
          action={
            <Link href="/auth/login" className="btn btn-md btn-primary">
              {t("goLogin")}
              <IconArrowRight className="h-4 w-4" />
            </Link>
          }
        />
      </div>
    );
  }

  if (!profileId) {
    return (
      <div className="mx-auto w-full max-w-3xl space-y-section">
        <PageHeader eyebrow={t("eyebrow")} title={t("title")} />
        <EmptyState
          icon={<IconSpark />}
          title={t("profileTitle")}
          action={
            <Link href="/resume-agent" className="btn btn-md btn-primary">
              {t("goUpload")}
            </Link>
          }
        />
      </div>
    );
  }

  const ready = Boolean(company.trim() && role.trim() && date);
  const stemCount = stems.split("\n").map((x) => x.trim()).filter(Boolean).length;

  return (
    <div className="mx-auto w-full max-w-3xl space-y-section">
      <PageHeader
        eyebrow={t("eyebrow")}
        title={t("title")}
        description={t("description")}
      />

      <p className="notice notice-info">
        <IconInfo className="mt-0.5 h-4 w-4 shrink-0" />
        <span>
          {t("notice")}
        </span>
      </p>

      <section className="card card-pad space-y-4">
        <div className="grid gap-4 sm:grid-cols-3">
          <label className="block">
            <span className="label-meta">{t("companyLabel")}</span>
            <input
              className="field mt-1.5"
              value={company}
              onChange={(e) => setCompany(e.target.value)}
              placeholder={t("companyPlaceholder")}
            />
          </label>
          <label className="block">
            <span className="label-meta">{t("roleLabel")}</span>
            <input
              className="field mt-1.5"
              value={role}
              onChange={(e) => setRole(e.target.value)}
              placeholder={t("rolePlaceholder")}
            />
          </label>
          <label className="block">
            <span className="label-meta">{t("dateLabel")}</span>
            <input
              type="date"
              className="field mt-1.5"
              value={date}
              onChange={(e) => setDate(e.target.value)}
            />
          </label>
        </div>

        <label className="block">
          <span className="label-meta">{t("questionsLabel")}</span>
          <span className="ml-2 text-micro text-ink-500">{t("questionsHint")}</span>
          <textarea
            rows={5}
            className="field mt-1.5 resize-y"
            value={stems}
            onChange={(e) => setStems(e.target.value)}
            placeholder={t("questionsPlaceholder")}
          />
          {stemCount > 0 ? (
            <span className="mt-1.5 inline-block text-micro text-ink-500">
              {t("questionCount", { count: stemCount })}
            </span>
          ) : null}
        </label>

        <label className="block">
          <span className="label-meta">{t("notesLabel")}</span>
          <textarea
            rows={4}
            className="field mt-1.5 resize-y"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder={t("notesPlaceholder")}
          />
        </label>

        <div className="flex flex-wrap items-center gap-3 border-t border-surface-border pt-4">
          <button
            type="button"
            disabled={busy || !ready}
            onClick={() => void save()}
            className="btn btn-md btn-primary"
          >
            {busy ? (
              <>
                <span className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-white/35 border-t-white" />
                {t("saving")}
              </>
            ) : (
              t("saveButton")
            )}
          </button>
          {!ready && !busy ? (
            <span className="text-xs text-ink-500">{t("requiredHint")}</span>
          ) : null}
          <Link href="/coach-agent?intent=archive" className="btn btn-md btn-secondary ml-auto">
            {t("askCoach")}
          </Link>
        </div>

        {message ? (
          <p className={`notice ${ok ? "notice-success" : "notice-danger"}`} role="status">
            {ok ? <IconCheck className="mt-0.5 h-4 w-4 shrink-0" /> : null}
            <span>
              {message}
              {ok ? (
                <>
                  {" "}
                  <Link href="/bank" className="font-medium underline">
                    {t("goBank")}
                  </Link>
                </>
              ) : null}
            </span>
          </p>
        ) : null}
      </section>

      <section className="space-y-3">
        <div className="flex items-baseline justify-between gap-3">
          <h2 className="text-sm font-semibold text-ink-800">{t("mockReportsTitle")}</h2>
          {mockHistory.length ? (
            <span className="text-xs text-ink-500">{t("mockCount", { count: mockHistory.length })}</span>
          ) : null}
        </div>
        {mockError ? (
          <p className="text-sm text-danger-700">{mockError}</p>
        ) : mockHistory.length === 0 ? (
          <EmptyState compact icon={<IconDoc />} title={t("noMockReports")} />
        ) : (
          <ul className="space-y-2">
            {mockHistory.map((m) => (
              <li key={m.id} className="card card-pad flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-baseline gap-x-2 gap-y-1">
                  <span className="badge badge-neutral tabular-nums">
                    {formatDateTime(m.started_at, locale)}
                  </span>
                  <span className="text-sm text-ink-800">
                    {t("mockMeta", {
                      style: t(`style.${m.style ?? "standard"}`),
                      count: m.question_count,
                      ended: t(`ended.${m.ended_reason ?? "unknown"}`),
                    })}
                  </span>
                </div>
                {m.has_report ? (
                  <Link href={`/mock-reports/${m.id}`} className="btn btn-sm btn-secondary">
                    {t("viewReport")}
                  </Link>
                ) : (
                  <span className="text-xs text-ink-500">{t("reportOnOpen")}</span>
                )}
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="space-y-3">
        <div className="flex items-baseline justify-between gap-3">
          <h2 className="text-sm font-semibold text-ink-800">{t("archivedTitle")}</h2>
          {history.length ? (
            <span className="text-xs text-ink-500">{t("archivedRecent", { count: history.length })}</span>
          ) : null}
        </div>

        {historyError ? (
          <p className="notice notice-warn" role="alert">
            {historyError}
          </p>
        ) : null}

        {history.length === 0 && !historyError ? (
          <EmptyState compact icon={<IconDoc />} title={t("noArchived")} />
        ) : (
          <ul className="space-y-2">
            {history.map((r) => (
              <li key={r.id} className="card card-pad">
                <div className="flex flex-wrap items-baseline gap-x-2 gap-y-1">
                  <span className="badge badge-neutral tabular-nums">{r.interview_date}</span>
                  <h3 className="text-sm font-medium text-ink-900">
                    {r.company} · {r.role_title}
                  </h3>
                </div>
                {r.notes ? (
                  <p className="mt-2 whitespace-pre-wrap text-sm leading-relaxed text-ink-700">
                    {r.notes}
                  </p>
                ) : null}
                {r.question_ids.length ? (
                  <div className="mt-2.5 flex flex-wrap gap-1.5 border-t border-surface-border pt-2.5">
                    {r.question_ids.map((id, i) => (
                      <Link
                        key={id}
                        href={`/bank/${encodeURIComponent(id)}`}
                        className="badge badge-brand hover:bg-brand-100"
                      >
                        {t("questionBadge", { index: i + 1 })}
                      </Link>
                    ))}
                  </div>
                ) : null}
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
