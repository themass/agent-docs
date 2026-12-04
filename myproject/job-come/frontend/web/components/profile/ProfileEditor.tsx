"use client";

import { useTranslations } from "next-intl";
import { userFacingApiError } from "@/lib/api/user-error";

import { useState } from "react";

import { updateProfile, type Profile } from "@/lib/api/profile";

type Props = {
  profile: Profile;
  onSaved: (profile: Profile) => void;
};

export function ProfileEditor({ profile, onSaved }: Props) {
  const t = useTranslations("workbench.profile.editor");
  const [open, setOpen] = useState(false);
  const [summary, setSummary] = useState(profile.payload.summary ?? "");
  const [name, setName] = useState(profile.payload.contact.name ?? "");
  const [email, setEmail] = useState(profile.payload.contact.email ?? "");
  const [phone, setPhone] = useState(profile.payload.contact.phone ?? "");
  const [location, setLocation] = useState(profile.payload.contact.location ?? "");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  async function save() {
    setBusy(true);
    setMessage(null);
    try {
      const next = await updateProfile(
        profile.id,
        {
          ...profile.payload,
          summary,
          contact: {
            ...profile.payload.contact,
            name,
            email: email || null,
            phone: phone || null,
            location: location || null,
          },
        },
        profile.version,
      );
      onSaved(next);
      setMessage(t("saved"));
    } catch (err) {
      setMessage(userFacingApiError(err, t("saveFailed")));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="card">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="flex w-full items-center justify-between rounded-xl px-4 py-3.5 text-left transition hover:bg-ink-50 sm:px-5"
        aria-expanded={open}
      >
        <div>
          <p className="text-sm font-semibold text-ink-900">{t("quickEdit")}</p>
          <p className="mt-0.5 text-xs text-ink-500">{t("quickEditHint")}</p>
        </div>
        <svg
          className={`h-5 w-5 text-ink-400 transition ${open ? "rotate-180" : ""}`}
          fill="none"
          viewBox="0 0 24 24"
          stroke="currentColor"
        >
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      {open ? (
        <div className="space-y-4 border-t border-surface-border px-4 pb-5 pt-4 sm:px-5">
          <div className="grid gap-4 sm:grid-cols-2">
            <label className="block text-sm">
              <span className="mb-1.5 block font-medium text-ink-800">{t("name")}</span>
              <input
                className="field"
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
            </label>
            <label className="block text-sm">
              <span className="mb-1.5 block font-medium text-ink-800">{t("location")}</span>
              <input
                className="field"
                value={location}
                onChange={(e) => setLocation(e.target.value)}
              />
            </label>
            <label className="block text-sm">
              <span className="mb-1.5 block font-medium text-ink-800">{t("email")}</span>
              <input
                type="email"
                className="field"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </label>
            <label className="block text-sm">
              <span className="mb-1.5 block font-medium text-ink-800">{t("phone")}</span>
              <input
                className="field"
                value={phone}
                onChange={(e) => setPhone(e.target.value)}
              />
            </label>
          </div>
          <label className="block text-sm">
            <span className="mb-1.5 block font-medium text-ink-800">{t("summary")}</span>
            <textarea
              className="field min-h-28 leading-relaxed"
              value={summary}
              onChange={(e) => setSummary(e.target.value)}
            />
          </label>
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={save}
              disabled={busy}
              className="btn btn-md btn-primary"
            >
              {busy ? t("saving") : t("save")}
            </button>
            {message ? (
              <p
                className={`text-sm ${message === t("saved") ? "text-success-700" : "text-danger-700"}`}
                role="status"
              >
                {message}
              </p>
            ) : null}
          </div>
        </div>
      ) : null}
    </div>
  );
}
