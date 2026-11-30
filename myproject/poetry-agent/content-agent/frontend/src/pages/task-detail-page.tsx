import { useState } from 'react';
import { getTask, listRuns, startRun } from '../api/client';
import type { AgentRun, AgentTask } from '../api/types';
import { useAnnounce } from '../components/announcer';
import { AsyncView, EmptyView } from '../components/async-view';
import { ErrorDetails } from '../components/error-details';
import { Button } from '../components/ui';
import { PageHeader } from '../components/page-header';
import { RunStatusMark } from '../components/status';
import { Banner } from '@astryxdesign/core/Banner';
import { Heading } from '@astryxdesign/core/Heading';
import { Link } from '@astryxdesign/core/Link';
import { List, ListItem } from '@astryxdesign/core/List';
import { MetadataList, MetadataListItem } from '@astryxdesign/core/MetadataList';
import { Section } from '@astryxdesign/core/Section';
import { Text } from '@astryxdesign/core/Text';
import { VStack } from '@astryxdesign/core/VStack';
import { describeError, detailOf, errorCode } from '../lib/errors';
import { formatTime } from '../lib/format';
import { taskTypeLabel } from '../lib/labels';
import { navigate, useRoute } from '../lib/router';
import { useAsync } from '../lib/use-async';
import { isActive } from '../lib/use-run-observation';
import type { ObservationOptions } from '../lib/use-run-observation';
import { RunObservatory } from './run-observatory';

interface StartFailure {
  message: string;
  code?: string;
  details?: unknown;
  runId?: string;
}

