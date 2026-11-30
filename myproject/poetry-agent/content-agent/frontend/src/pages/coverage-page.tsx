import { useState } from 'react';
import { CheckboxInput } from '@astryxdesign/core/CheckboxInput';
import { Heading } from '@astryxdesign/core/Heading';
import { ProgressBar } from '@astryxdesign/core/ProgressBar';
import { StatusDot } from '@astryxdesign/core/StatusDot';
import { Table } from '@astryxdesign/core/Table';
import { Text } from '@astryxdesign/core/Text';
import { VStack } from '@astryxdesign/core/VStack';
import { getCoverage, getGapReport } from '../api/client';
import type { Coverage, Gap, GapReport } from '../api/types';
import { AsyncView, EmptyView, ErrorView, LoadingView } from '../components/async-view';
import { PageHeader } from '../components/page-header';
import { WorkScope } from '../components/work-scope';
import { LAYER_LABEL, LAYER_ORDER } from '../lib/labels';
import { useAsync, type AsyncResult } from '../lib/use-async';

const TOTAL_LABEL: Record<string, string> = {
  lines: '诗句',
  versions: '文本版本',
  backgrounds: '背景',
  annotations: '注释',
  claims: '说法(claim)',
  sources: '来源',
  citations: '引用',
};

function Distribution({ title, rows, total }: { title: string; rows: [string, number][]; total: number }) {
  return (
    <VStack gap={2}>
      <Heading level={3}>{title}</Heading>
      {rows.length === 0 ? (
        <Text color="secondary">还没有数据。</Text>
      ) : (
        rows.map(([name, count]) => (
          <ProgressBar
            key={name}
            label={`${name} ${count} 条`}
            value={count}
            max={Math.max(total, 1)}
            hasValueLabel
            formatValueLabel={(v, m) => `${v} / ${m}(${m > 0 ? Math.round((v / m) * 100) : 0}%)`}
            variant="neutral"
          />
        ))
      )}
    </VStack>
  );
}

function sum(record: Record<string, number>): number {
  return Object.values(record).reduce((a, b) => a + b, 0);
}

type LineRow = {
  key: string;
  version_id: string;
  line_seq: number;
  content: string;
  annotation_count: number;
  background_count: number;
  layers: string[];
  gap: string;
};

function LineMatrix({ coverage }: { coverage: Coverage }) {
  const [gapsOnly, setGapsOnly] = useState(false);
  const multiVersion = new Set(coverage.lines.map(l => l.version_id)).size > 1;
  const rows: LineRow[] = coverage.lines.map(line => {
    const noAnnotation = line.annotation_count === 0;
    const noBackground = line.background_count === 0;
    return {
      key: `${line.version_id}#${line.line_seq}`,
      version_id: line.version_id,
      line_seq: line.line_seq,
      content: line.content,
      annotation_count: line.annotation_count,
      background_count: line.background_count,
      layers: line.layers,
      gap: [noAnnotation ? '缺注释' : null, noBackground ? '缺背景' : null].filter(Boolean).join('、') || '不缺',
    };
  });
  const gapRows = rows.filter(r => r.gap !== '不缺');
  const shown = gapsOnly ? gapRows : rows;

  if (coverage.lines.length === 0) {
    return <EmptyView title="这个作品还没有诗句">没有文本版本或诗句,列不出逐句情况。</EmptyView>;
  }
  return (
    <VStack gap={2}>
      <CheckboxInput
        label={`只看有缺口的句子(${gapRows.length} / ${rows.length})`}
        value={gapsOnly}
        onChange={setGapsOnly}
      />
      <Table
        idKey="key"
        density="compact"
        data={shown}
        columns={[
          ...(multiVersion ? [{ key: 'version_id', header: '版本' }] : []),
          { key: 'line_seq', header: '第几句' },
          { key: 'content', header: '诗句' },
          { key: 'annotation_count', header: '注释' },
          { key: 'background_count', header: '背景' },
          ...LAYER_ORDER.map(layer => ({
            key: `layer_${layer}` as const,
            header: LAYER_LABEL[layer],
            renderCell: (row: LineRow) =>
              row.layers.includes(layer) ? <StatusDot variant="success" label="有" /> : <StatusDot variant="neutral" label="无" />,
          })),
          {
            key: 'gap',
            header: '缺不缺',
            renderCell: (row: LineRow) =>
              row.gap === '不缺' ? <StatusDot variant="success" label="不缺" /> : <StatusDot variant="warning" label={row.gap} />,
          },
        ]}
      />
    </VStack>
  );
}

type GapRow = {
  key: string;
  code: string;
  severity: string;
  message: string;
  target: string;
};

