"use client";

import {
  type Profile,
  type ProfileEducation,
  type ProfileExperience,
} from "@/lib/api/profile";
import { useTranslations } from "next-intl";

import type { ProfileDraftController } from "@/lib/hooks/useProfileDraft";
import { ProfilePhotoField } from "@/components/resume/ProfilePhotoField";
import { experienceLabel, type AgentUiFocus } from "@/lib/ui-context";

type Props = {
  profile: Profile;
  editor: ProfileDraftController;
  onSaved: (profile: Profile) => void;
  focusPath?: string | null;
  onUiFocus?: (focus: AgentUiFocus) => void;
};

function newExpId(): string {
  return `exp_${Math.random().toString(36).slice(2, 10)}`;
}

function newEduId(): string {
  return `edu_${Math.random().toString(36).slice(2, 10)}`;
}

function emptyExperience(): ProfileExperience {
  return {
    id: newExpId(),
    company: "",
    title: "",
    start_date: "",
    end_date: null,
    highlights: [""],
    skills: [],
  };
}

function emptyEducation(): ProfileEducation {
  return { id: newEduId(), school: "", degree: null, major: null };
}

export function ProfileStudioEditor({ profile, editor, onSaved, focusPath = null, onUiFocus }: Props) {
  const t = useTranslations("workbench.profile.studio");
  const tp = useTranslations("workbench.profile");
  const product = useTranslations("common")("productName");
  const { draft, setPayload } = editor;
  if (!draft || draft.base.id !== profile.id) return null;
  const payload = draft.payload;

  function patchExperience(index: number, patch: Partial<ProfileExperience>) {
    setPayload((prev) => {
      const experiences = [...prev.experiences];
      experiences[index] = { ...experiences[index], ...patch };
      return { ...prev, experiences };
    });
  }

  function patchHighlight(expIndex: number, hlIndex: number, value: string) {
    setPayload((prev) => {
      const experiences = [...prev.experiences];
      const highlights = [...(experiences[expIndex].highlights ?? [])];
      highlights[hlIndex] = value;
      experiences[expIndex] = { ...experiences[expIndex], highlights };
      return { ...prev, experiences };
    });
  }

  function addHighlight(expIndex: number) {
    setPayload((prev) => {
      const experiences = [...prev.experiences];
      const highlights = [...(experiences[expIndex].highlights ?? []), ""];
      experiences[expIndex] = { ...experiences[expIndex], highlights };
      return { ...prev, experiences };
    });
  }

  // Shared control style lives in globals.css so every form in the app matches.
  const inputClass = "field";

  return (
    <div className="space-y-5">
      <div role="status" className="sticky top-0 z-20 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-surface-border bg-surface p-3 shadow-sm">
        <span className="text-sm text-ink-700">{editor.busy ? t("saving") : editor.dirty ? t("unsaved") : t("saved")}</span>
        <button type="button" onClick={() => void editor.save()} disabled={editor.busy || !editor.dirty || Boolean(draft.conflict)} className="btn btn-sm btn-primary">
          {editor.busy ? t("saving") : t("save")}
        </button>
        {editor.message ? <p className="w-full text-sm text-ink-700">{editor.message}</p> : null}
        {draft.conflict ? <div role="alert" className="w-full text-sm text-danger-700">
          {t("conflictBody")}
          <button type="button" onClick={editor.downloadDraft} className="btn btn-sm btn-secondary mt-2">{t("downloadDraft")}</button>
          <button type="button" onClick={editor.discard} disabled={editor.busy} className="btn btn-sm btn-secondary mt-2">{t("discard")}</button>
        </div> : null}
      </div>
      <section className="card card-pad">
        <h3 className="label-meta">{t("basicInfo")}</h3>
        {/* The photo saves through its own endpoints the moment it changes, so it sits
            above the form fields rather than inside the block this form's Save button
            commits — see the note in `ProfilePhotoField`. `onSaved` is the editor's
            own handler, which refreshes `profile` and therefore `expected_version`. */}
        <div className="mt-4">
          <p className="mb-2 text-sm font-medium text-ink-800">{t("photoTitle")}</p>
          <ProfilePhotoField profile={profile} onSaved={onSaved} />
        </div>
        <div className="mt-5 grid gap-4 sm:grid-cols-2">
          <label className="block text-sm sm:col-span-2">
            <span className="mb-1.5 block font-medium text-ink-800">{t("name")}</span>
            <input
              className={inputClass}
              value={payload.contact.name ?? ""}
              onChange={(e) =>
                setPayload((p) => ({
                  ...p,
                  contact: { ...p.contact, name: e.target.value },
                }))
              }
            />
          </label>
          <label className="block text-sm">
            <span className="mb-1.5 block font-medium text-ink-800">{t("email")}</span>
            <input
              type="email"
              className={inputClass}
              value={payload.contact.email ?? ""}
              onChange={(e) =>
                setPayload((p) => ({
                  ...p,
                  contact: { ...p.contact, email: e.target.value || null },
                }))
              }
            />
          </label>
          <label className="block text-sm">
            <span className="mb-1.5 block font-medium text-ink-800">{t("phone")}</span>
            <input
              className={inputClass}
              value={payload.contact.phone ?? ""}
              onChange={(e) =>
                setPayload((p) => ({
                  ...p,
                  contact: { ...p.contact, phone: e.target.value || null },
                }))
              }
            />
          </label>
          <label className="block text-sm sm:col-span-2">
            <span className="mb-1.5 block font-medium text-ink-800">{t("location")}</span>
            <input
              className={inputClass}
              value={payload.contact.location ?? ""}
              onChange={(e) =>
                setPayload((p) => ({
                  ...p,
                  contact: { ...p.contact, location: e.target.value || null },
                }))
              }
            />
          </label>
        </div>
        <label className="mt-4 block text-sm">
          <span className="mb-1.5 block font-medium text-ink-800">{t("summary")}</span>
          <textarea
            className={`${inputClass} min-h-28 leading-relaxed`}
            value={payload.summary ?? ""}
            onChange={(e) => setPayload((p) => ({ ...p, summary: e.target.value }))}
          />
        </label>
      </section>

      <section className="card card-pad">
        <div className="flex items-center justify-between gap-2">
          <h3 className="label-meta">{t("experienceSection")}</h3>
          <button
            type="button"
            onClick={() =>
              setPayload((p) => ({
                ...p,
                experiences: [emptyExperience(), ...p.experiences],
              }))
            }
            className="btn btn-sm btn-secondary"
          >
            {t("addExperience")}
          </button>
        </div>

        {!payload.experiences.length ? (
          <div className="card-sunken mt-4 px-4 py-10 text-center">
            <p className="mx-auto max-w-prose text-sm leading-relaxed text-ink-500">
              {t("experienceEmpty", { product })}
            </p>
          </div>
        ) : (
          <div className="mt-4 space-y-4">
            {payload.experiences.map((exp, expIndex) => (
              <div
                key={exp.id}
                data-path={`experiences[${expIndex}]`}
                onClick={() =>
                  onUiFocus?.({
                    path: `experiences[${expIndex}]`,
                    kind: "experience",
                    label: experienceLabel(exp.company, exp.title, tp),
                  })
                }
                className={`rounded-xl bg-surface-sunken p-4 ring-1 ring-inset transition ${
                  focusPath === `experiences[${expIndex}]` ||
                  (focusPath?.startsWith(`experiences[${expIndex}].`) ?? false)
                    ? "ring-2 ring-brand-500"
                    : "ring-surface-border"
                }`}
              >
                <div className="grid gap-3 sm:grid-cols-2">
                  <label className="block text-sm">
                    <span className="mb-1.5 block font-medium text-ink-800">{t("company")}</span>
                    <input
                      className={inputClass}
                      value={exp.company}
                      onChange={(e) => patchExperience(expIndex, { company: e.target.value })}
                    />
                  </label>
                  <label className="block text-sm">
                    <span className="mb-1.5 block font-medium text-ink-800">{t("position")}</span>
                    <input
                      className={inputClass}
                      value={exp.title}
                      onChange={(e) => patchExperience(expIndex, { title: e.target.value })}
                    />
                  </label>
                  <label className="block text-sm">
                    <span className="mb-1.5 block font-medium text-ink-800">{t("start")}</span>
                    <input
                      className={inputClass}
                      placeholder="2020-01"
                      value={exp.start_date}
                      onChange={(e) => patchExperience(expIndex, { start_date: e.target.value })}
                    />
                  </label>
                  <label className="block text-sm">
                    <span className="mb-1.5 block font-medium text-ink-800">{t("end")}</span>
                    <input
                      className={inputClass}
                      placeholder={t("present")}
                      value={exp.end_date ?? ""}
                      onChange={(e) =>
                        patchExperience(expIndex, { end_date: e.target.value || null })
                      }
                    />
                  </label>
                </div>

                {/* The scope line. Edited here as well as asked in the interview,
                    because an uploaded resume rarely states it and the generated block
                    opens with it: without this field the 先总后分 layer is only
                    reachable by users who came in through the interview. */}
                <label className="mt-3 block text-sm">
                  <span className="mb-1.5 block font-medium text-ink-800">
                    {t("scopeLabel")}
                  </span>
                  <textarea
                    data-path={`experiences[${expIndex}].scope`}
                    className={`${inputClass} min-h-[3.5rem] leading-relaxed`}
                    placeholder={t("scopePlaceholder")}
                    value={exp.scope ?? ""}
                    onChange={(e) =>
                      patchExperience(expIndex, { scope: e.target.value || null })
                    }
                  />
                  <span className="mt-1 block text-xs leading-relaxed text-ink-500">
                    {t("scopeHint")}
                  </span>
                </label>

                <div className="mt-3">
                  <div className="mb-2 flex items-center justify-between">
                    <span className="label-meta">{t("highlights")}</span>
                    <button
                      type="button"
                      onClick={() => addHighlight(expIndex)}
                      className="btn btn-sm btn-ghost text-brand-700 hover:text-brand-800"
                    >
                      {t("addHighlight")}
                    </button>
                  </div>
                  <div className="space-y-2">
                    {(exp.highlights?.length ? exp.highlights : [""]).map((hl, hlIndex) => (
                      <textarea
                        key={hlIndex}
                        data-path={`experiences[${expIndex}].highlights[${hlIndex}]`}
                        className={`${inputClass} min-h-[4.5rem] leading-relaxed`}
                        placeholder={t("highlightPlaceholder")}
                        value={hl}
                        onFocus={() =>
                          onUiFocus?.({
                            path: `experiences[${expIndex}].highlights[${hlIndex}]`,
                            kind: "highlight",
                            label: t("highlightLabel", {
                              experience: experienceLabel(exp.company, exp.title, tp),
                              index: hlIndex + 1,
                            }),
                            excerpt: hl,
                          })
                        }
                        onChange={(e) => patchHighlight(expIndex, hlIndex, e.target.value)}
                      />
                    ))}
                  </div>
                </div>

                <button
                  type="button"
                  onClick={() =>
                    setPayload((p) => ({
                      ...p,
                      experiences: p.experiences.filter((_, i) => i !== expIndex),
                    }))
                  }
                  className="btn btn-sm btn-ghost mt-3 text-danger-700 hover:bg-danger-50 hover:text-danger-700"
                >
                  {t("deleteExperience")}
                </button>
              </div>
            ))}
          </div>
        )}
      </section>

      <section className="card card-pad">
        <div className="flex items-center justify-between gap-2">
          <h3 className="label-meta">{t("educationSection")}</h3>
          <button
            type="button"
            onClick={() =>
              setPayload((p) => ({
                ...p,
                education: [...p.education, emptyEducation()],
              }))
            }
            className="btn btn-sm btn-secondary"
          >
            {t("add")}
          </button>
        </div>
        <div className="mt-4 space-y-3">
          {payload.education.map((edu, eduIndex) => (
            <div key={edu.id} className="grid gap-3 rounded-xl bg-surface-sunken p-3 ring-1 ring-inset ring-surface-border sm:grid-cols-2">
              <input
                className={inputClass}
                placeholder={t("school")}
                value={edu.school}
                onChange={(e) => {
                  const education = [...payload.education];
                  education[eduIndex] = { ...edu, school: e.target.value };
                  setPayload((p) => ({ ...p, education }));
                }}
              />
              <input
                className={inputClass}
                placeholder={t("degreeMajor")}
                value={[edu.degree, edu.major].filter(Boolean).join(" · ")}
                onChange={(e) => {
                  const education = [...payload.education];
                  education[eduIndex] = { ...edu, degree: e.target.value, major: null };
                  setPayload((p) => ({ ...p, education }));
                }}
              />
            </div>
          ))}
        </div>
      </section>


    </div>
  );
}
