import { Button } from '@astryxdesign/core/Button';
import { EmptyState } from '@astryxdesign/core/EmptyState';
import { PageHeader } from '../components/page-header';

export function NotFoundPage({ path }: { path: string }) {
  return (
    <>
      <PageHeader title="页面不存在 (404)" />
      <EmptyState
        title={`没有找到 ${path}`}
        description="地址可能输入有误,或该页面已移除。"
        headingLevel={2}
        actions={<Button label="回到工作台" href="#/workbench" variant="primary" />}
      />
    </>
  );
}
