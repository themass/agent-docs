import { getProposal, listProposals } from '../api/client';
import type { Proposal } from '../api/types';
import { AsyncView, EmptyView } from '../components/async-view';
import { Button, Pager } from '../components/ui';
import { PageHeader } from '../components/page-header';
import { EmptyState } from '@astryxdesign/core/EmptyState';
import { Heading, Text } from '@astryxdesign/core/Text';
import { HStack, Layout, LayoutContent, LayoutPanel, VStack } from '@astryxdesign/core/Layout';
import { ResizeHandle, useResizable } from '@astryxdesign/core/Resizable';
import { Divider } from '@astryxdesign/core/Divider';
import { List, ListItem } from '@astryxdesign/core/List';
import { MetadataList, MetadataListItem } from '@astryxdesign/core/MetadataList';
import { Selector } from '@astryxdesign/core/Selector';
import { SegmentedControl, SegmentedControlItem } from '@astryxdesign/core/SegmentedControl';
import { StatusDot } from '@astryxdesign/core/StatusDot';
import { Token } from '@astryxdesign/core/Token';
import { useMediaQuery } from '@astryxdesign/core/hooks';
import { formatTime, truncate } from '../lib/format';
import { navigate, useQueryUpdater, useRoute } from '../lib/router';
import { useAsync } from '../lib/use-async';
import { useWorkList } from './task-list';

const PAGE_SIZE = 20;
// 取值来自 BFF 实际行为:GET /proposals?status=REVIEW_REQUIRED|APPROVED|REJECTED|APPLIED。
const STATUS_OPTIONS: [string, string][] = [
  ['REVIEW_REQUIRED', '等你审'],
  ['APPROVED', '已批准'],
  ['APPLIED', '已写入草稿'],
  ['REJECTED', '已驳回'],
];
const STATUS_LABEL: Record<string, string> = Object.fromEntries(STATUS_OPTIONS);
// 分组顺序 = 老师手上的活先看,已定的往后排。
const GROUP_ORDER = ['REVIEW_REQUIRED', 'APPROVED', 'APPLIED', 'REJECTED'];
const STATUS_DOT: Record<string, 'warning' | 'success' | 'accent' | 'neutral'> = {
  REVIEW_REQUIRED: 'warning',
  APPROVED: 'success',
  APPLIED: 'accent',
  REJECTED: 'neutral',
};
const STATUS_TOKEN: Record<string, 'orange' | 'green' | 'blue' | 'gray'> = {
  REVIEW_REQUIRED: 'orange',
  APPROVED: 'green',
  APPLIED: 'blue',
  REJECTED: 'gray',
};

// ---------- 右侧详情 ----------

function ProposalInspector({ proposal, workTitle }: { proposal: Proposal; workTitle: (id: string) => string }) {
  return (
    <VStack gap={4}>
      <VStack gap={2}>
        <HStack gap={2} align="center">
          <StatusDot variant={STATUS_DOT[proposal.status] ?? 'neutral'} label={STATUS_LABEL[proposal.status] ?? proposal.status} />
          <Text type="supporting" color="secondary">{proposal.proposal_id}</Text>
        </HStack>
        <Heading level={2}>{workTitle(proposal.work_id)}</Heading>
        {proposal.payload?.summary ? <Text>{proposal.payload.summary}</Text> : null}
      </VStack>

      <Divider />

      <MetadataList columns="single" label={{ position: 'start', width: 108 }}>
        <MetadataListItem label="哪一场跑出来的">{proposal.run_id}</MetadataListItem>
        <MetadataListItem label="起草于">{formatTime(proposal.created_at)}</MetadataListItem>
        <MetadataListItem label="能写进草稿的项">{proposal.executable_count ?? '—'}</MetadataListItem>
        <MetadataListItem label="谁审的">{proposal.reviewed_by || '还没人审'}</MetadataListItem>
      </MetadataList>

      <HStack gap={2}>
        <Button
          label="进入审核"
          variant="primary"
          onClick={() => navigate(`/proposals/${encodeURIComponent(proposal.proposal_id)}`)}
        />
      </HStack>
      <Text type="supporting" color="secondary">逐条定夺在审核页里做;批准也只是允许写进草稿,不会上线。</Text>
    </VStack>
  );
}

// ---------- 行队列 ----------

function ProposalRows({
  items,
  grouped,
  narrow,
  selectedId,
  onSelect,
  workTitle,
}: {
  items: Proposal[];
  grouped: boolean;
  narrow: boolean;
  selectedId: string;
  onSelect: (id: string) => void;
  workTitle: (id: string) => string;
}) {
  const groups = grouped
    ? GROUP_ORDER.map(status => ({ status, items: items.filter(p => p.status === status) })).filter(g => g.items.length > 0)
    : [{ status: '', items }];

  return (
    <VStack gap={4}>
      {groups.map(group => (
        <VStack key={group.status || 'all'} gap={0}>
          {group.status ? (
            <HStack gap={2} align="center" style={{ padding: 'var(--spacing-2) var(--spacing-1)' }}>
              <Text type="label" color="secondary">{STATUS_LABEL[group.status]}</Text>
              <Text type="supporting" color="secondary">{group.items.length}</Text>
            </HStack>
          ) : null}
          <List density="compact" hasDividers edge="outset">
            {group.items.map(p => {
              const href = `#/proposals/${encodeURIComponent(p.proposal_id)}`;
              return (
                <ListItem
                  key={p.proposal_id}
                  label={workTitle(p.work_id)}
                  description={truncate(p.payload?.summary ?? '(没写摘要)', 60)}
                  startContent={<StatusDot variant={STATUS_DOT[p.status] ?? 'neutral'} label={STATUS_LABEL[p.status] ?? p.status} />}
                  endContent={
                    <HStack gap={3} align="center">
                      {/* 分组标题已经写了状态;不按状态筛选时才在行尾再标一次。 */}
                      {!grouped ? (
                        <Token size="sm" color={STATUS_TOKEN[p.status] ?? 'gray'} label={STATUS_LABEL[p.status] ?? p.status} />
                      ) : null}
                      <Text type="supporting" color="secondary">可写草稿 {p.executable_count ?? '—'}</Text>
                      <Text type="supporting" color="secondary">{formatTime(p.created_at)}</Text>
                    </HStack>
                  }
                  // 窄屏没有右侧栏,整行继续是直接进详情的链接;宽屏整行是选中,审核入口在右侧栏。
                  {...(narrow
                    ? { href }
                    : { onClick: () => onSelect(p.proposal_id), isSelected: p.proposal_id === selectedId })}
                />
              );
            })}
          </List>
        </VStack>
      ))}
    </VStack>
  );
}

