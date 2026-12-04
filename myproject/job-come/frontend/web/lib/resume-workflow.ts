import type { Profile } from "@/lib/api/profile";
import { hasProfileFacts, isProfileParseBlocking } from "@/lib/profile-parse";

export type StudioStep = "review" | "elevate" | "export";

export type WorkflowStep = {
  id: "upload" | "review" | "elevate" | "export";
  label: string;
  done: boolean;
  active: boolean;
  disabled?: boolean;
  /** Shown on hover when the step is locked, so the block is self-explaining. */
  hint?: string;
};

type WorkflowState = {
  hasElevatePreview: boolean;
  hasExported: boolean;
  currentStep?: StudioStep;
  /** When the user chose「对话/逐项填写」on step 1 without uploading yet. */
  uploadComplete?: boolean;
};

/** True once the user uploaded/pasted a resume or added any profile facts (not a bare `createProfile` shell). */
export function profilePastUploadStep(profile: Profile | null): boolean {
  if (!profile) return false;
  return profile.sources?.some(source => source.parse_status === "done") || hasProfileFacts(profile);
}

type Translator = (key: string) => string;

function workflowLabels(t?: Translator) {
  return t
    ? {
        upload: t("workflow.steps.upload"),
        review: t("workflow.steps.review"),
        elevate: t("workflow.steps.elevate"),
        export: t("workflow.steps.export"),
        uploadDone: t("workflow.hints.uploadDone"),
        exportLocked: t("workflow.hints.exportLocked"),
      }
    : {
        upload: "上传解析",
        review: "核对确认",
        elevate: "优化预览",
        export: "导出",
        uploadDone: "已完成；需要替换请在下方重新上传",
        exportLocked: "先在「优化预览」生成一份优化稿",
      };
}

export function computeWorkflowSteps(
  profile: Profile | null,
  state: WorkflowState,
  t?: Translator,
): WorkflowStep[] {
  const labels = workflowLabels(t);
  const hasProfile = Boolean(profile);
  const parsing = isProfileParseBlocking(profile);
  const pastUpload = !parsing && (state.uploadComplete ?? profilePastUploadStep(profile));
  const isConfirmed = profile?.status === "confirmed";
  const canElevate = isConfirmed && !parsing;
  // Step 4 is about turning a finished draft into files. Without a draft there is
  // nothing to check or download, so the step stays locked rather than opening an
  // empty page.
  const canExport = canElevate && state.hasElevatePreview;

  const uploadDone = pastUpload;
  const reviewDone = isConfirmed && !parsing;
  const elevateDone = state.hasElevatePreview && !parsing;
  const exportDone = state.hasExported && !parsing;

  const current = state.currentStep;
  const activeId: WorkflowStep["id"] = !hasProfile || !pastUpload
    ? "upload"
    : current === "review" || current === "elevate" || current === "export"
      ? current
      : !reviewDone
        ? "review"
        : "elevate";

  return [
    {
      id: "upload",
      label: labels.upload,
      done: uploadDone,
      active: activeId === "upload",
      disabled: uploadDone,
      hint: uploadDone ? labels.uploadDone : undefined,
    },
    {
      id: "review",
      label: labels.review,
      done: reviewDone,
      active: activeId === "review",
      disabled: !hasProfile || parsing,
    },
    {
      id: "elevate",
      label: labels.elevate,
      done: elevateDone,
      active: activeId === "elevate" && canElevate,
      disabled: !canElevate,
    },
    {
      id: "export",
      label: labels.export,
      done: exportDone,
      active: activeId === "export" && canExport,
      disabled: !canExport,
      hint: canExport ? undefined : labels.exportLocked,
    },
  ];
}

export function isDegradedIngest(profile: Profile | null): boolean {
  const mode = profile?.payload.meta?.ingest_mode;
  return mode === "mock_fallback" || mode === "mock_no_text";
}
