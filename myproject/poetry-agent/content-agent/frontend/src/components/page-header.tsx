import { useEffect, useRef, type ReactNode } from 'react';
import { Heading } from '@astryxdesign/core/Heading';
import { HStack } from '@astryxdesign/core/HStack';
import { VStack } from '@astryxdesign/core/VStack';
import { Text } from '@astryxdesign/core/Text';

/** 页面标题:路由切换后获得焦点并更新 document.title,读屏用户知道已换页。 */
export function PageHeader({ title, lead, actions }: { title: string; lead?: ReactNode; actions?: ReactNode }) {
  const ref = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    document.title = `${title} · 诗词时空`;
    ref.current?.focus();
  }, [title]);
  return (
    <VStack gap={1} paddingBlock={1}>
      <HStack gap={4} hAlign="between" align="start" wrap="wrap">
        <Heading level={1} ref={ref} tabIndex={-1}>
          {title}
        </Heading>
        {actions ? <HStack gap={2}>{actions}</HStack> : null}
      </HStack>
      {lead ? (
        <Text type="supporting" color="secondary">
          {lead}
        </Text>
      ) : null}
    </VStack>
  );
}
