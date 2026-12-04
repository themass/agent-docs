"use client";

import { useTranslations } from "next-intl";
import { userFacingApiError } from "@/lib/api/user-error";

import { useCallback, useState } from "react";

import { ProfileParseProgress } from "@/components/profile/ProfileParseProgress";
import {
  createProfile,
  ingestProfileText,
  uploadProfileWithProgress,
  type Profile,
} from "@/lib/api/profile";
import { hasProfileFacts, isProfileParseInFlight, latestProfileSource } from "@/lib/profile-parse";

/**
 * How the user chose to build an empty profile.
 *
 * Both routes existed before, but one button offered them: 「用对话建一份简历」 opened
 * the structured question panel, which is a form — not the conversation the label
 * promised. They are different tools for different people, so they are now different
 * choices.
 */
export type StartMode = "chat" | "interview";

type Props = {
  onUploaded: (profile: Profile) => void;
  hasProfile?: boolean;
  profile?: Profile | null;
  /**
   * Start an empty profile and build it by talking or by answering questions, instead
   * of by upload. Without this the product had exactly one way in, and a user with no
   * resume — or one too old to be worth uploading — had nothing to do here.
   */
  onStartInterview?: (profile: Profile, mode: StartMode) => void;
};

/** Mirrors the server floor in `ProfileIngestService.validate_text`. */
const MIN_PASTE_CHARS = 80;

const ACCEPTED_RESUME_TYPES = ".pdf,.doc,.docx,.txt,.png,.jpg,.jpeg,.webp";
const MAX_UPLOAD_BYTES = 15 * 1024 * 1024;

