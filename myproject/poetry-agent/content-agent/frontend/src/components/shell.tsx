import { useState, type ReactNode } from 'react';
import { AppShell } from '@astryxdesign/core/AppShell';
import { SideNav, SideNavHeading, SideNavItem, SideNavSection } from '@astryxdesign/core/SideNav';
import { Badge } from '@astryxdesign/core/Badge';
import { Banner } from '@astryxdesign/core/Banner';
import { Button } from '@astryxdesign/core/Button';
import { HStack } from '@astryxdesign/core/HStack';
import { Layout, LayoutFooter } from '@astryxdesign/core/Layout';
import { List, ListItem } from '@astryxdesign/core/List';
import { Text } from '@astryxdesign/core/Text';
import { getReadiness, listProposals, listSources, listTasks } from '../api/client';
import { useActor } from '../lib/actor';
import { ROLE_LABEL } from '../lib/labels';
import { useRoute } from '../lib/router';
import { useAsync } from '../lib/use-async';
import { ActorDialog } from './actor-dialog';
import { ErrorBoundary } from './error-boundary';

export const NAV: { href: string; root: string; label: string; icon: string; section: string }[] = [
  { href: '#/workbench', root: 'workbench', label: '工作台', icon: 'home', section: '编稿' },
  { href: '#/tasks', root: 'tasks', label: '派活', icon: 'clipboard', section: '编稿' },
  { href: '#/proposals', root: 'proposals', label: 'AI 起草的改动', icon: 'pencilSquare', section: '编稿' },
  { href: '#/coverage', root: 'coverage', label: '缺口', icon: 'funnel', section: '核对' },
  { href: '#/sources', root: 'sources', label: '出处', icon: 'bookOpen', section: '核对' },
  { href: '#/content', root: 'content', label: '作品', icon: 'document', section: '核对' },
  { href: '#/precheck', root: 'precheck', label: '发布前检查', icon: 'checkCircle', section: '核对' },
];

function ReadinessFooter() {
  const result = useAsync(signal => getReadiness(signal), []);
  const state = result.state;
  let text = '正在确认后端…';
  if (state.status === 'error') text = '后端不可达';
  else if (state.status === 'ready') {
    const d = state.data;
    text = `后端可达 · 跑活 ${d.worker_configured ? '已配好' : '没配'} · 审核通道 ${
      d.reviewer_token_configured ? '已配好' : '没配'
    }`;
  }
  return (
    <LayoutFooter>
      <HStack gap={4} hAlign="between" align="center" wrap="wrap">
        <Text type="supporting" color="secondary">AI 只会起草草稿,发布权在人手上。</Text>
        <Text type="supporting" color="secondary">{text}</Text>
      </HStack>
    </LayoutFooter>
  );
}

function AccountArea({ onSwitch }: { onSwitch: () => void }) {
  const { actor, name, mode, logout } = useActor();
  return (
    <List density="compact">
      <ListItem
        label={mode === 'off' ? actor.actor_id : name}
        description={mode === 'off' ? `${ROLE_LABEL[actor.role]} · 未接入登录` : ROLE_LABEL[actor.role]}
        endContent={
          mode === 'off' ? (
            <Button label="切换身份" variant="ghost" size="sm" aria-haspopup="dialog" onClick={onSwitch} />
          ) : (
            <Button label="退出登录" variant="ghost" size="sm" onClick={logout} />
          )
        }
      />
    </List>
  );
}

/** 导航上的待处理数:取列表第一页的 has_more 之外没法给准数,所以给「本页条数+,还有更多」是不诚实的 ——
 *  这里只数真正待处理的状态,失败就不显示徽标,绝不用猜的数。 */
function useQueueCounts() {
  const result = useAsync(async signal => {
    const [tasks, proposals, sources] = await Promise.all([
      listTasks({ status: 'AWAITING_REVIEW', limit: 100, offset: 0 }, signal),
      listProposals({ status: 'REVIEW_REQUIRED', limit: 100, offset: 0 }, signal),
      listSources({ verification_status: 'PENDING', limit: 100, offset: 0 }, signal),
    ]);
    const capped = (n: number, more: boolean) => (more ? `${n}+` : String(n));
    return {
      tasks: capped(tasks.items.length, tasks.has_more),
      proposals: capped(proposals.items.length, proposals.has_more),
      sources: capped(sources.items.length, sources.has_more),
    };
  }, []);
  return result.state.status === 'ready' ? result.state.data : null;
}

export function Shell({ children }: { children: ReactNode }) {
  const route = useRoute();
  const { mode, warning } = useActor();
  const [dialog, setDialog] = useState(false);
  const root = route.segments[0] ?? 'workbench';
  const counts = useQueueCounts();
  const badgeFor = (key: string): ReactNode => {
    const value = counts?.[key as keyof typeof counts];
    return value && value !== '0' ? <Badge label={value} variant="warning" /> : null;
  };

  const section = (title: string): ReactNode => (
    <SideNavSection title={title}>
      {NAV.filter(item => item.section === title).map(item => (
        <SideNavItem
          key={item.href}
          label={item.label}
          icon={item.icon}
          href={item.href}
          endContent={badgeFor(item.root)}
          isSelected={root === item.root || (item.root === 'workbench' && route.segments.length === 0)}
        />
      ))}
    </SideNavSection>
  );

  return (
    <AppShell
      height="fill"
      contentPadding={0}
      variant="section"
      banner={
        mode === 'off' ? <Banner status="warning" title="离线演示模式" description={warning} container="section" /> : null
      }
      sideNav={
        <SideNav
          header={<SideNavHeading heading="诗词时空" subheading="编辑工作台" headingHref="#/workbench" />}
          footer={<AccountArea onSwitch={() => setDialog(true)} />}
        >
          {section('编稿')}
          {section('核对')}
        </SideNav>
      }
    >
      <Layout height="fill" footer={<ReadinessFooter />}>
        <ErrorBoundary resetKey={route.path}>{children}</ErrorBoundary>
      </Layout>
      {dialog && mode === 'off' ? <ActorDialog onClose={() => setDialog(false)} /> : null}
    </AppShell>
  );
}
