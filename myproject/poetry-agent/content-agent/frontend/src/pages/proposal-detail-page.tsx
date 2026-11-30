import { useState } from 'react';
import { applyProposal, getProposal, getProposalDiff, reviewProposal } from '../api/client';
import type { DiffChange, ItemDecisionValue, Proposal, ProposalDiff } from '../api/types';
import { useAnnounce } from '../components/announcer';
import { AsyncView } from '../components/async-view';
import { CheckGlyph, HoldButton } from '../components/hold-button';
import { Button } from '../components/ui';
import { PageHeader } from '../components/page-header';
import { ProposalStatusMark } from '../components/status';
import { Banner } from '@astryxdesign/core/Banner';
import { Collapsible } from '@astryxdesign/core/Collapsible';
import { Dialog } from '@astryxdesign/core/Dialog';
import { Heading } from '@astryxdesign/core/Heading';
import { Layout, LayoutPanel } from '@astryxdesign/core/Layout';
import { Link } from '@astryxdesign/core/Link';
import { MetadataList, MetadataListItem } from '@astryxdesign/core/MetadataList';
import { Section } from '@astryxdesign/core/Section';
import { TextArea } from '@astryxdesign/core/TextArea';
import { Text } from '@astryxdesign/core/Text';
import { Token } from '@astryxdesign/core/Token';
import { HStack } from '@astryxdesign/core/HStack';
import { VStack } from '@astryxdesign/core/VStack';
import { useMediaQuery } from '@astryxdesign/core/hooks';
import { useActor } from '../lib/actor';
import { describeError, detailOf, errorCode } from '../lib/errors';
import { formatTime } from '../lib/format';
import { applyDenyReason, canReview } from '../lib/permissions';
import {
  buildItemDecisions,
  countApprovedExecutable,
  executableIndexes,
  initialDecisions,
  reviewGate,
  undecidedIndexes,
  type Decisions,
  type LocalDecision,
} from '../lib/review-rules';
import { useAsync } from '../lib/use-async';
import { ChangeCard, CLASS_TOKEN } from './change-card';

interface Flash {
  tone: 'ok' | 'info';
  text: string;
  /** 批准成功时,勾画进标题(挂上即自绘)。 */
  mark?: 'check';
}

// ---------- 整体评审对话框 ----------

