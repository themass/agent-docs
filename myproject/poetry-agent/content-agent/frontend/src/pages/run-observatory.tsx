import { useState } from 'react';
import { cancelRun, listProposals } from '../api/client';
import type { AgentRun, BudgetSummary, RunEvent } from '../api/types';
import { useAnnounce } from '../components/announcer';
import { AsyncView, EmptyView } from '../components/async-view';
import { Dialog } from '../components/dialog';
import { ErrorView } from '../components/async-view';
import { Button } from '../components/ui';
import { ProposalStatusMark, RunStatusMark } from '../components/status';
import { Banner } from '@astryxdesign/core/Banner';
import { Collapsible } from '@astryxdesign/core/Collapsible';
import { Heading } from '@astryxdesign/core/Heading';
import { List, ListItem } from '@astryxdesign/core/List';
import { MetadataList, MetadataListItem } from '@astryxdesign/core/MetadataList';
import { ProgressBar } from '@astryxdesign/core/ProgressBar';
import { Section } from '@astryxdesign/core/Section';
import { Text } from '@astryxdesign/core/Text';
import { VStack } from '@astryxdesign/core/VStack';
import { useActor } from '../lib/actor';
import { groupEvents, isFaultEvent, summarizePayload } from '../lib/event-view';
import { formatDuration, formatNumber, formatTime, truncate } from '../lib/format';
import { useAsync } from '../lib/use-async';
import { isActive, isTerminal, useRunObservation, type ObservationOptions } from '../lib/use-run-observation';
import type { StreamState } from '../api/events';

const STREAM_TEXT: Record<StreamState, string> = {
  connecting: '正在接进展播报…',
  open: '进展实时播报中',
  reconnecting: '断了一下,正在重连并接着上次补上…',
  polling: '实时播报接不上,已改成定时刷新状态与花销(事件明细暂时不更新)',
  closed: '播报已关闭',
};

function BudgetPanel({ budget }: { budget: BudgetSummary | null }) {
  if (!budget) {
    return (
      <EmptyView title="还没有花销记录">这场跑还没报过账。跑起来以后,这里显示调了几次工具、跑了多久、用了多少 token,各对上限额。</EmptyView>
    );
  }
  const nearFull = (value: number, max: number) => (max > 0 && value / max >= 0.8 ? 'warning' : 'accent');
  const num = (v: number | null) => v ?? 0;
  const meter = (label: string, value: number, max: number, formatValueLabel: (v: number, m: number) => string) => (
    <VStack gap={0.5}>
      <ProgressBar label={label} value={value} max={max} hasValueLabel formatValueLabel={formatValueLabel} variant={nearFull(value, max)} />
      {nearFull(value, max) === 'warning' ? <Text type="supporting">接近上限</Text> : null}
    </VStack>
  );
  return (
    <VStack gap={3}>
      {meter('工具调用', num(budget.tool_calls), num(budget.max_tool_calls), (v, m) => `${formatNumber(v)} / ${formatNumber(m)} 次`)}
      {meter('耗时', num(budget.elapsed_s), num(budget.max_wall_s), (v, m) => `${formatDuration(v)} / ${formatDuration(m)}`)}
      {meter('Token', num(budget.tokens), num(budget.max_tokens), (v, m) => `${formatNumber(v)} / ${formatNumber(m)}`)}
    </VStack>
  );
}

function EventLog({ events }: { events: RunEvent[] }) {
  if (events.length === 0) {
    return <EmptyView title="还没有事件">跑起来以后事件会进这里。只显示元数据,不显示提示词和模型原文。</EmptyView>;
  }
  return (
    <VStack gap={2}>
      {groupEvents(events).map(({ group, events: items }) => (
        <Collapsible key={group.id} defaultIsOpen trigger={<Text weight="semibold">{group.label} · {items.length} 条</Text>}>
          <List density="compact" hasDividers>
            {items.map(event => {
              const summary = summarizePayload(event.payload);
              const fault = isFaultEvent(event.event_type);
              return (
                <ListItem
                  key={event.event_id}
                  label={
                    <Text>
                      {fault ? '出了岔子 · ' : ''}
                      {event.event_type}
                    </Text>
                  }
                  description={<Text type="supporting" color="secondary">{summary.text || '没有元数据'}{summary.hiddenCount > 0 ? `(藏起了 ${summary.hiddenCount} 个像是正文的字段)` : ''}</Text>}
                  endContent={<Text type="supporting">{formatTime(event.occurred_at)}</Text>}
                />
              );
            })}
          </List>
        </Collapsible>
      ))}
    </VStack>
  );
}