// ---------- 页面 ----------

export function ProposalListPage() {
  const { query } = useRoute();
  const update = useQueryUpdater();
  const works = useWorkList();
  const work = query.work ?? '';
  const status = query.status ?? '';
  const task = query.task ?? '';
  const run = query.run ?? '';
  const offset = Number(query.offset ?? '0') || 0;
  const openId = query.open ?? '';
  const filtered = work !== '' || status !== '' || task !== '' || run !== '';

  const wide = useMediaQuery('(min-width: 1024px)');
  const inspectorPanel = useResizable({ defaultSize: 380, minSize: 320, maxSize: 480 });

  const result = useAsync(
    signal => listProposals({ work_id: work, status, task_id: task, run_id: run, limit: PAGE_SIZE, offset }, signal),
    [work, status, task, run, offset],
  );
  const detail = useAsync(
    async signal => (openId === '' ? null : await getProposal(openId, signal)),
    [openId],
  );

  const workItems = works.state.status === 'ready' ? works.state.data : [];
  const workTitle = (id: string) => workItems.find(w => w.work_id === id)?.title ?? id;

  const listArea = (
    <AsyncView
      result={result}
      loadingLabel="正在加载改动…"
      errorTitle="改动列表加载失败"
      empty={page =>
        page.items.length === 0 ? (
          <EmptyView title={filtered ? '没有符合筛选条件的改动' : '还没有 AI 起草的改动'}>
            {filtered ? '换一个筛选条件,或清除筛选。' : '改动是 AI 跑完且自检通过后产生的。先去「派活」派一单并跑它。'}
          </EmptyView>
        ) : null
      }
    >
      {page => (
        <>
          <ProposalRows
            items={page.items}
            narrow={!wide}
            grouped={status === ''}
            selectedId={openId}
            onSelect={id => update({ open: id === openId ? undefined : id })}
            workTitle={workTitle}
          />
          <Pager
            offset={page.offset}
            limit={page.limit || PAGE_SIZE}
            count={page.items.length}
            hasMore={page.has_more}
            onChange={next => update({ offset: next === 0 ? undefined : String(next) })}
          />
        </>
      )}
    </AsyncView>
  );

  const inspector =
    detail.state.status === 'ready' && detail.state.data ? (
      <ProposalInspector proposal={detail.state.data} workTitle={workTitle} />
    ) : (
      <EmptyState
        title="点一条看概要"
        description="选中一条改动,这里会显示它的概要和入口;逐条审核在审核页里做。"
        isCompact
      />
    );

  return (
    <>
      <PageHeader title="AI 起草的改动" lead="AI 提出的改动先到这里。批准也只允许写进草稿,不会上线。" />
      <HStack gap={3} align="end" wrap="wrap">
        <Selector
          label="作品"
          hasClear
          width={220}
          value={work || null}
          options={workItems.map(w => ({ value: w.work_id, label: w.title }))}
          onChange={value => update({ work: value ?? undefined, offset: undefined })}
        />
        <SegmentedControl
          label="按状态看"
          size="sm"
          value={status || 'ALL'}
          onChange={value => update({ status: value === 'ALL' ? undefined : value, offset: undefined })}
        >
          <SegmentedControlItem value="ALL" label="全部" />
          {STATUS_OPTIONS.map(([value, label]) => (
            <SegmentedControlItem key={value} value={value} label={label} />
          ))}
        </SegmentedControl>
        {task ? <Token label={`这单:${task}`} onRemove={() => update({ task: undefined, offset: undefined })} /> : null}
        {run ? <Token label={`这一场:${run}`} onRemove={() => update({ run: undefined, offset: undefined })} /> : null}
        {filtered ? (
          <Button label="清除筛选" variant="ghost" onClick={() => update({ work: undefined, status: undefined, task: undefined, run: undefined, offset: undefined })} />
        ) : null}
      </HStack>

      <Layout
        height="auto"
        content={<LayoutContent padding={0}>{listArea}</LayoutContent>}
        end={
          wide ? (
            <>
              <ResizeHandle
                direction="horizontal"
                hasDivider
                isAlwaysVisible={false}
                resizable={inspectorPanel.props}
                label="调整详情栏宽度"
              />
              <LayoutPanel width={inspectorPanel.size} label="改动详情">
                {inspector}
              </LayoutPanel>
            </>
          ) : undefined
        }
      />
    </>
  );
}