function ReviewDialog({
  proposal,
  changes,
  decisions,
  action,
  onClose,
  onDone,
}: {
  proposal: Proposal;
  changes: DiffChange[];
  decisions: Decisions;
  action: ItemDecisionValue;
  onClose: () => void;
  onDone: (flash: Flash) => void;
}) {
  const { actor, bodyActor, mode } = useActor();
  const announce = useAnnounce();
  const [comment, setComment] = useState('');
  const [commentError, setCommentError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [holdHint, setHoldHint] = useState<string | null>(null);

  const executable = executableIndexes(changes);
  const approved = countApprovedExecutable(changes, decisions);
  const rejected = executable.length - approved;
  const approving = action === 'APPROVE';

  const submit = async () => {
    if (pending) return;
    if (!approving && comment.trim() === '') {
      setCommentError('驳回得写一句为什么。');
      return;
    }
    setCommentError(null);
    setError(null);
    setPending(true);
    try {
      const itemDecisions = buildItemDecisions(changes, decisions);
      await reviewProposal(proposal.proposal_id, {
        ...(bodyActor ? { actor: bodyActor } : {}),
        decision: action,
        ...(comment.trim() ? { comment: comment.trim() } : {}),
        ...(itemDecisions.length > 0 ? { item_decisions: itemDecisions } : {}),
      });
      const text = approving ? '已批准。批准只是允许写进草稿,还没写,更没有上线。' : '已驳回。';
      announce(text);
      onDone({ tone: 'ok', text, ...(approving ? { mark: 'check' as const } : {}) });
    } catch (e) {
      setError(e);
      announce(`没提交成:${describeError(e).message}`, true);
    } finally {
      setPending(false);
    }
  };

  const missing = detailOf(error, 'missing_item_index');
  const code = errorCode(error);

  return (
    <Dialog isOpen onOpenChange={open => { if (!open) onClose(); }} width={520} purpose="form">
      <VStack gap={3}>
        <Heading level={2}>{approving ? '整体批准这一份?' : '整体驳回这一份?'}</Heading>
        {approving ? (
          <VStack gap={1}>
            <Text>批准的意思是:逐条批过的、能执行的项,下一步可以写进草稿。批准不会上线任何东西,也不会替你核实出处。</Text>
            <Text>能执行的 {executable.length} 项:批了 {approved} 项,驳了 {rejected} 项。</Text>
            {executable.length === 0 || approved === 0 ? (
              <Text color="secondary">没有能写进草稿的项。批准后这一份只留个编辑记录。</Text>
            ) : null}
          </VStack>
        ) : (
          <Text>驳回后这一份不能再写进草稿。你逐条定过的会一并记下。</Text>
        )}
        <TextArea
          label={approving ? '评语(可不填)' : '评语(必填)'}
          description="评语会进审计记录。"
          value={comment}
          onChange={value => {
            setComment(value);
            setCommentError(null);
          }}
          rows={3}
          status={commentError ? { type: 'error', message: commentError } : undefined}
        />
        <Text type="supporting" color="secondary">
          {mode === 'off' ? '会以占位身份 ' : '会以登录身份 '}
          {actor.actor_id}({actor.role})提交。
        </Text>
        {error ? (
          <Banner status="error" title={describeError(error).message} description={code} container="card" isDismissable={false} collapsible={false}>
            <VStack gap={1}>
              {code === 'ITEM_DECISIONS_REQUIRED' && Array.isArray(missing) ? (
                <Text>还有几项没定:第 {missing.join('、')} 项。关掉这个框补上再提交。</Text>
              ) : null}
              {code === 'PROPOSAL_NOT_REVIEWABLE' ? <Text>这一份已经不在「等你审」的状态了,刷新看看最新情况。</Text> : null}
            </VStack>
          </Banner>
        ) : null}
        <HStack gap={2} align="center">
          <Button label="返回" blocked={pending} onClick={onClose} />
          {approving ? (
            <Button
              label={pending ? '正在提交…' : '确认批准'}
              variant="primary"
              blocked={pending}
              onClick={() => void submit()}
            />
          ) : (
            // 驳回不可逆:参考 ui-moments 的 hold-to-confirm,按住灌满才提交(见 components/hold-button.tsx)。
            // 误触时也顺手把「评语必填」暴露出来,不让人按住之后才发现还差评语。
            <HoldButton
              label="确认驳回(按住 1 秒)"
              onConfirm={() => void submit()}
              onHint={hint => {
                setHoldHint(hint);
                if (hint && comment.trim() === '') setCommentError('驳回得写一句为什么。');
              }}
            />
          )}
          {holdHint ? <Text color="secondary" role="status">{holdHint}</Text> : null}
        </HStack>
      </VStack>
    </Dialog>
  );
}

// ---------- 应用(写入草稿)对话框 ----------

function ApplyDialog({
  proposal,
  onClose,
  onDone,
}: {
  proposal: Proposal;
  onClose: () => void;
  onDone: (flash: Flash) => void;
}) {
  const { actor, bodyActor, mode } = useActor();
  const announce = useAnnounce();
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<unknown>(null);

  const confirm = async () => {
    if (pending) return;
    setPending(true);
    setError(null);
    try {
      await applyProposal(proposal.proposal_id, bodyActor);
      const text = '已写进草稿。内容还是草稿,没有上线。';
      announce(text);
      onDone({ tone: 'ok', text });
    } catch (e) {
      if (errorCode(e) === 'NOTHING_TO_APPLY') {
        const text = '没有被批准的项,没东西可写。这一份只留个编辑记录。';
        announce(text);
        onDone({ tone: 'info', text });
        return;
      }
      setError(e);
      announce(`写草稿失败:${describeError(e).message}`, true);
    } finally {
      setPending(false);
    }
  };

  const code = errorCode(error);
  return (
    <Dialog isOpen onOpenChange={open => { if (!open) onClose(); }} width={520} purpose="form">
      <VStack gap={3}>
        <Heading level={2}>把批过的项写进草稿?</Heading>
        <Text>这一步只把逐条批过的、能执行的项写进内容库的草稿区。这不是上线:学生看不到,也不会替你核实出处。</Text>
        <Text type="supporting" color="secondary">
          {mode === 'off' ? '会以占位身份 ' : '会以登录身份 '}
          {actor.actor_id}({actor.role})提交。
        </Text>
        {error ? (
          <Banner status="error" title={describeError(error).message} description={code} container="card" isDismissable={false} collapsible={false}>
            <VStack gap={1}>
              {code === 'ITEMS_UNAVAILABLE' ? <Text>逐条决定暂时读不到,过一会儿再试。</Text> : null}
              {code === 'PROPOSAL_NOT_APPLICABLE' ? <Text>这一份的状态变了,刷新页面。</Text> : null}
            </VStack>
          </Banner>
        ) : null}
        <HStack gap={2}>
          <Button label="返回" blocked={pending} onClick={onClose} />
          <Button
            label={pending ? '正在写入…' : '写进草稿(不是上线)'}
            variant="primary"
            blocked={pending}
            onClick={() => void confirm()}
          />
        </HStack>
      </VStack>
    </Dialog>
  );
}

// ---------- 审核工作区 ----------

function ReviewWorkspace({
  proposal,
  diff,
  onChanged,
}: {
  proposal: Proposal;
  diff: ProposalDiff;
  onChanged: (flash: Flash) => void;
}) {
  const { actor } = useActor();
  const [decisions, setDecisions] = useState<Decisions>(() => initialDecisions(diff.changes));
  const [dialog, setDialog] = useState<'APPROVE' | 'REJECT' | 'APPLY' | null>(null);

  const changes = diff.changes;
  const executable = executableIndexes(changes);
  const pendingReview = proposal.status === 'REVIEW_REQUIRED';
  const common = { status: proposal.status, role: actor.role, actorId: actor.actor_id, changes, decisions };
  const approveGate = reviewGate({ ...common, action: 'APPROVE' });
  const rejectGate = reviewGate({ ...common, action: 'REJECT' });
  const canDecide = rejectGate.allowed;
  const reasons = [...new Set([approveGate.reason, rejectGate.reason].filter((r): r is string => r !== null))];
  const decidedCount = executable.length - undecidedIndexes(changes, decisions).length;

  const onDecide = (index: number, next: Partial<LocalDecision>) =>
    setDecisions(current => ({
      ...current,
      [index]: { decision: current[index]?.decision ?? null, comment: current[index]?.comment ?? '', ...next },
    }));

  const approvedCount = proposal.approved_executable_count;
  const applyReason = applyDenyReason(actor.role);
  const nothingToApply = approvedCount === 0;
  const wide = useMediaQuery('(min-width: 1100px)');

  const byClass = changes.reduce<Record<string, number>>((acc, c) => {
    acc[c.classification] = (acc[c.classification] ?? 0) + 1;
    return acc;
  }, {});

  const main = (
    <VStack gap={5}>
      <VStack gap={2}>
        <Heading level={2}>一条条改动</Heading>
        {changes.map(change => (
          <ChangeCard
            key={change.index}
            change={change}
            decision={decisions[change.index]}
            canDecide={canDecide}
            recorded={!pendingReview}
            onDecide={onDecide}
          />
        ))}
      </VStack>

      {pendingReview ? (
        <Section>
          <VStack gap={2}>
            <Heading level={2}>整份的定夺</Heading>
            <Text>能执行的 {executable.length} 项,已经逐条定了 {decidedCount} 项。</Text>
            {reasons.length > 0 ? (
              <VStack gap={1} id="review-reasons">
                {reasons.map(reason => (
                  <Text key={reason} color="secondary">{reason}</Text>
                ))}
              </VStack>
            ) : (
              <Text color="secondary">每一条都定过了,可以整体批准,也可以整体驳回。</Text>
            )}
            <HStack gap={2}>
              <Button
                label="整体批准"
                variant="primary"
                blocked={!approveGate.allowed}
                describedBy={approveGate.allowed ? undefined : 'review-reasons'}
                onClick={() => setDialog('APPROVE')}
              />
              <Button
                label="整体驳回"
                blocked={!rejectGate.allowed}
                describedBy={rejectGate.allowed ? undefined : 'review-reasons'}
                onClick={() => setDialog('REJECT')}
              />
            </HStack>
            <Text type="supporting" color="secondary">批准只是允许下一步写进草稿,不是上线。</Text>
          </VStack>
        </Section>
      ) : (
        <Section>
          <VStack gap={2}>
            <Heading level={2}>写进草稿</Heading>
            {proposal.status === 'APPLIED' ? (
              <Text>已于 {formatTime(proposal.applied_at)} 写进草稿。内容还是草稿,没有上线。</Text>
            ) : null}
            {proposal.status === 'REJECTED' ? <Text>已驳回,不会写任何东西。</Text> : null}
            {proposal.status === 'APPROVED' ? (
              nothingToApply ? (
                <Text color="secondary">没有批过的可执行项。这一份只留个编辑记录,没东西可写。</Text>
              ) : (
                <VStack gap={2}>
                  <Text>已批 {approvedCount ?? '若干'} 项。下一步把它们写进草稿,这不是上线。</Text>
                  {applyReason ? (
                    <Text id="apply-reason" color="secondary">{applyReason}</Text>
                  ) : null}
                  <Button
                    label="写进草稿(不是上线)"
                    variant="primary"
                    blocked={applyReason !== null}
                    describedBy={applyReason ? 'apply-reason' : undefined}
                    onClick={() => setDialog('APPLY')}
                  />
                </VStack>
              )
            ) : null}
          </VStack>
        </Section>
      )}

      {dialog === 'APPROVE' || dialog === 'REJECT' ? (
        <ReviewDialog
          proposal={proposal}
          changes={changes}
          decisions={decisions}
          action={dialog}
          onClose={() => setDialog(null)}
          onDone={flash => {
            setDialog(null);
            onChanged(flash);
          }}
        />
      ) : null}
      {dialog === 'APPLY' ? (
        <ApplyDialog
          proposal={proposal}
          onClose={() => setDialog(null)}
          onDone={flash => {
            setDialog(null);
            onChanged(flash);
          }}
        />
      ) : null}
    </VStack>
  );

  const aside = (
    <VStack gap={5}>
      <VStack gap={2}>
        <Heading level={3}>这一份里有</Heading>
        <HStack gap={2} wrap="wrap">
          {Object.entries(byClass).map(([kind, count]) => (
            <Token
              key={kind}
              size="sm"
              color={CLASS_TOKEN[kind]?.color ?? 'gray'}
              label={`${CLASS_TOKEN[kind]?.label ?? kind} ${count} 条`}
            />
          ))}
        </HStack>
      </VStack>
      <VStack gap={1}>
        <Heading level={3}>审核纪律</Heading>
        <Text type="supporting">史实要能指到出处;解释要标出把握;演绎必须写明是演绎。</Text>
        <Text type="supporting">拿不准就驳回让 AI 补证据,不要替它圆场。</Text>
      </VStack>
      <VStack gap={1}>
        <Heading level={3}>审到哪了</Heading>
        <Text type="supporting">能执行的 {executable.length} 项,定了 {decidedCount} 项;剩下没定的会挡住整体批准。</Text>
      </VStack>
    </VStack>
  );

  return (
    <Layout
      height="auto"
      content={main}
      end={wide ? <LayoutPanel width={340} hasDivider isScrollable label="审核辅助">{aside}</LayoutPanel> : undefined}
    />
  );
}

// ---------- 页面 ----------

function ActorBanner() {
  const { actor, mode } = useActor();
  const allowed = canReview(actor.role);
  return (
    <Banner
      status={allowed ? 'info' : 'warning'}
      title={`${mode === 'off' ? '现在的占位身份' : '现在的登录身份'}:${actor.actor_id}(${actor.role})`}
      description={
        allowed
          ? '你可以审。服务端还会再验一遍。'
          : mode === 'off'
            ? '这个角色没有审的权限(只有内容编辑、史料审核人可以),逐项和整体的操作都点不动。可以在左侧切换身份。'
            : '这个角色没有审的权限(只有内容编辑、史料审核人可以),逐项和整体的操作都点不动。请联系管理员调整账号角色。'
      }
      container="section"
    />
  );
}

export function ProposalDetailPage({ proposalId }: { proposalId: string }) {
  const [flash, setFlash] = useState<Flash | null>(null);
  const result = useAsync(
    async signal => {
      const [proposal, diff] = await Promise.all([getProposal(proposalId, signal), getProposalDiff(proposalId, signal)]);
      return { proposal, diff };
    },
    [proposalId],
  );

  return (
    <>
      <PageHeader
        title="审这一份改动"
        lead={
          <Link href="#/proposals">← 回改动列表</Link>
        }
      />
      {flash ? (
        <Banner
          status={flash.tone === 'ok' ? 'success' : 'info'}
          title={
            flash.mark === 'check'
              ? <HStack gap={1.5} align="center"><CheckGlyph size={18} /><span>{flash.text}</span></HStack>
              : flash.text
          }
          container="section"
        />
      ) : null}
      <AsyncView result={result} loadingLabel="正在加载改动…" errorTitle="加载失败">
        {({ proposal, diff }) => (
          <VStack gap={5}>
            <Section>
              <VStack gap={2}>
                <Heading level={2}>
                  {proposal.proposal_id} <ProposalStatusMark status={proposal.status} />
                </Heading>
                <MetadataList columns="multi">
                  <MetadataListItem label="作品">{proposal.work_id}</MetadataListItem>
                  <MetadataListItem label="哪一场跑出来的">
                    <Link href={`#/tasks/${encodeURIComponent(proposal.task_id ?? '')}?run=${encodeURIComponent(proposal.run_id)}`}>
                      {proposal.run_id}
                    </Link>
                  </MetadataListItem>
                  <MetadataListItem label="起草于">{formatTime(proposal.created_at)}</MetadataListItem>
                  <MetadataListItem label="谁审的">
                    {proposal.reviewed_by ? `${proposal.reviewed_by}${proposal.review_comment ? `:${proposal.review_comment}` : ''}` : '还没人审'}
                  </MetadataListItem>
                  <MetadataListItem label="按哪一刻的稿子比">{formatTime(diff.snapshot_taken_at)}</MetadataListItem>
                </MetadataList>
                {proposal.payload?.summary ? <Text>{proposal.payload.summary}</Text> : null}
                {proposal.payload?.human_review_question ? (
                  <Banner status="info" title="有个问题要你回答" description={proposal.payload.human_review_question} container="card" />
                ) : null}
                {proposal.payload?.unknowns && proposal.payload.unknowns.length > 0 ? (
                  <Collapsible trigger={<Text weight="semibold">AI 标出来的没把握的地方({proposal.payload.unknowns.length})</Text>}>
                    <VStack gap={0.5}>
                      {proposal.payload.unknowns.map(item => (
                        <Text key={item}>{item}</Text>
                      ))}
                    </VStack>
                  </Collapsible>
                ) : null}
              </VStack>
            </Section>

            <ActorBanner />

            <ReviewWorkspace
              key={`${proposal.status}:${proposal.applied_at ?? ''}`}
              proposal={proposal}
              diff={diff}
              onChanged={next => {
                setFlash(next);
                result.refresh();
              }}
            />
          </VStack>
        )}
      </AsyncView>
    </>
  );
}
