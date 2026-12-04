"use client";

import { useTranslations } from "next-intl";
import { useEffect, useMemo, useRef, useState } from "react";

import { Link } from "@/i18n/navigation";

import { IconArrowRight, IconBookmark, IconCheck } from "@/components/ui/Icon";
import { Select } from "@/components/ui/Select";
import {
  createMockSession,
  completeMockSession,
  getActiveMockSession,
  getLevelRecommendation,
  getMockSession,
  getQuestionDetail,
  logQuestion,
  type LevelRecommendation,
  type MockKind,
  type MockLevel,
  type MockProgress as Progress,
  type MockSession,
  type MockStyle,
} from "@/lib/api/coach";
import { MockProgress } from "@/components/coach/MockProgress";
import { listJobs, type Job } from "@/lib/api/jobs";
import { userFacingApiError } from "@/lib/api/user-error";
import { sessionStillApplies } from "@/lib/mock-interview";
import { QUESTION_TYPES } from "@/lib/question-types";

const ROUND_GOAL = 3;

const KIND_OPTIONS: MockKind[] = ["warmup", "full"];

const STYLE_OPTIONS: MockStyle[] = ["gentle", "standard", "pressure", "deep"];

type Props = {
  profileId: string | null;
  jobId: string | null;
  practiceQid: string | null;
  disabled: boolean;
  onSessionChange?: (id: string | null) => void;
  onJobChange?: (id: string | null) => void;
  /** The round is open on the server; the page asks the interviewer to open the first question. */
  onStarted?: (session: MockSession) => void;
  /** The candidate ended the round from the panel. */
  onFinished?: (sessionId: string) => void;
  /** Where the live round stands, read once by the page. */
  progress?: Progress | null;
  /** The id of a round the server has closed (the candidate, the interviewer or a timeout). */
  endedId?: string | null;
};