function GapList({ coverage, gaps }: { coverage: Coverage; gaps: AsyncResult<GapReport> }) {
  const merged = new Map<string, Gap[]>();
  const state = gaps.state;
  if (state.status === 'ready') {
    for (const gap of state.data.gaps) merged.set(gap.code, [...(merged.get(gap.code) ?? []), gap]);
  }
  const codes = [...new Set([...coverage.gap_codes, ...merged.keys()])];
  const rows: GapRow[] = codes.flatMap(code => {
    const details = merged.get(code);
    if (!details) {
      return [{ key: code, code, severity: '—', message: '明细没加载出来', target: '—' }];
    }
    return details.map((gap, index) => ({
      key: `${code}-${index}`,
      code,
      severity: gap.severity ?? '—',
      message: gap.message ?? '—',
      target: gap.target_ref ?? '—',
    }));
  });
  return (
    <VStack gap={2}>
      <Heading level={2}>缺的都是哪类</Heading>
      {state.status === 'loading' ? <LoadingView label="正在加载明细…" /> : null}
      {state.status === 'error' ? <ErrorView error={state.error} title="明细加载失败" onRetry={gaps.reload} /> : null}
      {codes.length === 0 ? (
        <EmptyView title="没有报出缺口">
          Java 的完整性报告没列缺口。这不等于可以上线,还得看「发布前检查」。
        </EmptyView>
      ) : (
        <Table
          idKey="key"
          density="compact"
          data={rows}
          columns={[
            { key: 'code', header: '哪类' },
            { key: 'severity', header: '要紧程度' },
            { key: 'message', header: '怎么回事' },
            { key: 'target', header: '在哪儿' },
          ]}
        />
      )}
    </VStack>
  );
}

function CoverageBody({ workId }: { workId: string }) {
  const coverage = useAsync(signal => getCoverage(workId, signal), [workId]);
  const gaps = useAsync(signal => getGapReport(workId, signal), [workId]);
  return (
    <AsyncView result={coverage} loadingLabel="正在加载…" errorTitle="覆盖数据加载失败">
      {data => {
        const claimsTotal = sum(data.claims_by_status);
        const sourcesTotal = sum(data.sources_by_verification);
        const checkable = data.claims_checkable;
        return (
          <VStack gap={6}>
            <VStack gap={2}>
              <Heading level={2}>都有多少</Heading>
              <Table
                density="compact"
                dividers="none"
                data={Object.entries(data.totals).map(([key, value]) => ({
                  key,
                  name: TOTAL_LABEL[key] ?? key,
                  count: value,
                }))}
                columns={[
                  { key: 'name', header: '什么' },
                  { key: 'count', header: '多少条' },
                ]}
              />
              {data.publication ? (
                <Text type="supporting" color="secondary">
                  作品状态 {data.publication.work_status ?? '—'} · 已上线的说法 {data.publication.published_claims ?? 0} 条 · 审计检查{' '}
                  {data.publication.audit_checks ?? '—'} 项
                  {data.publication.audit_non_zero && data.publication.audit_non_zero.length > 0
                    ? `,其中 ${data.publication.audit_non_zero.length} 项不是零`
                    : ',没有非零项'}
                </Text>
              ) : null}
            </VStack>

            <VStack gap={3}>
              <Heading level={2}>说法与来源</Heading>
              <Distribution title="说法按状态" total={claimsTotal} rows={Object.entries(data.claims_by_status)} />
              <Distribution title="来源按核验状态" total={sourcesTotal} rows={Object.entries(data.sources_by_verification)} />
              <ProgressBar
                label="查得到出处的说法(至少有一条真出处)"
                value={checkable.checkable}
                max={checkable.total}
                hasValueLabel
                formatValueLabel={(v, m) => `${v} / ${m}`}
                variant={checkable.checkable === checkable.total ? 'success' : 'warning'}
              />
            </VStack>

            <VStack gap={2}>
              <Heading level={2}>四层背景</Heading>
              <Table
                idKey="layer"
                density="compact"
                data={LAYER_ORDER.map(layer => {
                  const item = data.layers[layer] ?? {};
                  const count = item.count ?? 0;
                  const linked = item.linked_lines ?? 0;
                  return {
                    layer,
                    name: LAYER_LABEL[layer],
                    count,
                    linked,
                    state:
                      count === 0
                        ? { variant: 'warning' as const, label: '这一层还没有背景' }
                        : linked === 0
                          ? { variant: 'warning' as const, label: '有背景但没挂到诗句上' }
                          : { variant: 'success' as const, label: '已覆盖' },
                  };
                })}
                columns={[
                  { key: 'name', header: '哪一层' },
                  { key: 'count', header: '背景条数' },
                  { key: 'linked', header: '挂了几句诗' },
                  { key: 'state', header: '怎么样', renderCell: row => <StatusDot variant={row.state.variant} label={row.state.label} /> },
                ]}
              />
            </VStack>

            <VStack gap={2}>
              <Heading level={2}>逐句看</Heading>
              <LineMatrix coverage={data} />
            </VStack>

            <GapList coverage={data} gaps={gaps} />
          </VStack>
        );
      }}
    </AsyncView>
  );
}

export function CoveragePage() {
  return (
    <>
      <PageHeader title="缺口" lead="哪句没注释、哪层没背景、哪些说法还没有查得到的出处。" />
      <WorkScope>{work => <CoverageBody workId={work.work_id} />}</WorkScope>
    </>
  );
}
