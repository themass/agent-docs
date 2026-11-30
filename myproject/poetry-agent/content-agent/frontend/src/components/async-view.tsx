import type { ReactNode } from 'react';
import { Banner } from '@astryxdesign/core/Banner';
import { Button } from '@astryxdesign/core/Button';
import { EmptyState } from '@astryxdesign/core/EmptyState';
import { Spinner } from '@astryxdesign/core/Spinner';
import { VStack } from '@astryxdesign/core/VStack';
import type { AsyncResult } from '../lib/use-async';
import { describeError } from '../lib/errors';
import { ErrorDetails } from './error-details';

export function LoadingView({ label = '正在加载…' }: { label?: string }) {
  return (
    <VStack gap={3} align="center" padding={6}>
      <Spinner size="lg" aria-label={label} />
    </VStack>
  );
}

export function EmptyView({ title, children, action }: { title: string; children?: ReactNode; action?: ReactNode }) {
  return (
    <EmptyState
      title={title}
      description={typeof children === 'string' ? children : undefined}
      actions={action}
      headingLevel={2}
    />
  );
}

export function ErrorView({ error, onRetry, title = '加载失败' }: { error: unknown; onRetry?: () => void; title?: string }) {
  const info = describeError(error);
  const meta = info.code ? `错误码 ${info.code}${info.status ? ` · HTTP ${info.status}` : ''}` : undefined;
  return (
    <VStack gap={3}>
      <Banner status="error" title={title} description={info.message} container="section" isDismissable={false} role="alert" />
      {meta ? (
        <Banner status="info" title="详细" description={`${meta}`} container="section" collapsible>
          <ErrorDetails details={info.details} />
        </Banner>
      ) : null}
      {onRetry ? <Button label="再试一次" variant="secondary" onClick={onRetry} /> : null}
    </VStack>
  );
}

interface AsyncViewProps<T> {
  result: AsyncResult<T>;
  /** 数据为空时返回 EmptyView 内容;返回 null 表示非空。 */
  empty?: (data: T) => ReactNode | null;
  loadingLabel?: string;
  errorTitle?: string;
  children: (data: T) => ReactNode;
}

/** 统一三态:loading / error(带重试)/ empty;其余渲染 children。 */
export function AsyncView<T>({ result, empty, loadingLabel, errorTitle, children }: AsyncViewProps<T>) {
  const { state, reload } = result;
  if (state.status === 'loading') return <LoadingView label={loadingLabel} />;
  if (state.status === 'error') return <ErrorView error={state.error} onRetry={reload} title={errorTitle} />;
  const emptyNode = empty?.(state.data) ?? null;
  if (emptyNode) return <>{emptyNode}</>;
  return <>{children(state.data)}</>;
}