export function CoachFlywheel({
  profileId,
  jobId,
  practiceQid,
  disabled,
  onSessionChange,
  onJobChange,
  onStarted,
  onFinished,
  progress = null,
  endedId = null,
}: Props) {
  const t = useTranslations("workbench.coach");
  const [jobs, setJobs] = useState<Job[]>([]);
  const [kind, setKind] = useState<MockKind>("warmup");
  const [style, setStyle] = useState<MockStyle>("standard");
  // The recommendation comes from the profile; the choice is the user's. The first fills the
  // second only while the user has not chosen, so a slow answer never overrides a click.
  const [recommendation, setRecommendation] = useState<LevelRecommendation | null>(null);
  const [recommendationFailed, setRecommendationFailed] = useState(false);
  const [level, setLevel] = useState<MockLevel | null>(null);
  const [session, setSession] = useState<MockSession | null>(null);
  const [stem, setStem] = useState("");
  const [qType, setQType] = useState("behavioral");
  const [answer, setAnswer] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [finishedId, setFinishedId] = useState<string | null>(null);

  useEffect(() => {
    if (!profileId) {
      setJobs([]);
      return;
    }
    void listJobs(profileId)
      .then(setJobs)
      .catch(() => setJobs([]));
  }, [profileId]);

  useEffect(() => {
    // A different profile has a different recommendation, and a level filled in from the old one
    // does not carry over. The user's own pick is theirs, but it was a pick for that profile too.
    setRecommendation(null);
    setLevel(null);
    if (!profileId) return;
    let cancelled = false;
    setRecommendationFailed(false);
    void getLevelRecommendation(profileId)
      .then((result) => {
        if (cancelled) return;
        setRecommendation(result);
        setLevel((chosen) => chosen ?? result.recommended);
      })
      .catch(() => {
        if (!cancelled) setRecommendationFailed(true);
      });
    return () => {
      cancelled = true;
    };
  }, [profileId]);

  // The interview id lives on the server. After a reload this page remembers nothing, so it asks
  // for the interview still running on this job and picks it up. Without that, answers stop being
  // recorded and starting again opens a second interview. Picking one up does not send the
  // opening message again: the interviewer already said it.
  const sessionRef = useRef<MockSession | null>(null);
  sessionRef.current = session;
  useEffect(() => {
    // A page that has moved to another job or profile, or to no job at all, is no longer showing
    // that interview. This runs before anything else, because "no job" is also a move away.
    const shown = sessionRef.current;
    const leaving = Boolean(shown) && !sessionStillApplies(shown!, profileId, jobId);
    if (leaving) {
      setSession(null);
      onSessionChange?.(null);
    }
    if (!profileId || !jobId) return;
    let cancelled = false;
    void getActiveMockSession(profileId, jobId)
      .then((found) => {
        // The ref still holds the interview that was just cleared until the next render.
        const stillShowingOne = !leaving && sessionRef.current?.status === "active";
        if (cancelled || !found || stillShowingOne) return;
        setSession(found);
        // The cards show the level this interview was started with, not what the profile suggests.
        if (found.level) setLevel(found.level);
        onSessionChange?.(found.id);
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
    // onSessionChange is a state setter from the page; it does not change.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [profileId, jobId]);

  const job = jobs.find((j) => j.id === jobId) ?? null;

  useEffect(() => {
    if (!practiceQid) return;
    void getQuestionDetail(practiceQid)
      .then((d) => setStem(d.stem))
      .catch(() => undefined);
  }, [practiceQid]);

  // A round can end without the candidate pressing anything here: the interviewer calls its own
  // end tool, or the idle timeout closes it. The page learns that from the server; this panel then
  // reads the round again so it shows it as ended, with its questions.
  useEffect(() => {
    if (!endedId || sessionRef.current?.id !== endedId || sessionRef.current.status !== "active") {
      return;
    }
    void getMockSession(endedId)
      .then(setSession)
      .catch(() => undefined);
  }, [endedId]);

  const logged = session?.questions.length ?? 0;
  const goalHint = useMemo(
    () =>
      logged >= ROUND_GOAL
        ? t("loggedFull", { goal: ROUND_GOAL })
        : t("loggedCount", { logged, goal: ROUND_GOAL }),
    [logged, t],
  );

  async function onStart() {
    if (!profileId || !level) return;
    setBusy(true);
    setError(null);
    try {
      // A round is always against a job: the JD is what the questions and the review are judged by.
      const next = await createMockSession({
        profile_id: profileId,
        mode: "target",
        job_id: jobId,
        kind,
        style,
        level,
      });
      setSession(next);
      onSessionChange?.(next.id);
      onStarted?.(next);
    } catch (err) {
      setError(userFacingApiError(err, t("createFailed")));
    } finally {
      setBusy(false);
    }
  }

  async function onComplete() {
    if (!session) return;
    setBusy(true);
    setError(null);
    try {
      const finished = await completeMockSession(session.id);
      setSession(finished);
      setFinishedId(finished.id);
      onSessionChange?.(null);
      onFinished?.(finished.id);
    } catch (e) {
      setError(userFacingApiError(e, t("completeFailed")));
    } finally {
      setBusy(false);
    }
  }

  async function onLog() {
    if (!profileId || !session || stem.trim().length < 4) return;
    setBusy(true);
    setError(null);
    try {
      await logQuestion(profileId, {
        stem: stem.trim(),
        question_type: qType,
        company: job?.company ?? null,
        role_title: job?.title ?? null,
        job_id: jobId,
        mock_session_id: session.id,
        user_answer: answer.trim() || null,
      });
      setSession(await getMockSession(session.id));
      setStem("");
      setAnswer("");
    } catch (err) {
      setError(userFacingApiError(err, t("logFailed")));
    } finally {
      setBusy(false);
    }
  }

  if (disabled) {
    return (
      <p className="notice notice-warn">
        <span>{t("loginRequired")}</span>
      </p>
    );
  }
  if (!profileId) {
    return (
      <div className="card-sunken bg-sheen card-pad">
        <p className="text-sm font-medium text-ink-800">{t("profileEmptyTitle")}</p>
        <p className="mt-1 text-sm text-ink-600">{t("profileEmptyDescription")}</p>
        <Link href="/resume-agent" className="btn btn-sm btn-primary mt-3">
          {t("goUpload")}
          <IconArrowRight className="h-3.5 w-3.5" />
        </Link>
      </div>
    );
  }

  const active = session?.status === "active";

  return (
    <div className="space-y-4">
      <FlywheelSection
        index={1}
        title={t("sectionStart")}
        status={active ? t("statusActive") : session?.status === "completed" ? t("statusArchived") : undefined}
        statusTone={active ? "brand" : "neutral"}
      >
        <div className="space-y-2">
          <span className="label-meta">{t("jobLabel")}</span>
          {jobs.length > 0 ? (
            <Select
              className="w-full"
              value={jobId ?? ""}
              disabled={active}
              onChange={(e) => onJobChange?.(e.target.value || null)}
            >
              <option value="">{t("selectJob")}</option>
              {jobs.map((j) => (
                <option key={j.id} value={j.id}>
                  {j.company} · {j.title}
                </option>
              ))}
            </Select>
          ) : (
            <p className="text-sm text-ink-600">
              {t("noJobsPrefix")}
              <Link href="/jobs" className="ml-1 font-medium text-brand-700 underline underline-offset-2">
                {t("goPasteJd")}
              </Link>
              {t("noJobsSuffix")}
            </p>
          )}
          <p className="text-xs text-ink-500">
            {t("jobHint")}
          </p>
        </div>

        <div className="mt-3">
          <span className="label-meta">{t("levelLabel")}</span>
          {recommendation ? (
            <>
              <div className="mt-1.5 grid grid-cols-1 gap-2 sm:grid-cols-2" role="radiogroup" aria-label={t("levelGroupAria")}>
                {recommendation.levels.map((option) => {
                  const chosen = level === option.key;
                  return (
                    <button
                      key={option.key}
                      type="button"
                      role="radio"
                      aria-checked={chosen}
                      disabled={active}
                      onClick={() => setLevel(option.key)}
                      className={`rounded-lg border p-3 text-left transition disabled:opacity-60 ${
                        chosen
                          ? "border-brand-500 bg-brand-50"
                          : "border-surface-border bg-surface hover:border-brand-200"
                      }`}
                    >
                      <span className="flex items-center gap-2">
                        <span className="text-sm font-semibold text-ink-900">{option.label}</span>
                        {/* The P-series comparison is internal calibration only — the
                            server still returns `benchmark`, but candidates read P5/P6
                            as a real standard we do not have (REVIEW-LEVEL-READINESS 一). */}
                        <span className="text-xs text-ink-500">{option.years}</span>
                        {recommendation.recommended === option.key ? (
                          <span className="badge badge-brand ml-auto">{t("recommended")}</span>
                        ) : null}
                      </span>
                      <span className="mt-1 block text-xs leading-relaxed text-ink-600">
                        {option.requirement}
                      </span>
                    </button>
                  );
                })}
              </div>
              <p className="mt-1.5 text-xs text-ink-500">
                {recommendation.reason ?? t("levelFallbackReason")}
                {t("levelNote")}
              </p>
            </>
          ) : recommendationFailed ? (
            <p className="mt-1.5 text-sm text-ink-600">{t("levelLoadFailed")}</p>
          ) : (
            <p className="mt-1.5 text-sm text-ink-500">{t("levelLoading")}</p>
          )}
        </div>

        <div className="mt-3">
          <span className="label-meta">{t("kindLabel")}</span>
          <div className="segment mt-1.5">
            {KIND_OPTIONS.map((option) => (
              <button
                key={option}
                type="button"
                disabled={active}
                onClick={() => setKind(option)}
                className={`segment-item ${kind === option ? "segment-item-active" : ""}`}
              >
                {t(`kind.${option}.label`)}
              </button>
            ))}
          </div>
          <p className="mt-1.5 text-xs text-ink-500">
            {t(`kind.${kind}.hint`)}
          </p>
        </div>

        <div className="mt-3">
          <span className="label-meta">{t("styleLabel")}</span>
          <div className="segment mt-1.5 flex-wrap">
            {STYLE_OPTIONS.map((option) => (
              <button
                key={option}
                type="button"
                disabled={active}
                onClick={() => setStyle(option)}
                className={`segment-item ${style === option ? "segment-item-active" : ""}`}
              >
                {t(`styleOptions.${option}.label`)}
              </button>
            ))}
          </div>
          <p className="mt-1.5 text-xs text-ink-500">
            {t(`styleOptions.${style}.hint`)} {t("styleNote")}
          </p>
        </div>

        <div className="mt-4 flex flex-wrap items-center gap-2">
          <button
            type="button"
            disabled={busy || active || !jobId || !level}
            onClick={() => void onStart()}
            className="btn btn-md btn-primary"
          >
            {active ? t("roundActive") : t("startRound")}
          </button>
          {active ? (
            <button
              type="button"
              disabled={busy}
              onClick={() => void onComplete()}
              className="btn btn-md btn-secondary"
            >
              {t("endRound")}
            </button>
          ) : null}
        </div>

        {!active && !jobId ? (
          <p className="mt-2 text-xs text-ink-500">{t("selectJobFirst")}</p>
        ) : null}
        {!active && jobId && !level && recommendation ? (
          <p className="mt-2 text-xs text-ink-500">{t("selectLevelFirst")}</p>
        ) : null}

        {session && active ? (
          <MockProgress session={session} progress={progress} active={active} />
        ) : null}

        {session?.status === "completed" ? (
          <p className="notice notice-success mt-3">
            <IconCheck className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{t("archivedNotice")}</span>
          </p>
        ) : null}
      </FlywheelSection>

      <FlywheelSection
        index={2}
        title={t("sectionQuestions")}
        status={session ? goalHint : undefined}
        statusTone={logged >= ROUND_GOAL ? "success" : "neutral"}
      >
        <p className="text-xs text-ink-500">
          {t("logHint")}
        </p>

        {!session ? (
          <p className="card-sunken mt-3 px-3 py-6 text-center text-sm text-ink-500">
            {t("startFirst")}
          </p>
        ) : (
          <>
            <ul className="mt-3 space-y-2">
              {session.questions.map((q) => (
                <li key={q.id} className="card-sunken px-3 py-2.5">
                  <p className="text-sm leading-snug text-ink-800">{q.stem}</p>
                  <p className="mt-1.5 flex flex-wrap items-center gap-2">
                    {q.from_bank ? (
                      <span className="badge badge-brand">{t("fromBank")}</span>
                    ) : (
                      <span className="badge badge-neutral">{t("newThisRound")}</span>
                    )}
                    <Link
                      href={`/bank/${q.id}`}
                      className="text-micro font-medium text-brand-700 hover:text-brand-800"
                    >
                      {t("compareAnswer")}
                    </Link>
                  </p>
                </li>
              ))}
              {session.questions.length === 0 ? (
                <li className="card-sunken px-3 py-6 text-center text-sm text-ink-500">
                  {t("noQuestions")}
                </li>
              ) : null}
            </ul>

            <div className="mt-4 space-y-3 border-t border-surface-border pt-4">
              <label className="block">
                <span className="label-meta">{t("stemLabel")}</span>
                <textarea
                  className="field mt-1.5 resize-y"
                  rows={3}
                  value={stem}
                  onChange={(e) => setStem(e.target.value)}
                  placeholder={t("stemPlaceholder")}
                />
              </label>
              <label className="block">
                <span className="label-meta">{t("qTypeLabel")}</span>
                <Select
                  className="mt-1.5 w-full"
                  value={qType}
                  onChange={(e) => setQType(e.target.value)}
                >
                  {QUESTION_TYPES.map((id) => (
                    <option key={id} value={id}>
                      {t(`questionTypes.${id}`)}
                    </option>
                  ))}
                </Select>
              </label>
              <label className="block">
                <span className="label-meta">{t("answerLabel")}</span>
                <span className="ml-2 text-micro text-ink-500">{t("answerOptional")}</span>
                <textarea
                  className="field mt-1.5 resize-y"
                  rows={3}
                  value={answer}
                  onChange={(e) => setAnswer(e.target.value)}
                />
              </label>
              <button
                type="button"
                disabled={busy || !active || stem.trim().length < 4}
                onClick={() => void onLog()}
                className="btn btn-md btn-secondary"
              >
                {t("logToBank")}
              </button>
            </div>
          </>
        )}
      </FlywheelSection>

      <FlywheelSection index={3} title={t("sectionReflect")}>
        <p className="text-sm leading-relaxed text-ink-700">
          {t("reflectBody", { goal: ROUND_GOAL })}
        </p>
        <Link
          href={jobId ? `/bank?job_id=${encodeURIComponent(jobId)}` : "/bank"}
          className="btn btn-sm btn-secondary mt-3"
        >
          <IconBookmark className="h-3.5 w-3.5" />
          {jobId ? t("viewBankJob") : t("viewBankPersonal")}
        </Link>
      </FlywheelSection>

      {finishedId ? (
        <p className="notice notice-info">
          {t("finishedNotice")}
          <Link href={`/mock-reports/${finishedId}`} className="ml-1 font-medium underline">
            {t("viewReport")}
          </Link>
        </p>
      ) : null}
      {error ? (
        <p className="notice notice-danger" role="alert">
          {error}
        </p>
      ) : null}
    </div>
  );
}

function FlywheelSection({
  index,
  title,
  status,
  statusTone = "neutral",
  children,
}: {
  index: number;
  title: string;
  status?: string;
  statusTone?: "neutral" | "brand" | "success";
  children: React.ReactNode;
}) {
  const tone = {
    neutral: "badge badge-neutral",
    brand: "badge badge-brand",
    success: "badge badge-success",
  }[statusTone];
  return (
    <section className="card card-pad">
      <div className="flex items-center justify-between gap-3">
        <h2 className="flex items-center gap-2 text-sm font-semibold text-ink-900">
          <span className="flex h-5 w-5 items-center justify-center rounded-full bg-ink-100 text-micro font-semibold tabular-nums text-ink-600">
            {index}
          </span>
          {title}
        </h2>
        {status ? <span className={`${tone} shrink-0`}>{status}</span> : null}
      </div>
      <div className="mt-3">{children}</div>
    </section>
  );
}
