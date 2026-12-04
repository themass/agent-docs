"use client";

import { useTranslations } from "next-intl";

import type { Profile, ProfilePayload } from "@/lib/api/profile";
import type { ProfileDraftController } from "@/lib/hooks/useProfileDraft";
import type { AgentUiContext, AgentUiFocus } from "@/lib/ui-context";
import { experienceLabel } from "@/lib/ui-context";
import { ProfilePhotoField } from "@/components/resume/ProfilePhotoField";
import { InlineProfileField } from "./InlineProfileField";
import { DocumentSection, DraftStringList, EducationAndSkills, RemoveDraftItem } from "./ProfileDocumentSections";

type Props = {
  profile: Profile;
  editor: ProfileDraftController;
  warning?: string | null;
  sourceLocale: string;
  onProfileChange?: (profile: Profile) => void;
  onRelocalize?: (locale: "zh-CN" | "en-US") => void;
  uiContext?: AgentUiContext | null;
  onUiFocus?: (focus: AgentUiFocus) => void;
};

export function ProfileDocumentEditor({ profile, editor, warning, sourceLocale, onProfileChange, onRelocalize, uiContext, onUiFocus }: Props) {
  const t = useTranslations("workbench.profile.documentEditor");
  const tp = useTranslations("workbench.profile");
  const product = useTranslations("common")("productName");
  if (!editor.draft || editor.draft.base.id !== profile.id) return null;
  const payload = editor.draft.payload;
  const contact = payload.contact;
  const patch = (values: Partial<ProfilePayload>) => editor.setPayload(p => ({...p,...values}));
  const patchContact = (key: "name" | "email" | "phone" | "location", value: string) => editor.setPayload(p => ({...p,contact:{...p.contact,[key]:value || null}}));
  return <article aria-label={t("articleAria")} className="space-y-6">
    <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-ink-500">
      <p>{t("editHint")}</p>
      <span className="badge badge-neutral">{t("versionBadge", { version: profile.version })}</span>
    </div>
    {warning ? <p role="status" className="notice notice-warn text-sm">{warning}</p> : null}
    {editor.draft.conflict ? <div role="alert" className="notice notice-danger flex-col items-start">
      <p>{t("conflictBody")}</p>
      <div className="flex flex-wrap gap-2"><button type="button" className="btn btn-sm btn-secondary" onClick={editor.downloadDraft}>{t("downloadDraft")}</button><button type="button" className="btn btn-sm btn-secondary" disabled={editor.busy} onClick={editor.discard}>{t("discard")}</button></div>
    </div> : null}
    <section className="card card-pad">
      <h2 className="text-3xl font-semibold text-ink-900"><InlineProfileField label={t("name")} value={contact.name} placeholder={t("namePlaceholder")} onChange={value => patchContact("name",value)} /></h2>
      <div className="mt-2 grid gap-x-6 sm:grid-cols-2 text-sm text-ink-600">{(["location","email","phone"] as const).map(key => <InlineProfileField key={key} label={t(key)} value={contact[key]} placeholder={t(`${key}Placeholder`)} onChange={value => patchContact(key,value)} />)}</div>
      <div className="mt-2 space-y-1">{(contact.links ?? []).map((link,index) => <div key={index} className="flex flex-wrap gap-2 text-sm text-ink-600">
        <InlineProfileField label={t("linkNameLabel", { index: index + 1 })} value={link.type} placeholder={t("linkNamePlaceholder")} onChange={type => editor.setPayload(p => ({...p,contact:{...p.contact,links:(p.contact.links ?? []).map((item,i) => i === index ? {...item,type} : item)}}))} />
        <div className="min-w-0 flex-1"><InlineProfileField label={t("linkUrlLabel", { index: index + 1 })} value={link.url} placeholder="https://" onChange={url => editor.setPayload(p => ({...p,contact:{...p.contact,links:(p.contact.links ?? []).map((item,i) => i === index ? {...item,url} : item)}}))} /></div>
        <RemoveDraftItem label={t("linkRemoveLabel", { index: index + 1 })} onRemove={() => editor.setPayload(p => ({...p,contact:{...p.contact,links:(p.contact.links ?? []).filter((_,i) => i !== index)}}))} />
      </div>)}<button type="button" className="btn btn-sm btn-ghost text-brand-700" onClick={() => editor.setPayload(p => ({...p,contact:{...p.contact,links:[...(p.contact.links ?? []),{type:"",url:""}]}}))}>{t("addLink")}</button></div>
      {onProfileChange ? <div className="mt-4 border-t border-surface-border pt-4"><p className="mb-2 text-xs text-ink-500">{t("photoTitle")}</p><ProfilePhotoField profile={profile} onSaved={onProfileChange} /></div> : null}
      {onRelocalize ? <div className="mt-4 flex flex-wrap items-center gap-2 text-xs text-ink-500"><span>{t("sourceLanguage")}</span><div className="segment">{(["zh-CN","en-US"] as const).map(locale => <button key={locale} type="button" disabled={editor.dirty || editor.busy} aria-pressed={sourceLocale.startsWith(locale === "en-US" ? "en" : "zh")} onClick={() => onRelocalize(locale)} className={`segment-item ${sourceLocale.startsWith(locale === "en-US" ? "en" : "zh") ? "segment-item-active" : ""}`}>{locale === "zh-CN" ? t("chinese") : t("english")}</button>)}</div><span>{editor.dirty ? t("dirtyLanguageHint") : t("relocalizeHint")}</span></div> : null}
    </section>
    <DocumentSection title={t("summarySection")}><InlineProfileField label={t("summarySection")} value={payload.summary} multiline placeholder={t("summaryPlaceholder")} onChange={summary => patch({summary})} onFocus={() => onUiFocus?.({path:"summary",kind:"summary",label:t("summarySection")})} /></DocumentSection>
    <DocumentSection title={t("experienceSection")} action={<button type="button" className="btn btn-sm btn-secondary" onClick={() => editor.setPayload(p => ({...p,experiences:[{id:`exp_${crypto.randomUUID()}`,company:"",title:"",start_date:"",end_date:null,scope:null,highlights:[],skills:[]},...p.experiences]}))}>{t("addExperience")}</button>}>
      {!payload.experiences.length ? <p className="text-sm text-ink-400">{t("experienceEmpty", { product })}</p> : null}
      {payload.experiences.map((exp,index) => {
        const path = `experiences[${index}]`;
        const label = experienceLabel(exp.company,exp.title,tp);
        const change = (values: Partial<typeof exp>) => editor.setPayload(p => ({...p,experiences:p.experiences.map(e => e.id === exp.id ? {...e,...values} : e)}));
        const focus = (subpath = path) => onUiFocus?.({path:subpath,kind:subpath.includes("highlights") ? "highlight" : "experience",label});
        return <section key={exp.id} data-path={path} className={`card card-pad ${uiContext?.focus?.path?.startsWith(path) ? "ring-2 ring-brand-500" : ""}`}>
          <div className="flex items-start justify-between gap-3"><h4 className="min-w-0 text-lg font-semibold"><InlineProfileField label={t("experienceTitleLabel", { index: index + 1 })} value={exp.title} placeholder={t("experienceTitlePlaceholder")} onFocus={() => focus()} onChange={title => change({title})} /></h4><RemoveDraftItem label={t("experienceTitleLabel", { index: index + 1 })} onRemove={() => editor.setPayload(p => ({...p,experiences:p.experiences.filter(e => e.id !== exp.id)}))} /></div>
          <div className="flex flex-wrap items-center gap-x-4 text-sm text-ink-600">
            <InlineProfileField label={t("experienceCompanyLabel", { index: index + 1 })} value={exp.company} placeholder={t("experienceCompanyPlaceholder")} className="font-medium text-brand-700" onFocus={() => focus()} onChange={company => change({company})} />
            <InlineProfileField label={t("experienceStartLabel", { index: index + 1 })} value={exp.start_date} placeholder={t("experienceStartPlaceholder")} onFocus={() => focus()} onChange={start_date => change({start_date})} /><span aria-hidden="true">—</span>
            <InlineProfileField label={t("experienceEndLabel", { index: index + 1 })} value={exp.end_date} placeholder={t("experienceEndPlaceholder")} onFocus={() => focus()} onChange={end_date => change({end_date:end_date || null})} />
            <InlineProfileField label={t("experienceLocationLabel", { index: index + 1 })} value={exp.location} placeholder={t("experienceLocationPlaceholder")} onChange={location => change({location})} />
          </div>
          <div className="mt-3 text-sm font-medium text-ink-700" data-path={`${path}.scope`}><InlineProfileField label={t("experienceScopeLabel", { index: index + 1 })} value={exp.scope} placeholder={t("experienceScopePlaceholder")} multiline onFocus={() => focus(`${path}.scope`)} onChange={scope => change({scope:scope || null})} /></div>
          <DraftStringList path={`${path}.highlights`} label={t("experienceHighlightsLabel", { index: index + 1 })} items={exp.highlights ?? []} onChange={highlights => change({highlights})} onFocus={i => focus(`${path}.highlights[${i}]`)} />
          <details className="mt-3 text-xs text-ink-500"><summary className="cursor-pointer">{t("relatedSkills")}{exp.skills?.length ? ` · ${exp.skills.join(t("listSeparator"))}` : ""}</summary><DraftStringList label={t("experienceSkillsLabel", { index: index + 1 })} items={exp.skills ?? []} onChange={skills => change({skills})} /></details>
        </section>;
      })}
    </DocumentSection>
    <DocumentSection title={t("projectsSection")} action={<button type="button" className="btn btn-sm btn-secondary" onClick={() => editor.setPayload(p => ({...p,projects:[...(p.projects ?? []),{id:`proj_${crypto.randomUUID()}`,name:"",role:null,description:null,highlights:[]}]}))}>{t("addProject")}</button>}>
      {!(payload.projects ?? []).length ? <p className="text-sm text-ink-400">{t("projectsEmpty")}</p> : null}
      {(payload.projects ?? []).map((project,index) => {
        const change = (values: Partial<typeof project>) => editor.setPayload(p => ({...p,projects:(p.projects ?? []).map(item => item.id === project.id ? {...item,...values} : item)}));
        const focus = (path = `projects[${index}]`) => onUiFocus?.({path,kind:path.includes("highlights") ? "highlight" : "project",label:project.name || t("projectFallback")});
        return <section key={project.id} data-path={`projects[${index}]`} className="card card-pad">
          <div className="flex items-start justify-between gap-3"><h4 className="min-w-0 text-lg font-semibold"><InlineProfileField label={t("projectNameLabel", { index: index + 1 })} value={project.name} placeholder={t("projectNamePlaceholder")} onFocus={() => focus()} onChange={name => change({name})} /></h4><RemoveDraftItem label={t("projectNameLabel", { index: index + 1 })} onRemove={() => editor.setPayload(p => ({...p,projects:(p.projects ?? []).filter(item => item.id !== project.id)}))} /></div>
          <div className="flex flex-wrap gap-x-4 text-sm text-ink-600">
            <InlineProfileField label={t("projectRoleLabel", { index: index + 1 })} value={project.role} placeholder={t("projectRolePlaceholder")} onChange={role => change({role})} />
            <InlineProfileField label={t("projectStartLabel", { index: index + 1 })} value={project.start_date} placeholder={t("projectStartPlaceholder")} onChange={start_date => change({start_date:start_date || null})} />
            <InlineProfileField label={t("projectEndLabel", { index: index + 1 })} value={project.end_date} placeholder={t("projectEndPlaceholder")} onChange={end_date => change({end_date:end_date || null})} />
          </div>
          <InlineProfileField label={t("projectDescriptionLabel", { index: index + 1 })} value={project.description} placeholder={t("projectDescriptionPlaceholder")} multiline onFocus={() => focus()} onChange={description => change({description})} />
          <InlineProfileField label={t("projectScopeLabel", { index: index + 1 })} value={project.scope} placeholder={t("projectScopePlaceholder")} multiline onChange={scope => change({scope})} />
          <DraftStringList path={`projects[${index}].highlights`} label={t("projectHighlightsLabel", { index: index + 1 })} items={project.highlights ?? []} onChange={highlights => change({highlights})} onFocus={i => focus(`projects[${index}].highlights[${i}]`)} />
        </section>;
      })}
    </DocumentSection>
    <EducationAndSkills payload={payload} editor={editor} onUiFocus={onUiFocus} />
  </article>;
}
