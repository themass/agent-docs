import type { Profile, ProfileSource } from "@/lib/api/profile";

/** Poll interval while waiting for background resume parse. */
export const PROFILE_PARSE_POLL_MS = 5000;

const PARSE_STEPS = [
  { id: "received", label: "已收到简历" },
  { id: "reading", label: "读取文档内容" },
  { id: "extracting", label: "提炼经历与技能" },
  { id: "drafting", label: "生成档案草稿" },
] as const;

type Translator = (key: string) => string;

type ParseStep = { id: string; label: string };

function parseSteps(t?: Translator): ParseStep[] {
  return t ? PARSE_STEPS.map((step) => ({ id: step.id, label: t(`parse.steps.${step.id}`) })) : [...PARSE_STEPS];
}

export type ParseProgressState = {
  currentStep: number;
  currentLabel: string;
  steps: ParseStep[];
};

export function isSourceParseSettled(status: string | undefined): boolean {
  const s = (status ?? "").toLowerCase();
  return s === "done" || s === "failed";
}

export function latestProfileSource(profile: Profile | null | undefined): ProfileSource | undefined {
  return profile?.sources?.reduce<ProfileSource | undefined>((latest, source) => {
    if (!latest) return source;
    const timestamp = Date.parse(source.created_at ?? "");
    const previous = Date.parse(latest.created_at ?? "");
    return Number.isFinite(timestamp) && (!Number.isFinite(previous) || timestamp > previous)
      ? source : latest;
  }, undefined);
}

export function isProfileParseInFlight(profile: Profile | null | undefined): boolean {
  const source = latestProfileSource(profile);
  if (!source) return false;
  return !isSourceParseSettled(source.parse_status);
}

/** Facts are independent of upload records: a failed source is not a profile. */
export function hasProfileFacts(profile: Profile | null | undefined): boolean {
  const payload = profile?.payload;
  return Boolean(
    payload?.contact?.name?.trim() || payload?.contact?.email?.trim() ||
    payload?.contact?.phone?.trim() || payload?.summary?.trim() ||
    payload?.experiences?.length || payload?.education?.length ||
    payload?.projects?.length || payload?.skills?.length,
  );
}

/** A failed replacement may keep the old facts; a failed first upload cannot be confirmed. */
export function isProfileParseBlocking(profile: Profile | null | undefined): boolean {
  return isProfileParseInFlight(profile) || (
    latestProfileSource(profile)?.parse_status === "failed" && !hasProfileFacts(profile)
  );
}

/** Maps backend phases to user-facing status without exposing model/provider implementation details. */
export function parseProgressState(phase: string | null | undefined, t?: Translator): ParseProgressState {
  const key = (phase ?? "").toLowerCase();
  const steps = parseSteps(t);
  const label = (id: string, zh: string) => (t ? t(`parse.phases.${id}`) : zh);

  if (key === "queued") return { currentStep: 0, currentLabel: label("queued", "已收到简历，等待开始处理"), steps };
  if (key === "load_file" || key === "classify") {
    return { currentStep: 1, currentLabel: label("reading", "正在读取文档内容"), steps };
  }
  if (key === "inspect_document") {
    return { currentStep: 1, currentLabel: label("inspect", "正在判断文字是否完整，选择解析方式"), steps };
  }
  if (key === "extract_markdown") {
    return { currentStep: 1, currentLabel: label("markdown", "正在尝试另一种本地文字提取方式"), steps };
  }
  if (key.startsWith("llm_vision_")) {
    return { currentStep: 2, currentLabel: label("vision", "正在识别扫描内容并整理档案"), steps };
  }
  if (key === "extract_text") {
    return { currentStep: 1, currentLabel: label("extract", "正在提取文档文字与结构"), steps };
  }
  if (
    key === "llm_text_docx" ||
    key === "llm_text_pdf" ||
    key === "llm_text_plain" ||
    key === "llm_text" ||
    key === "llm_markitdown_pdf" ||
    key === "llm_markitdown_docx" ||
    key === "llm_vision_docx" ||
    key === "llm_vision_pdf" ||
    key === "llm_vision_image"
  ) {
    return { currentStep: 2, currentLabel: label("llm", "正在提炼经历、项目与技能"), steps };
  }
  if (key === "pick_best") {
    return { currentStep: 3, currentLabel: label("pickBest", "正在生成可编辑档案草稿"), steps };
  }
  return { currentStep: 1, currentLabel: label("fallback", "正在读取并整理简历内容"), steps };
}

export function parsePhaseLabel(phase: string | null | undefined, t?: Translator): string {
  if ((phase ?? "").toLowerCase() === "failed") return t ? t("parse.phases.failed") : "解析失败";
  return parseProgressState(phase, t).currentLabel;
}

export function parseWaitSeconds(source: ProfileSource | undefined): number | null {
  if (!source?.created_at) return null;
  const started = Date.parse(source.created_at);
  if (Number.isNaN(started)) return null;
  return Math.max(0, Math.floor((Date.now() - started) / 1000));
}
