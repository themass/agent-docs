"use client";

import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import { REVIEW_STAGES, type ReviewProgress } from "@/lib/review-progress";

type Props = { progress: ReviewProgress; startedAt: number | null; busy: boolean; onSkip?: () => void };
export function ExportReviewProgress({ progress, startedAt, busy, onSkip }: Props) {
  const t = useTranslations("workbench.resume.review");
  const [elapsed, setElapsed] = useState(0);
  useEffect(() => {
    const tick = () => setElapsed(startedAt ? Math.max(0, Math.floor((Date.now() - startedAt) / 1000)) : 0);
    tick();
    if (!busy) return;
    const timer = window.setInterval(tick, 1000);
    return () => window.clearInterval(timer);
  }, [startedAt, busy]);
  const done = REVIEW_STAGES.filter(s => progress[s.id] === "done").length;
  const unavailable = progress.model === "unavailable";
  const progressText = t("progress", { done, total: REVIEW_STAGES.length, elapsed });
  return <div className="mt-3 rounded-xl bg-surface-sunken p-3.5 ring-1 ring-inset ring-surface-border" aria-busy={busy}>
    <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
      <p className="tabular-nums text-ink-600" role="status" aria-live="polite">
        {progressText}{unavailable ? t("modelUnavailable") : ""}
      </p>
      {busy && onSkip ? <button type="button" onClick={onSkip} className="text-brand-700 hover:underline">{t("stopWaiting")}</button> : null}
    </div>
    <div role="progressbar" aria-label={t("progressAria")} aria-valuemin={0} aria-valuemax={REVIEW_STAGES.length}
      aria-valuenow={done} aria-valuetext={t("progressValue", { done, total: REVIEW_STAGES.length })}
      className="mt-2.5 h-1.5 overflow-hidden rounded-full bg-ink-200/60">
      <div className="h-full rounded-full bg-brand-500 transition-[width] duration-300 motion-reduce:transition-none" style={{ width: `${done / REVIEW_STAGES.length * 100}%` }} />
    </div>
    <ol className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-4">
      {REVIEW_STAGES.map((stage, index) => {
        const status = progress[stage.id];
        const active = busy && status === "running";
        return <li key={stage.id} className={`flex items-start gap-1.5 text-xs leading-relaxed ${active ? "font-medium text-brand-700" : status === "unavailable" ? "text-warn-700" : status === "done" ? "text-ink-700" : "text-ink-400"}`}>
          <span aria-hidden className={`mt-0.5 inline-flex h-4 w-4 shrink-0 items-center justify-center rounded-full ${active ? "animate-pulse bg-brand-100 motion-reduce:animate-none" : "bg-ink-100"}`}>{status === "done" ? "✓" : status === "unavailable" ? "!" : index + 1}</span>
          <span>{t(`stages.${stage.id}`)}<span className="block text-micro font-normal">{status === "done" ? t("stageDone") : status === "unavailable" ? t("stageUnavailable") : active ? t("stageActive") : busy ? t("stageWaiting") : t("stageUnavailable")}</span></span>
        </li>;
      })}
    </ol>
  </div>;
}
