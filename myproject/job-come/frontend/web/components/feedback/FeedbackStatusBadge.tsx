import { useTranslations } from "next-intl";

import type { FeedbackStatus } from "@/lib/api/feedback";

const STATUS_TONE: Record<FeedbackStatus, string> = {
  open: "badge-warn",
  replying: "badge-brand",
  resolved: "badge-success",
  closed: "badge-neutral",
};

export function FeedbackStatusBadge({ status }: { status: FeedbackStatus }) {
  const t = useTranslations("workbench.feedback.status");
  return <span className={`badge ${STATUS_TONE[status]}`}>{t(status)}</span>;
}
