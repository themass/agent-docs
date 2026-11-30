import { StatusDot } from '@astryxdesign/core/StatusDot';

// 状态一律用 StatusDot + 编辑的话。颜色之外永远带文字,枚举原值不进界面。

const RUN: Record<string, ['success' | 'warning' | 'error' | 'accent' | 'neutral', string, boolean?]> = {
  CREATED: ['neutral', '已登记'],
  RUNNING: ['accent', '正在跑', true],
  WAITING_FOR_RUNTIME: ['warning', '等机器跑'],
  AWAITING_REVIEW: ['warning', '等你审'],
  COMPLETED: ['success', '跑完了'],
  FAILED: ['error', '跑砸了'],
};
export function RunStatusMark({ status }: { status: string }) {
  const [variant, label, pulsing] = RUN[status] ?? ['neutral', status];
  return <StatusDot variant={variant} label={label} isPulsing={pulsing} />;
}

const PROPOSAL: Record<string, ['success' | 'warning' | 'error' | 'accent' | 'neutral', string]> = {
  REVIEW_REQUIRED: ['warning', '等你审'],
  APPROVED: ['accent', '已批准'],
  REJECTED: ['error', '已驳回'],
  APPLIED: ['success', '已写入草稿'],
};
export function ProposalStatusMark({ status }: { status: string }) {
  const [variant, label] = PROPOSAL[status] ?? ['neutral', status];
  return <StatusDot variant={variant} label={label} />;
}

const VERIFY: Record<string, ['success' | 'warning' | 'error' | 'neutral', string]> = {
  PENDING: ['warning', '待核'],
  VERIFIED: ['success', '已核实'],
  REJECTED: ['error', '已驳回'],
};
export function VerificationMark({ status }: { status: string }) {
  const [variant, label] = VERIFY[status] ?? ['neutral', status];
  return <StatusDot variant={variant} label={label} />;
}

const LOCATOR: Record<string, ['success' | 'warning' | 'error' | 'neutral', string]> = {
  SET: ['success', '出处已填'],
  MISSING: ['error', '出处缺失'],
  PLACEHOLDER: ['warning', '出处还是占位'],
};
export function LocatorMark({ state }: { state: string }) {
  const [variant, label] = LOCATOR[state] ?? ['neutral', state];
  return <StatusDot variant={variant} label={label} />;
}

const RULE: Record<string, ['success' | 'warning' | 'error' | 'neutral', string]> = {
  PASS: ['success', '通过'],
  FAIL: ['error', '不过'],
  NOT_EVALUATED: ['neutral', '没评估'],
};
export function RuleStatusMark({ status }: { status: string }) {
  const [variant, label] = RULE[status] ?? ['neutral', status];
  return <StatusDot variant={variant} label={label} />;
}

const CONTENT: Record<string, ['success' | 'warning' | 'error' | 'neutral', string]> = {
  PUBLISHED: ['success', '已发布'],
  DRAFT: ['neutral', '草稿,还没上线'],
  IN_REVIEW: ['warning', '审核中'],
  RETRACTED: ['error', '已撤回'],
};
export function ContentStatusMark({ status }: { status: string | undefined }) {
  if (!status) return <StatusDot variant="neutral" label="状态未知" />;
  const [variant, label] = CONTENT[status] ?? ['neutral', status];
  return <StatusDot variant={variant} label={label} />;
}