function RunProposals({ run, refreshKey }: { run: AgentRun; refreshKey: number }) {
  const result = useAsync(signal => listProposals({ run_id: run.run_id, limit: 50 }, signal), [run.run_id, refreshKey, run.status]);
  return (
    <AsyncView
      result={result}
      loadingLabel="正在加载这场的产出…"
      errorTitle="产出加载失败"
      empty={page =>
        page.items.length === 0 ? (
          <EmptyView title="这场还没有产出改动">
            改动是机器自检通过后才记进来的。跑砸了或者被自检拒了,这里就一直空着。
          </EmptyView>
        ) : null
      }
    >
      {page => (
        <List density="compact" hasDividers>
          {page.items.map(proposal => (
            <ListItem
              key={proposal.proposal_id}
              label={proposal.proposal_id}
              description={<Text type="supporting" color="secondary">{truncate(proposal.payload?.summary ?? '(没写摘要)', 80)}</Text>}
              startContent={<ProposalStatusMark status={proposal.status} />}
              href={`#/proposals/${encodeURIComponent(proposal.proposal_id)}`}
            />
          ))}
        </List>
      )}
    </AsyncView>
  );
}

function CancelDialog({ run, onClose, onDone }: { run: AgentRun; onClose: () => void; onDone: () => void }) {
  const { bodyActor } = useActor();
  const announce = useAnnounce();
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<unknown>(null);

  const confirm = async () => {
    setPending(true);
    setError(null);
    try {
      await cancelRun(run.run_id, bodyActor);
      announce('这场已经停掉。');
      onDone();
      onClose();
    } catch (e) {
      setError(e);
    } finally {
      setPending(false);
    }
  };

  return (
    <Dialog
      title="停掉这一场?"
      onClose={onClose}
      busy={pending}
      footer={
        <>
          <Button label="先不停" onClick={onClose} blocked={pending} />
          <Button label={pending ? '正在停…' : '确认停掉'} variant="primary" onClick={() => void confirm()} blocked={pending} />
        </>
      }
    >
      <VStack gap={2}>
        <Text>这一场({run.run_id})会被终止。停下后状态记为「跑砸了」,原因写「由编辑停掉」,之后可以换成不接模型的跑法再来。</Text>
        {error ? <ErrorView error={error} title="没停成" /> : null}
      </VStack>
    </Dialog>
  );
}

/** 单场跑的观测面板:状态、花销、事件、产出入口。 */
export function RunObservatory({
  initialRun,
  options,
  onRunChanged,
}: {
  initialRun: AgentRun;
  options?: Pick<ObservationOptions, 'stream' | 'idleCloseMs'>;
  onRunChanged: () => void;
}) {
  const [proposalKey, setProposalKey] = useState(0);
  const [cancelOpen, setCancelOpen] = useState(false);
  const announce = useAnnounce();
  const obs = useRunObservation(initialRun, {
    ...options,
    onStatusChange: next => {
      announce(`这场现在:${next.status}`);
      onRunChanged();
    },
    onProposalEvent: () => setProposalKey(k => k + 1),
  });
  const { run } = obs;
  const terminal = isTerminal(run.status);

  return (
    <VStack gap={5}>
      <Section>
        <VStack gap={2}>
          <MetadataList columns="multi">
            <MetadataListItem label="状态">{<RunStatusMark status={run.status} />}</MetadataListItem>
            <MetadataListItem label="跑法">{run.runtime}</MetadataListItem>
            <MetadataListItem label="开始于">{formatTime(run.created_at)}</MetadataListItem>
            <MetadataListItem label="最近动静">{formatTime(run.updated_at)}</MetadataListItem>
            {run.mandate_id ? <MetadataListItem label="授权单">{run.mandate_id}</MetadataListItem> : null}
          </MetadataList>
          {run.reason ? <Banner status="warning" title="停下来的原因" description={run.reason} container="card" /> : null}
          <Text type="supporting" color="secondary">
            {terminal ? '这场已经结束。没有新事件后播报会自动断开。' : '还没跑完,状态跟着事件走。'}
          </Text>
          {isActive(run.status) ? <Button label="停掉这一场" onClick={() => setCancelOpen(true)} /> : null}
        </VStack>
      </Section>

      <VStack gap={2}>
        <Heading level={3}>花了多少</Heading>
        <BudgetPanel budget={obs.budget} />
      </VStack>

      <VStack gap={2}>
        <Heading level={3}>跑的过程</Heading>
        <Text type="supporting" color="secondary" display="block">
          {STREAM_TEXT[obs.stream.state]}
          {obs.stream.state === 'reconnecting' && obs.stream.attempt > 0 ? `(第 ${obs.stream.attempt} 次)` : ''}
        </Text>
        {obs.stream.state === 'closed' || obs.stream.state === 'polling' ? (
          <Button label="重新接上播报" variant="ghost" onClick={obs.reconnect} />
        ) : null}
        {obs.refreshError ? (
          <Banner status="warning" title="刷新状态失败" description="看到的可能不是最新的。" container="card" collapsible={false}>
            <Button label="再试一次" variant="ghost" onClick={obs.refreshNow} />
          </Banner>
        ) : null}
        <EventLog events={obs.events} />
      </VStack>

      <VStack gap={2}>
        <Heading level={3}>这场起草的改动</Heading>
        <RunProposals run={run} refreshKey={proposalKey} />
      </VStack>

      {cancelOpen ? <CancelDialog run={run} onClose={() => setCancelOpen(false)} onDone={onRunChanged} /> : null}
    </VStack>
  );
}
