"use client";

import { useTranslations } from "next-intl";
import { useEffect, useRef, useState } from "react";

import { useMockProgress } from "@/hooks/useMockProgress";
import {
  completeMockSession,
  getMockProgress,
  skipMockQuestion,
  swapMockQuestion,
} from "@/lib/api/coach";
import { userFacingApiError } from "@/lib/api/user-error";
import {
  formatElapsed,
  STAGE_LABEL,
} from "@/lib/mock-interview";

/** What the bar needs of the conversation beside it. */
type Conversation = {
  busy: boolean;
  sendMessage: (content: string) => Promise<void> | void;
};

type Props = {
  sessionId: string;
  conversation: Conversation;
  progress: ReturnType<typeof useMockProgress>;
  /** The candidate ended the interview from here. */
  onEnded: (sessionId: string) => void;
};

/**
 * The strip above the conversation while an interview is running: which question, which stage, how
 * long it has been, and the things the candidate can do with the question on the table.
 *
 * Skip and Swap change the session on the server and then say so to the interviewer in the chat, so
 * the next question comes without the candidate having to type it.
 */
export function MockBar({ sessionId, conversation, progress: reader, onEnded }: Props) {
  const t = useTranslations("workbench.coach.mockBar");
  const { progress, refresh } = reader;
  const [now, setNow] = useState(() => Date.now());
  const [busy, setBusy] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    const timer = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(timer);
  }, []);

  // The progress changes when the interviewer registers a question, which happens inside its turn.
  // Ask again as soon as the turn is over.
  const wasBusy = useRef(conversation.busy);
  useEffect(() => {
    if (wasBusy.current && !conversation.busy) void refresh();
    wasBusy.current = conversation.busy;
  }, [conversation.busy, refresh]);

  if (!progress) {
    return <div className="card-sunken px-4 py-2 text-xs text-ink-500">{t("loadingProgress")}</div>;
  }

  const text = progress.candidate_qa
    ? { position: t("stage.candidate_qa"), stage: "" }
    : {
        position:
          progress.asked_main === 0
            ? t("stage.opening")
            : t("questionPosition", { asked: progress.asked_main, limit: progress.main_limit }),
        stage: progress.stage in STAGE_LABEL ? t(`stage.${progress.stage}`) : "",
      };
  const started = progress.started_at ? Date.parse(progress.started_at) : Number.NaN;
  const elapsed = Number.isFinite(started) ? formatElapsed(now - started) : null;
  const canAct =
    !busy && !conversation.busy && !progress.candidate_qa && Boolean(progress.current_question_id);

  async function act(kind: "skip" | "swap") {
    if (!progress?.current_question_id) return;
    setBusy(true);
    setNotice(null);
    try {
      const call = kind === "skip" ? skipMockQuestion : swapMockQuestion;
      const result = await call(sessionId, progress.current_question_id);
      if (!result.accepted) {
        setNotice(result.reason ?? t("opFailed"));
        return;
      }
      await refresh();
      await conversation.sendMessage(kind === "skip" ? t("skipMessage") : t("swapMessage"));
    } catch (err) {
      setNotice(userFacingApiError(err, t("actionFailed")));
    } finally {
      setBusy(false);
    }
  }

  async function end() {
    setBusy(true);
    setNotice(null);
    try {
      // Through the interviewer first, so the closing line is said in the conversation and the
      // report notice follows it. Closing the session directly is only the fallback for a turn that
      // did not end it (the model unavailable, or the turn failed).
      await conversation.sendMessage(t("endMessage"));
      const after = await getMockProgress(sessionId);
      if (after.status === "active") await completeMockSession(sessionId);
      onEnded(sessionId);
    } catch (err) {
      setNotice(userFacingApiError(err, t("endFailed")));
    } finally {
      setBusy(false);
      setConfirming(false);
    }
  }

  return (
    <div className="jc-mock-bar card-sunken flex flex-wrap items-center gap-x-3 gap-y-1.5 px-4 py-2 text-xs">
      {/* Where the interview stands, in one group. On a phone the stylesheet gives it a row of
          its own, so the controls below can never break this line in the middle -- the candidate
          reads it while answering. */}
      <span className="jc-mock-bar-status flex flex-wrap items-center gap-x-3 gap-y-1.5">
        <span className="font-semibold text-ink-900">{text.position}</span>
        {text.stage ? <span className="badge badge-brand">{text.stage}</span> : null}
        {elapsed ? <span className="tabular-nums text-ink-500">{t("elapsed", { elapsed })}</span> : null}
        {progress.skipped > 0 ? <span className="text-ink-500">{t("skipped", { count: progress.skipped })}</span> : null}
      </span>
      {/* Skip, swap and end. On a phone they take a second row and grow to fill it; see
          `.jc-mock-bar-actions` in app/globals.css for why the width is not decided here. */}
      <span className="jc-mock-bar-actions ml-auto flex flex-wrap items-center gap-2">
        {confirming ? (
          <>
            <span className="text-ink-600">{t("endConfirm")}</span>
            <button type="button" disabled={busy || conversation.busy} onClick={() => void end()} className="btn btn-sm btn-primary">
              {t("confirmEnd")}
            </button>
            <button type="button" disabled={busy} onClick={() => setConfirming(false)} className="btn btn-sm btn-secondary">
              {t("continueInterview")}
            </button>
          </>
        ) : (
          <>
            <button type="button" disabled={!canAct} onClick={() => void act("skip")} className="btn btn-sm btn-secondary">
              {t("skip")}
            </button>
            <button
              type="button"
              disabled={!canAct || progress.swaps_left <= 0}
              onClick={() => void act("swap")}
              className="btn btn-sm btn-secondary"
            >
              {t("swap", { count: progress.swaps_left })}
            </button>
            <button type="button" disabled={busy || conversation.busy} onClick={() => setConfirming(true)} className="btn btn-sm btn-secondary">
              {t("end")}
            </button>
          </>
        )}
      </span>
      {notice ? (
        <p className="notice notice-danger w-full text-xs" role="alert">
          {notice}
        </p>
      ) : null}
    </div>
  );
}