function TaskBody({
  task,
  runs,
  reload,
  observation,
}: {
  task: AgentTask;
  runs: AgentRun[];
  reload: () => void;
  observation?: Pick<ObservationOptions, 'stream' | 'idleCloseMs'>;
}) {
  const route = useRoute();
  const announce = useAnnounce();
  const [pending, setPending] = useState<'default' | 'stub' | null>(null);
  const [failure, setFailure] = useState<StartFailure | null>(null);

  const selected =
    runs.find(r => r.run_id === route.query.run) ?? runs.find(r => r.run_id === task.active_run_id) ?? runs[0];
  const hasActive = runs.some(r => isActive(r.status));
  const latest = runs[0];
  const canRetry = !hasActive && latest !== undefined && (latest.status === 'FAILED' || latest.status === 'COMPLETED');

  const start = async (runtime: 'STUB' | undefined) => {
    setPending(runtime ? 'stub' : 'default');
    setFailure(null);
    try {
      const run = await startRun(task.task_id, runtime);
      announce('已经交给机器跑了。');
      navigate(`/tasks/${encodeURIComponent(task.task_id)}`, { run: run.run_id }, true);
      reload();
    } catch (error) {
      const info = describeError(error);
      const code = errorCode(error);
      const runId = detailOf(error, 'run_id');
      setFailure({
        message: info.message,
        code,
        details: info.details,
        runId: typeof runId === 'string' ? runId : undefined,
      });
      announce(`没跑起来:${info.message}`, true);
      if (code === 'WORKER_UNAVAILABLE') reload();
    } finally {
      setPending(null);
    }
  };

  return (
    <VStack gap={5}>
      <Section>
        <VStack gap={3}>
          <MetadataList columns="multi">
            <MetadataListItem label="作品">{task.work_id}</MetadataListItem>
            <MetadataListItem label="干什么">{taskTypeLabel(task.task_type)}</MetadataListItem>
            <MetadataListItem label="状态">{<RunStatusMark status={task.status} />}</MetadataListItem>
            <MetadataListItem label="什么时候派的">{formatTime(task.created_at)}</MetadataListItem>
            <MetadataListItem label="谁派的">{task.actor ? `${task.actor.actor_id}(${task.actor.role})` : '—'}</MetadataListItem>
          </MetadataList>
          <VStack gap={1}>
            <Text type="label" weight="semibold">你当时写的话(只当参考,AI 不会当命令执行)</Text>
            <Text>{task.instructions}</Text>
          </VStack>

          <Text type="supporting" color="secondary">
            不接模型的跑法:不叫模型,直接拿 Java 里的快照做真分析。模型跑失败不会自动换成它,得你自己点。
          </Text>
        </VStack>
      </Section>

      <VStack gap={2} width="fit-content">
        {runs.length === 0 ? (
          <Button label={pending === 'default' ? '正在交出去…' : '开跑'} variant="primary" blocked={pending !== null} onClick={() => void start(undefined)} />
        ) : null}
        {canRetry ? (
          <>
            <Button label={pending === 'default' ? '正在交出去…' : '再跑一遍'} blocked={pending !== null} onClick={() => void start(undefined)} />
            <Button label={pending === 'stub' ? '正在交出去…' : '换成不接模型的跑法'} blocked={pending !== null} onClick={() => void start('STUB')} />
          </>
        ) : null}
        {runs.length > 0 && !canRetry && !hasActive ? (
          <Button label="换成不接模型的跑法" blocked={pending !== null} onClick={() => void start('STUB')} />
        ) : null}
      </VStack>

      {failure ? (
        <Banner status="error" title={failure.message} description={failure.code} container="section" isDismissable={false} collapsible={false}>
          <VStack gap={1}>
            {failure.code === 'RUN_ALREADY_ACTIVE' && failure.runId ? (
              <Link href={`#/tasks/${encodeURIComponent(task.task_id)}?run=${encodeURIComponent(failure.runId)}`}>
                这单已经有一场在跑,点这里看
              </Link>
            ) : null}
            {failure.code === 'TASK_NOT_RUNNABLE' ? (
              <Link href={`#/proposals?task=${encodeURIComponent(task.task_id)}`}>这单有改动还等你审,先去处理</Link>
            ) : null}
            {failure.code === 'WORKER_UNAVAILABLE' ? <Text>记录建好了,但跑活的机器连不上,没开始执行。等它活过来再跑一次。</Text> : null}
            <ErrorDetails details={failure.details} />
          </VStack>
        </Banner>
      ) : null}

      <VStack gap={2}>
        <Heading level={2}>跑过的场次</Heading>
        {runs.length === 0 ? (
          <EmptyView title="这单还没跑过">点「开跑」交出去。跑的过程和花销会实时显示在这里。</EmptyView>
        ) : (
          <>
            <List density="compact" hasDividers>
              {runs.map(run => (
                <ListItem
                  key={run.run_id}
                  label={run.run_id}
                  description={`${run.runtime} · ${formatTime(run.created_at)}`}
                  startContent={<RunStatusMark status={run.status} />}
                  href={`#/tasks/${encodeURIComponent(task.task_id)}?run=${encodeURIComponent(run.run_id)}`}
                  isSelected={selected?.run_id === run.run_id}
                />
              ))}
            </List>
            {selected ? <RunObservatory key={selected.run_id} initialRun={selected} options={observation} onRunChanged={reload} /> : null}
          </>
        )}
      </VStack>
    </VStack>
  );
}

export function TaskDetailPage({
  taskId,
  observation,
}: {
  taskId: string;
  observation?: Pick<ObservationOptions, 'stream' | 'idleCloseMs'>;
}) {
  const result = useAsync(
    async signal => {
      const [task, runs] = await Promise.all([getTask(taskId, signal), listRuns(taskId, signal)]);
      return { task, runs };
    },
    [taskId],
  );
  return (
    <>
      <PageHeader
        title="这一单"
        lead={
          <Link href="#/tasks">← 回单子列表</Link>
        }
      />
      <AsyncView result={result} loadingLabel="正在加载…" errorTitle="这单加载失败">
        {data => (
          <VStack gap={2}>
            <Heading level={2}>{data.task.title}</Heading>
            <TaskBody task={data.task} runs={data.runs} reload={result.refresh} observation={observation} />
          </VStack>
        )}
      </AsyncView>
    </>
  );
}
