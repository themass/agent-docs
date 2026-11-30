import { Card } from '@astryxdesign/core/Card';
import { Grid } from '@astryxdesign/core/Grid';
import { HStack } from '@astryxdesign/core/HStack';
import { Text } from '@astryxdesign/core/Text';
import { VStack } from '@astryxdesign/core/VStack';
import type { WorkSummary } from '../api/types';
import { AsyncView } from '../components/async-view';
import { PageHeader } from '../components/page-header';
import { CreateTaskForm } from './create-task-form';
import { TaskList, useWorkList } from './task-list';

/** 统计行:数字大、说明小,全部聚合自已加载的作品列表 —— 不额外发请求。 */
function StatsRow({ works }: { works: WorkSummary[] }) {
  const sum = (pick: (w: WorkSummary) => number | undefined) =>
    works.reduce((acc, w) => acc + (pick(w) ?? 0), 0);
  const stats: { label: string; value: number; note: string; alarm?: boolean }[] = [
    { label: '作品', value: works.length, note: '唐诗库里在册的' },
    { label: '注释', value: sum(w => w.annotation_count), note: `${works.filter(w => (w.annotation_count ?? 0) === 0).length} 首还没有注释` },
    { label: '背景', value: sum(w => w.background_count), note: '背景层按「时局—行程—诗」写' },
    { label: '待核出处', value: sum(w => w.pending_source_count), note: '核完才能发布', alarm: sum(w => w.pending_source_count) > 0 },
  ];
  return (
    <Grid columns={{ minWidth: 180 }} gap={3}>
      {stats.map(s => (
        <Card key={s.label} padding={3}>
          <VStack gap={0.5}>
            <Text type="label" color="secondary">{s.label}</Text>
            <HStack gap={2} align="end">
              <Text type="display-2" weight="semibold" color={s.alarm ? 'accent' : 'inherit'}>{s.value}</Text>
            </HStack>
            <Text type="supporting" color="secondary">{s.note}</Text>
          </VStack>
        </Card>
      ))}
    </Grid>
  );
}

export function WorkbenchPage() {
  const works = useWorkList();
  return (
    <>
      <PageHeader title="工作台" lead="派一单活,看跑过的单子。AI 只交草稿,用不用由人定。" />
      <AsyncView result={works} loadingLabel="正在加载作品…" errorTitle="作品加载失败">
        {items => (
          <VStack gap={5}>
            <StatsRow works={items} />
            <Grid columns={{ minWidth: 360 }} gap={6}>
              <CreateTaskForm works={items} />
              <TaskList works={items} />
            </Grid>
          </VStack>
        )}
      </AsyncView>
    </>
  );
}

/** 「派活」入口:同一个单子列表,强调点进去看跑得怎么样。新单在「工作台」派。 */
export function TasksIndexPage() {
  const works = useWorkList();
  return (
    <>
      <PageHeader title="派活" lead="点开一单,看它跑到哪了、花了多少、跑出来什么。派新单去「工作台」。" />
      <AsyncView result={works} loadingLabel="正在加载作品…" errorTitle="作品加载失败">
        {items => <TaskList works={items} />}
      </AsyncView>
    </>
  );
}
