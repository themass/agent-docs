"use client";

import { useTranslations } from "next-intl";
import type { ReactNode } from "react";
import type { ProfilePayload } from "@/lib/api/profile";
import type { ProfileDraftController } from "@/lib/hooks/useProfileDraft";
import type { AgentUiFocus } from "@/lib/ui-context";
import { InlineProfileField } from "./InlineProfileField";

export function DocumentSection({ title, action, children }: { title: string; action?: ReactNode; children: ReactNode }) {
  return <section className="space-y-3"><div className="flex items-center justify-between gap-3 border-b border-surface-border pb-2"><h3 className="text-lg font-semibold text-ink-900">{title}</h3>{action}</div>{children}</section>;
}

export function RemoveDraftItem({ label, onRemove }: { label: string; onRemove: () => void }) {
  const t = useTranslations("workbench.profile.sections");
  return <button type="button" className="btn btn-sm btn-ghost text-ink-500 hover:text-danger-700" aria-label={t("removeAria", { label })} onClick={() => {
    if (window.confirm(t("removeConfirm", { label }))) onRemove();
  }}>{t("remove")}</button>;
}

export function DraftStringList({ items, label, onChange, onFocus, path }: {
  items: string[]; label: string; path?: string; onChange: (items: string[]) => void; onFocus?: (index: number) => void;
}) {
  const t = useTranslations("workbench.profile.sections");
  const isSkill = label.toLowerCase().endsWith(t("skillWord").toLowerCase());
  return <div className="space-y-2">
    <ul className="space-y-1">{items.map((value, index) => <li key={index} data-path={path ? `${path}[${index}]` : undefined} className="flex items-start gap-2">
      <span className="mt-4 h-1 w-1 shrink-0 rounded-full bg-brand-400" aria-hidden="true" />
      <div className="min-w-0 flex-1"><InlineProfileField label={t("itemLabel", { label, index: index + 1 })} value={value} multiline onFocus={() => onFocus?.(index)} placeholder={t("bulletPlaceholder")} onChange={(text) => onChange(items.map((item, i) => i === index ? text : item))} /></div>
      <RemoveDraftItem label={t("itemLabel", { label, index: index + 1 })} onRemove={() => onChange(items.filter((_, i) => i !== index))} />
    </li>)}</ul>
    <button type="button" className="btn btn-sm btn-ghost text-brand-700" onClick={() => onChange([...items, ""])}>{t("addPrefix")}{isSkill ? t("addSkill") : t("addBullet")}</button>
  </div>;
}

export function EducationAndSkills({ payload, editor, onUiFocus }: {
  payload: ProfilePayload; editor: ProfileDraftController; onUiFocus?: (focus: AgentUiFocus) => void;
}) {
  const t = useTranslations("workbench.profile.sections");
  return <>
    <DocumentSection title={t("educationSection")} action={<button type="button" className="btn btn-sm btn-secondary" onClick={() => editor.setPayload(p => ({ ...p, education: [...p.education, { id: `edu_${crypto.randomUUID()}`, school: "", degree: null, major: null }] }))}>{t("addEducation")}</button>}>
      {!payload.education.length ? <p className="text-sm text-ink-400">{t("noEducation")}</p> : null}
      {payload.education.map((edu, index) => {
        const patch = (values: Partial<typeof edu>) => editor.setPayload(p => ({ ...p, education: p.education.map(e => e.id === edu.id ? { ...e, ...values } : e) }));
        return <div key={edu.id} data-path={`education[${index}]`} className="rounded-xl border border-surface-border p-4" onFocusCapture={() => onUiFocus?.({path:`education[${index}]`,kind:"education",label:edu.school || t("educationFallback")})}>
          <div className="flex items-start justify-between gap-3"><InlineProfileField label={t("schoolLabel", { index: index + 1 })} value={edu.school} placeholder={t("schoolPlaceholder")} className="font-semibold" onChange={school => patch({ school })} /><RemoveDraftItem label={t("educationRemoveLabel", { index: index + 1 })} onRemove={() => editor.setPayload(p => ({...p, education:p.education.filter(e => e.id !== edu.id)}))} /></div>
          <div className="flex flex-wrap gap-x-4 text-sm text-ink-600">
            <InlineProfileField label={t("degreeLabel", { index: index + 1 })} value={edu.degree} placeholder={t("degreePlaceholder")} onChange={degree => patch({degree})} />
            <InlineProfileField label={t("majorLabel", { index: index + 1 })} value={edu.major} placeholder={t("majorPlaceholder")} onChange={major => patch({major})} />
            <InlineProfileField label={t("educationStartLabel", { index: index + 1 })} value={edu.start_date} placeholder={t("educationStartPlaceholder")} onChange={start_date => patch({start_date:start_date || null})} />
            <InlineProfileField label={t("educationEndLabel", { index: index + 1 })} value={edu.end_date} placeholder={t("educationEndPlaceholder")} onChange={end_date => patch({end_date:end_date || null})} />
          </div>
        </div>;
      })}
    </DocumentSection>
    <DocumentSection title={t("skillsSection")} action={<button type="button" className="btn btn-sm btn-secondary" onClick={() => editor.setPayload(p => ({...p, skills:[...(p.skills ?? []), {name:""}]}))}>{t("addSkillItem")}</button>}>
      <div data-path="skills" className="flex flex-wrap gap-2">{(payload.skills ?? []).map((skill, index) => <div key={index} className="flex items-center rounded-lg border border-surface-border bg-surface-sunken px-2 text-sm">
        <InlineProfileField label={t("skillLabel", { index: index + 1 })} value={skill.name} placeholder={t("skillPlaceholder")} onFocus={() => onUiFocus?.({path:"skills",kind:"skills",label:t("skillsFocus")})} onChange={name => editor.setPayload(p => ({...p, skills:(p.skills ?? []).map((s,i) => i === index ? {...s,name} : s)}))} />
        <RemoveDraftItem label={t("skillLabel", { index: index + 1 })} onRemove={() => editor.setPayload(p => ({...p,skills:(p.skills ?? []).filter((_,i) => i !== index)}))} />
      </div>)}</div>
      {!payload.skills?.length ? <p className="text-sm text-ink-400">{t("skillsEmpty")}</p> : null}
    </DocumentSection>
  </>;
}
