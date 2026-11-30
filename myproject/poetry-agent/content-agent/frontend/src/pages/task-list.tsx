import { listTasks, listWorks } from '../api/client';
import { TASK_TYPES, type WorkSummary } from '../api/types';
import { AsyncView, EmptyView } from '../components/async-view';
import { Button, Pager } from '../components/ui';
import { RunStatusMark } from '../components/status';
import { Table } from '@astryxdesign/core/Table';
import { Link } from '@astryxdesign/core/Link';
import { Selector } from '@astryxdesign/core/Selector';
import { HStack } from '@astryxdesign/core/HStack';
import { formatTime } from '../lib/format';
import { TASK_TYPE_INFO, taskTypeLabel } from '../lib/labels';
import { useQueryUpdater, useRoute } from '../lib/router';
import { useAsync } from '../lib/use-async';

export const PAGE_SIZE = 20;
const STATUS_OPTIONS: [string, string][] = [
  ['CREATED', '已登记'],
  ['RUNNING', '正在跑'],
  ['WAITING_FOR_RUNTIME', '等机器跑'],
  ['AWAITING_REVIEW', '等你审'],
  ['COMPLETED', '跑完了'],
  ['FAILED', '跑砸了'],
];

/** 一单活列表:筛选(作品/状态/类型)与分页都存在 URL 查询里,刷新与回退不丢上下文。 */
export function TaskList({ works }: { works: WorkSummary[] }) {
  const { query } = useRoute();
  const update = useQueryUpdater();
  const work = query.work ?? '';
  const status = query.status ?? '';
  const type = query.type ?? '';
  const offset = Number(query.offset ?? '0') || 0;
  const filtered = work !== '' || status !== '' || type !== '';

  const result = useAsync(
    signal => listTasks({ work_id: work, status, task_type: type, limit: PAGE_SIZE, offset }, signal),
    [work, status, type, offset],
  );
  const workTitle = (id: string) => works.find(w => w.work_id === id)?.title ?? id;

  return (
    <AsyncView
      result={result}
      loadingLabel="正在加载这一摊活…"
      errorTitle="列表加载失败"
      empty={page =>
        page.items.length === 0 ? (
          <EmptyView title={filtered ? '没有符合筛选条件的单子' : '还没有派过活'}>
            {filtered ? '换一个筛选条件,或清除筛选。' : '在「工作台」派第一单。'}
          </EmptyView>
        ) : null
      }
    >
      {page => (
        <>
          <HStack gap={3} align="end" wrap="wrap">
            <Selector
              label="作品"
              hasClear
              width={220}
              value={work || null}
              options={works.map(w => ({ value: w.work_id, label: w.title }))}
              onChange={value => update({ work: value ?? undefined, offset: undefined })}
            />
            <Selector
              label="状态"
              hasClear
              width={180}
              value={status || null}
              options={STATUS_OPTIONS.map(([value, label]) => ({ value, label }))}
              onChange={value => update({ status: value ?? undefined, offset: undefined })}
            />
            <Selector
              label="这单要干什么"
              hasClear
              width={200}
              value={type || null}
              options={TASK_TYPES.map(t => ({ value: t, label: TASK_TYPE_INFO[t].label }))}
              onChange={value => update({ type: value ?? undefined, offset: undefined })}
            />
            {filtered ? (
              <Button label="清除筛选" variant="ghost" onClick={() => update({ work: undefined, status: undefined, type: undefined, offset: undefined })} />
            ) : null}
          </HStack>
          <Table
            idKey="task_id"
            density="compact"
            hasHover
            data={page.items.map(task => ({
              task_id: task.task_id,
              title: task.title,
              work: workTitle(task.work_id),
              type: taskTypeLabel(task.task_type),
              status: task.status,
              created_at: task.created_at,
            }))}
            columns={[
              {
                key: 'title',
                header: '单子',
                renderCell: row => (
                  <Link href={`#/tasks/${encodeURIComponent(row.task_id)}`}>{row.title}</Link>
                ),
              },
              { key: 'work', header: '作品' },
              { key: 'type', header: '干什么' },
              { key: 'status', header: '状态', renderCell: row => <RunStatusMark status={row.status} /> },
              { key: 'created_at', header: '派单时间', renderCell: row => formatTime(row.created_at) },
            ]}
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
}

/** 供页面按需加载作品列表(仅取 items)。 */
export function useWorkList() {
  return useAsync(async signal => (await listWorks(signal)).items, []);
}
