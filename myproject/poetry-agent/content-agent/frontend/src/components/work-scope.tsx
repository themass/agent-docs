import { Fragment, useEffect, type ReactNode } from 'react';
import { Selector } from '@astryxdesign/core/Selector';
import { HStack } from '@astryxdesign/core/HStack';
import { listWorks } from '../api/client';
import type { WorkSummary } from '../api/types';
import { navigate, useRoute } from '../lib/router';
import { useAsync } from '../lib/use-async';
import { AsyncView, EmptyView } from './async-view';
import { ContentStatusMark } from './status';

export const WORK_STORAGE_KEY = 'poetry-studio.work';

function storedWork(): string {
  try {
    return window.localStorage.getItem(WORK_STORAGE_KEY) ?? '';
  } catch {
    return '';
  }
}

/** 选中作品的优先级:URL ?work= → localStorage → 列表第一项。 */
export function resolveWork(works: WorkSummary[], fromQuery: string): WorkSummary | undefined {
  return works.find(w => w.work_id === fromQuery) ?? works.find(w => w.work_id === storedWork()) ?? works[0];
}

function WorkPicker({ works, selected }: { works: WorkSummary[]; selected: WorkSummary }) {
  const route = useRoute();
  useEffect(() => {
    try {
      window.localStorage.setItem(WORK_STORAGE_KEY, selected.work_id);
    } catch {
      // 存不下就算了,不影响读
    }
  }, [selected.work_id]);
  return (
    <HStack gap={3} align="end" wrap="wrap">
      <Selector
        label="作品"
        width={280}
        value={selected.work_id}
        options={works.map(work => ({ value: work.work_id, label: work.title }))}
        onChange={value => navigate(route.path, { ...route.query, work: value ?? undefined }, true)}
      />
      <ContentStatusMark status={selected.status} />
    </HStack>
  );
}

/**
 * 需要先选作品的页面(缺口、出处、作品、发布前检查)用它包裹。
 * 作品列表自己有 loading / empty / error 三态。
 */
export function WorkScope({ children }: { children: (work: WorkSummary) => ReactNode }) {
  const route = useRoute();
  const result = useAsync(signal => listWorks(signal), []);
  return (
    <AsyncView
      result={result}
      loadingLabel="正在加载作品列表…"
      errorTitle="作品列表加载失败"
      empty={page =>
        page.items.length === 0 ? (
          <EmptyView title="还没有作品">后端返回了空的作品列表。先确认内容库里有作品数据。</EmptyView>
        ) : null
      }
    >
      {page => {
        const selected = resolveWork(page.items, route.query.work ?? '');
        if (!selected) return null;
        return (
          <>
            <WorkPicker works={page.items} selected={selected} />
            <Fragment key={selected.work_id}>{children(selected)}</Fragment>
          </>
        );
      }}
    </AsyncView>
  );
}