export function ProfileUploader({
  onUploaded,
  hasProfile = false,
  profile = null,
  onStartInterview,
}: Props) {
  const t = useTranslations("workbench.profile.uploader");
  const productName = useTranslations("common")("productName");
  const steps = t.raw("steps") as string[];
  const [busy, setBusy] = useState(false);
  const [uploadPercent, setUploadPercent] = useState<number | null>(null);
  const [dragOver, setDragOver] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [starting, setStarting] = useState<StartMode | null>(null);
  const [pasteOpen, setPasteOpen] = useState(false);
  const [pasteText, setPasteText] = useState("");

  async function startWithoutResume(mode: StartMode) {
    if (!onStartInterview) return;
    setStarting(mode);
    setError(null);
    try {
      onStartInterview(await createProfile(), mode);
    } catch (err) {
      setError(userFacingApiError(err, t("createEmptyFailed")));
    } finally {
      setStarting(null);
    }
  }

  const pasteChars = pasteText.trim().length;

  async function submitPaste() {
    if (pasteChars < MIN_PASTE_CHARS) return;
    setBusy(true);
    setError(null);
    try {
      // Same hand-off as upload: the profile comes back with its source still
      // parsing, so the caller switches to the progress card rather than waiting
      // out a model call behind a spinner.
      const nextProfile = await ingestProfileText(pasteText);
      setPasteText("");
      setPasteOpen(false);
      onUploaded(nextProfile);
    } catch (err) {
      setError(userFacingApiError(err, t("pasteFailed")));
    } finally {
      setBusy(false);
    }
  }

  const handleFile = useCallback(
    async (file: File) => {
      if (file.size > MAX_UPLOAD_BYTES) {
        setError(t("fileTooLarge"));
        return;
      }
      setBusy(true);
      setUploadPercent(0);
      setError(null);
      try {
        const nextProfile = await uploadProfileWithProgress(file, setUploadPercent);
        onUploaded(nextProfile);
      } catch (err) {
        setError(userFacingApiError(err, t("uploadFailed")));
      } finally {
        setBusy(false);
        setUploadPercent(null);
      }
    },
    [onUploaded, t],
  );

  async function onChange(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    // Clear synchronously: a successful upload can unmount this input.
    // It also lets selecting the same file fire change after a failed attempt.
    e.currentTarget.value = "";
    await handleFile(file);
  }

  async function onDrop(e: React.DragEvent) {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files?.[0];
    if (file) await handleFile(file);
  }

  if (isProfileParseInFlight(profile)) {
    return (
      <ProfileParseProgress
        source={latestProfileSource(profile)}
        replacing={busy}
        error={error}
        onFileSelected={onChange}
      />
    );
  }

  const failedSource = latestProfileSource(profile);
  if (failedSource?.parse_status === "failed") {
    return (
      <section className="rounded-2xl border border-red-200 bg-red-50/60 p-5" role="alert">
        <h3 className="text-sm font-semibold text-red-900">{t("parseFailedTitle")}</h3>
        <p className="mt-2 break-words text-sm text-red-800">{failedSource.parse_error || t("parseFailedFallback")}</p>
        <p className="mt-2 text-xs text-ink-600">
          {hasProfileFacts(profile) ? t("parseFailedKept") : t("parseFailedNoProfile")}
        </p>
        <label className="btn btn-sm btn-secondary mt-4 cursor-pointer">
          {busy ? t("uploading") : t("reuploadParse")}
          <input type="file" className="sr-only" accept={ACCEPTED_RESUME_TYPES} disabled={busy} onChange={onChange} />
        </label>
        {onStartInterview ? (
          <div className="mt-4 border-t border-red-200 pt-4">
            <p className="text-xs text-ink-600">{t("startFromBlankHint")}</p>
            <div className="mt-2 flex flex-wrap gap-2">
              <button type="button" disabled={starting !== null || busy} onClick={() => void startWithoutResume("interview")} className="btn btn-sm btn-secondary">
                {starting === "interview" ? t("preparing") : t("startFromScratch")}
              </button>
              <button type="button" disabled={starting !== null || busy} onClick={() => void startWithoutResume("chat")} className="btn btn-sm btn-ghost">
                {starting === "chat" ? t("preparing") : t("chatWithProduct", { product: productName })}
              </button>
            </div>
          </div>
        ) : null}
        {error ? <p className="mt-2 text-sm text-red-800">{error}</p> : null}
      </section>
    );
  }

  if (hasProfile) {
    return (
      <div className="card-sunken flex flex-wrap items-center justify-between gap-3 px-4 py-3">
        <p className="text-sm text-ink-600">{t("replaceHint")}</p>
        <label className="btn btn-sm btn-secondary cursor-pointer">
          {busy ? t("uploading") : t("reupload")}
          <input
            type="file"
            className="sr-only"
            accept={ACCEPTED_RESUME_TYPES}
            disabled={busy}
            onChange={onChange}
          />
        </label>
        {error ? (
          <div className="notice notice-danger w-full" role="alert">
            <span>{error}</span>
          </div>
        ) : null}
      </div>
    );
  }

  return (
    <div
      onDragOver={(e) => {
        e.preventDefault();
        setDragOver(true);
      }}
      onDragLeave={() => setDragOver(false)}
      onDrop={onDrop}
      className={`relative overflow-hidden rounded-2xl border border-dashed p-10 text-center transition ${
        dragOver
          ? "border-brand-400 bg-brand-50/70 shadow-raised"
          : "border-surface-border-strong bg-sheen shadow-card"
      }`}
    >
      {/* Soft brand glow, kept well under the content so text contrast is unaffected. */}
      <div
        className="pointer-events-none absolute -top-16 left-1/2 h-48 w-[28rem] -translate-x-1/2 rounded-full bg-brand-200/35 blur-3xl"
        aria-hidden
      />
      <div className="relative mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-600 text-white shadow-brand">
        <svg className="h-7 w-7" fill="none" viewBox="0 0 24 24" stroke="currentColor" aria-hidden>
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            strokeWidth={1.5}
            d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"
          />
        </svg>
      </div>
      <h2 className="relative mt-5 text-xl font-semibold tracking-tight text-ink-900">
        {t("startTitle")}
      </h2>
      <p className="relative mx-auto mt-2 max-w-prose text-sm leading-relaxed text-ink-500">
        {t("startDescription")}
      </p>
      {onStartInterview ? (
        <section className="relative mx-auto mt-6 w-full max-w-2xl rounded-2xl border border-brand-200 bg-brand-50/70 p-4 text-left shadow-sm">
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
            <div className="min-w-0">
              <p className="text-sm font-semibold text-ink-900">{t("noResumeTitle")}</p>
              <p className="mt-1 text-xs leading-relaxed text-ink-600">
                {t("noResumeDescription", { product: productName })}
              </p>
            </div>
            <div className="flex shrink-0 flex-wrap gap-2">
              <button type="button" onClick={() => void startWithoutResume("chat")} disabled={starting !== null} className="btn btn-sm btn-primary">
                {starting === "chat" ? t("preparing") : t("chatWithProduct", { product: productName })}
              </button>
              <button type="button" onClick={() => void startWithoutResume("interview")} disabled={starting !== null} className="btn btn-sm btn-secondary">
                {starting === "interview" ? t("preparing") : t("answerQuestions")}
              </button>
            </div>
          </div>
        </section>
      ) : null}
      <p className="relative mt-5 text-xs text-ink-500">{t("oldResumeHint")}</p>
      <label className="btn btn-lg btn-primary-emphasis relative mt-2 cursor-pointer">
        {busy ? (
          uploadPercent === null
            ? t("creatingProfile")
            : uploadPercent >= 100
              ? t("savingFile")
              : t("uploadProgress", { percent: uploadPercent })
        ) : t("chooseFile")}
        <input
          type="file"
          className="sr-only"
          accept={ACCEPTED_RESUME_TYPES}
          disabled={busy}
          onChange={onChange}
        />
      </label>
      {busy && uploadPercent !== null ? (
        <div className="relative mx-auto mt-3 h-1.5 w-full max-w-xs overflow-hidden rounded-full bg-brand-100" aria-label={t("uploadProgressAria", { percent: uploadPercent })}>
          <div className="h-full rounded-full bg-brand-600 transition-[width] duration-150" style={{ width: `${uploadPercent}%` }} />
        </div>
      ) : null}
      <p className="relative mt-3 text-xs text-ink-500">{t("dragHere")}</p>

      {/* Second way in: text. A resume that lives in a chat message, or a paragraph the
          user would rather type than save as a file, used to require creating a `.txt`
          first. Same parse pipeline as upload once submitted. */}
      <div className="relative mx-auto mt-6 max-w-prose border-t border-surface-border pt-5 text-left">
        {!pasteOpen ? (
          <div className="text-center">
            <button
              type="button"
              onClick={() => setPasteOpen(true)}
              className="btn btn-md btn-secondary"
            >
              {t("pasteContent")}
            </button>
            <p className="mt-2 text-xs text-ink-500">
              {t("pasteHint")}
            </p>
          </div>
        ) : (
          <div>
            <label
              htmlFor="profile-paste"
              className="block text-sm font-medium text-ink-800"
            >
              {t("pasteLabel")}
            </label>
            <p className="mt-1 text-xs leading-relaxed text-ink-500">
              {t("pasteFormatHint")}
            </p>
            <textarea
              id="profile-paste"
              value={pasteText}
              onChange={(e) => setPasteText(e.target.value)}
              rows={8}
              disabled={busy}
              placeholder={t("pastePlaceholder")}
              className="field mt-3 min-h-[11rem] w-full resize-y leading-relaxed"
            />
            <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
              <p className="text-xs text-ink-500">
                {pasteChars === 0
                  ? t("minChars", { min: MIN_PASTE_CHARS })
                  : pasteChars < MIN_PASTE_CHARS
                    ? t("charsRemaining", { remaining: MIN_PASTE_CHARS - pasteChars })
                    : t("charsCount", { count: pasteChars })}
              </p>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => {
                    setPasteOpen(false);
                    setError(null);
                  }}
                  disabled={busy}
                  className="btn btn-sm btn-ghost"
                >
                  {t("cancel")}
                </button>
                <button
                  type="button"
                  onClick={() => void submitPaste()}
                  disabled={busy || pasteChars < MIN_PASTE_CHARS}
                  className="btn btn-sm btn-primary"
                >
                  {busy ? t("building") : t("startOrganizing")}
                </button>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* What happens next: removes the "I uploaded, now what?" gap. */}
      <ul className="relative mx-auto mt-8 flex max-w-xl flex-wrap items-center justify-center gap-x-5 gap-y-2 border-t border-surface-border pt-5">
        {steps.map((text, idx) => (
          <li key={text} className="flex items-center gap-1.5 text-xs text-ink-500">
            <span className="flex h-4 w-4 items-center justify-center rounded-full bg-ink-100 text-micro font-semibold text-ink-500">
              {idx + 1}
            </span>
            {text}
          </li>
        ))}
      </ul>

      {error ? (
        <div className="notice notice-danger relative mt-5 text-left" role="alert">
          <span>{error}</span>
        </div>
      ) : null}
    </div>
  );
}
