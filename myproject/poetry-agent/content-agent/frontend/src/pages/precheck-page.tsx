import { getPrecheck } from '../api/client';
import type { Precheck } from '../api/types';
import { AsyncView, EmptyView } from '../components/async-view';
import { PageHeader } from '../components/page-header';
import { RuleStatusMark } from '../components/status';
import { WorkScope } from '../components/work-scope';
import { Banner } from '@astryxdesign/core/Banner';
import { Collapsible } from '@astryxdesign/core/Collapsible';
import { Heading } from '@astryxdesign/core/Heading';
import { MetadataList, MetadataListItem } from '@astryxdesign/core/MetadataList';
import { Section } from '@astryxdesign/core/Section';
import { Table } from '@astryxdesign/core/Table';
import { Text } from '@astryxdesign/core/Text';
import { VStack } from '@astryxdesign/core/VStack';
import { formatTime } from '../lib/format';
import { RULE_GLOSS } from '../lib/labels';
import { useAsync } from '../lib/use-async';

const VERDICT: Record<string, { title: string }> = {
  READY_FOR_HUMAN_PUBLISH: { title: 'READY_FOR_HUMAN_PUBLISH · 具备交由人工决定是否发布的前置条件' },
  BLOCKED: { title: 'BLOCKED · 有规则失败,不能进入人工发布' },
  INCOMPLETE: { title: 'INCOMPLETE · 有规则未评估,结论不完整' },
};

function PrecheckBody({ data }: { data: Precheck }) {
  const verdict = VERDICT[data.verdict] ?? { title: data.verdict };
  const counts = { PASS: 0, FAIL: 0, NOT_EVALUATED: 0 } as Record<string, number>;
  for (const rule of data.rules) counts[rule.status] = (counts[rule.status] ?? 0) + 1;

  return (
    <VStack gap={5}>
      <Section>
        <VStack gap={2}>
          <Heading level={2}>总判定</Heading>
          <Text weight="semibold">{verdict.title}</Text>
          <Text type="supporting" color="secondary">
            通过 {counts.PASS} · 失败 {counts.FAIL} · 未评估 {counts.NOT_EVALUATED} · 评估时间 {formatTime(data.evaluated_at)}
          </Text>
          <Banner
            status="info"
            title="READY_FOR_HUMAN_PUBLISH 不等于已发布。"
            description="这只表示前置条件满足,是否发布由人通过 Java 发布闸门决定。Poetry Studio 里没有、也不会有发布入口。"
            container="card"
            role="note"
          />
          {data.note ? <Text color="secondary">{data.note}</Text> : null}
        </VStack>
      </Section>

      <VStack gap={2}>
        <Heading level={2}>bundle 状态</Heading>
        {data.bundle.state === 'EVALUATED' ? (
          <MetadataList columns="multi">
            <MetadataListItem label="bundle">{data.bundle.script_id ?? '—'}</MetadataListItem>
            <MetadataListItem label="版本">{data.bundle.script_version ?? '—'}</MetadataListItem>
          </MetadataList>
        ) : (
          <Banner
            status="info"
            title="没有可读的 bundle(NOT_AVAILABLE)"
            description="依赖 bundle 的规则标为「没评估」,只评估了能由 Java 数据判断的规则。"
            container="card"
          />
        )}
        {data.bundle.shape_failures && data.bundle.shape_failures.length > 0 ? (
          <Banner status="error" title="bundle 结构问题" container="card" collapsible={false}>
            <VStack gap={0.5}>
              {data.bundle.shape_failures.map(f => (
                <Text key={f}>{f}</Text>
              ))}
            </VStack>
          </Banner>
        ) : null}
      </VStack>

      <VStack gap={2}>
        <Heading level={2}>{`${data.rules.length} 条规则`}</Heading>
        {data.rules.length === 0 ? (
          <EmptyView title="没有规则结果">BFF 没有返回任何规则。</EmptyView>
        ) : (
          <Table
            idKey="key"
            density="compact"
            aria-label="发布前检查规则。DATA = 由 Java 数据判断;BUNDLE = 需要 bundle 才能判断。"
            data={data.rules.map(rule => ({ key: rule.id, rule }))}
            columns={[
              { key: 'id', header: '规则', renderCell: row => row.rule.id },
              {
                key: 'name',
                header: '名称',
                renderCell: row => (
                  <VStack gap={0.5}>
                    <Text>{row.rule.name}</Text>
                    {RULE_GLOSS[row.rule.id] ? <Text type="supporting" color="secondary">{RULE_GLOSS[row.rule.id]}</Text> : null}
                  </VStack>
                ),
              },
              { key: 'evaluation', header: '依据', renderCell: row => row.rule.evaluation },
              { key: 'status', header: '结果', renderCell: row => <RuleStatusMark status={row.rule.status} /> },
              {
                key: 'details',
                header: '详情',
                renderCell: row =>
                  row.rule.details.length > 0 ? (
                    <Collapsible trigger={<Text>{`${row.rule.details.length} 条`}</Text>}>
                      <VStack gap={0.5}>
                        {row.rule.details.map((d, i) => (
                          <Text key={i}>{d}</Text>
                        ))}
                      </VStack>
                    </Collapsible>
                  ) : (
                    <Text color="secondary">无详情</Text>
                  ),
              },
            ]}
          />
        )}
      </VStack>
    </VStack>
  );
}

function PrecheckLoader({ workId }: { workId: string }) {
  const result = useAsync(signal => getPrecheck(workId, signal), [workId]);
  return (
    <AsyncView result={result} loadingLabel="正在评估规则…" errorTitle="发布前检查加载失败">
      {data => <PrecheckBody data={data} />}
    </AsyncView>
  );
}

export function PrecheckPage() {
  return (
    <>
      <PageHeader title="发布前检查" lead="只读清单。显示每条规则的依据与结果,不提供任何发布动作。" />
      <WorkScope>{work => <PrecheckLoader workId={work.work_id} />}</WorkScope>
    </>
  );
}
