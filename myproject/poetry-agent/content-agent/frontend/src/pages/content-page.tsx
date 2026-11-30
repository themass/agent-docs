import { useMemo, useState } from 'react';
import { Heading } from '@astryxdesign/core/Heading';
import { Link } from '@astryxdesign/core/Link';
import { List, ListItem } from '@astryxdesign/core/List';
import { Section } from '@astryxdesign/core/Section';
import { Selector } from '@astryxdesign/core/Selector';
import { Table } from '@astryxdesign/core/Table';
import { Text } from '@astryxdesign/core/Text';
import { HStack } from '@astryxdesign/core/HStack';
import { VStack } from '@astryxdesign/core/VStack';
import { getOverview } from '../api/client';
import type { StudioAnnotation, StudioView } from '../api/types';
import { AsyncView, EmptyView } from '../components/async-view';
import { PageHeader } from '../components/page-header';
import { BasisLegend, BasisText } from '../components/trust';
import { ContentStatusMark, LocatorMark, VerificationMark } from '../components/status';
import { WorkScope } from '../components/work-scope';
import { ANNOTATION_KIND_LABEL, CERTAINTY_LABEL, CLAIM_KIND_LABEL, LAYER_LABEL, LAYER_ORDER, labelOr } from '../lib/labels';
import { basisOfClaim, claimVerified, indexBy } from '../lib/trust';
import { useAsync } from '../lib/use-async';

type CitationRow = {
  key: string;
  state: string;
  sourceTitle: string;
  locator: string;
  excerpt: string;
};

type ClaimRow = {
  key: string;
  claimId: string;
  kind: string;
  certainty: string;
  status: string | undefined;
  citations: CitationRow[];
};

function ContentBody({ view }: { view: StudioView }) {
  const claims = useMemo(() => indexBy(view.claims, c => c.id), [view.claims]);
  const versions = view.versions;
  const [versionId, setVersionId] = useState(versions[0]?.id ?? '');
  const version = versions.find(v => v.id === versionId) ?? versions[0];

  const workStatus = view.work?.status ?? view.content_status_by_id[view.work?.id ?? ''];

  const lines = view.lines.filter(l => l.version_id === version?.id);
  const linesOfBackground = useMemo(() => {
    const map = new Map<string, number[]>();
    for (const link of view.background_lines) {
      map.set(link.background_id, [...(map.get(link.background_id) ?? []), link.line_seq]);
    }
    return map;
  }, [view.background_lines]);
  const backgroundsOfLine = (seq: number) =>
    view.background_lines
      .filter(link => link.version_id === version?.id && link.line_seq === seq)
      .map(link => view.backgrounds.find(b => b.id === link.background_id))
      .filter((b): b is NonNullable<typeof b> => b !== undefined);
  const annotationsOfLine = (seq: number): StudioAnnotation[] =>
    view.annotations.filter(a => a.version_id === version?.id && a.line_seq === seq);

  const claimText = (claimId: string | null | undefined, text: string) => {
    const claim = claimId ? claims.get(claimId) : undefined;
    return (
      <BasisText basis={basisOfClaim(claim)} verified={claimId ? claimVerified(claimId, view.citations) : false}>
        {text}
      </BasisText>
    );
  };

  return (
    <VStack gap={6}>
      <Section>
        <VStack gap={2}>
          <HStack gap={3} align="center" wrap="wrap">
            <Heading level={2}>{view.work?.title ?? view.work?.id ?? '作品'}</Heading>
            <ContentStatusMark status={workStatus} />
          </HStack>
          <BasisLegend />
        </VStack>
      </Section>

      <VStack gap={2}>
        <Heading level={2}>诗句与注释</Heading>
        {versions.length > 1 ? (
          <Selector
            label="文本版本"
            width={260}
            value={version?.id ?? ''}
            options={versions.map(v => ({ value: v.id, label: v.label ?? v.version_code ?? v.id }))}
            onChange={value => setVersionId(value ?? '')}
          />
        ) : null}
        {version ? (
          <HStack gap={3} align="center" wrap="wrap">
            <ContentStatusMark status={view.version_status_by_id[version.id] ?? version.status} />
            <Text type="supporting" color="secondary">
              {version.source_locator ? `版本出处:${version.source_locator}` : '这个版本的出处还没填'}
            </Text>
          </HStack>
        ) : null}
        {lines.length === 0 ? (
          <EmptyView title="这个版本没有诗句">没有可展示的诗句。</EmptyView>
        ) : (
          <List density="balanced" hasDividers>
            {lines.map(line => {
              const annotations = annotationsOfLine(line.line_seq);
              const backgrounds = backgroundsOfLine(line.line_seq);
              return (
                <ListItem
                  key={`${line.version_id}-${line.line_seq}`}
                  label={<Text weight="semibold">{`第 ${line.line_seq} 句:${line.content}`}</Text>}
                  description={
                    <VStack gap={1}>
                      {line.pinyin ? <Text type="supporting" color="secondary">{line.pinyin}</Text> : null}
                      {annotations.length === 0 ? (
                        <Text color="secondary">这一句还没有注释。</Text>
                      ) : (
                        annotations.map(a => (
                          <VStack key={a.id} gap={0.5}>
                            <Text type="supporting" color="secondary">
                              {labelOr(ANNOTATION_KIND_LABEL, a.annotation_kind)}
                              {a.audience ? ` · 受众 ${a.audience}` : ''}
                            </Text>
                            {claimText(a.claim_id, a.content ?? '')}
                          </VStack>
                        ))
                      )}
                    </VStack>
                  }
                  endContent={
                    backgrounds.length > 0 ? (
                      <Text type="supporting" color="secondary">
                        {`关联诗句:${backgrounds.map(b => labelOr(LAYER_LABEL, b.layer)).join('、')}`}
                      </Text>
                    ) : (
                      <Text type="supporting" color="secondary">暂时没挂背景</Text>
                    )
                  }
                />
              );
            })}
          </List>
        )}
      </VStack>

      <VStack gap={3}>
        <Heading level={2}>四层背景</Heading>
        {view.backgrounds.length === 0 ? (
          <EmptyView title="这个作品还没有背景">眼前、这座城、这个天下、这个人,四层都是空的。</EmptyView>
        ) : (
          LAYER_ORDER.map(layer => {
            const items = view.backgrounds.filter(b => b.layer === layer);
            return (
              <VStack key={layer} gap={2}>
                <Heading level={3}>{LAYER_LABEL[layer]}</Heading>
                {items.length === 0 ? (
                  <Text color="secondary">这一层暂时没有背景。</Text>
                ) : (
                  <List density="balanced" hasDividers>
                    {items.map(b => {
                      const seqs = (linesOfBackground.get(b.id) ?? []).sort((x, y) => x - y);
                      return (
                        <ListItem
                          key={b.id}
                          label={claimText(b.claim_id, b.body_text ?? '')}
                          description={
                            <Text type="supporting" color="secondary">
                              {seqs.length > 0 ? `挂在第 ${seqs.join('、')} 句上` : '这条背景还没挂到任何一句诗'}
                              {b.audience ? ` · 受众 ${b.audience}` : ''}
                            </Text>
                          }
                          endContent={<ContentStatusMark status={view.content_status_by_id[b.id]} />}
                        />
                      );
                    })}
                  </List>
                )}
              </VStack>
            );
          })
        )}
      </VStack>

      <VStack gap={2}>
        <Heading level={2}>说法与出处</Heading>
        {view.claims.length === 0 ? (
          <EmptyView title="这个作品还没有说法">没有说法,也就没有查得到的出处。</EmptyView>
        ) : (
          <Table
            idKey="key"
            density="compact"
            data={view.claims.map<ClaimRow>(claim => ({
              key: claim.id,
              claimId: claim.id,
              kind: labelOr(CLAIM_KIND_LABEL, claim.claim_kind),
              certainty: labelOr(CERTAINTY_LABEL, claim.certainty),
              status: view.claim_status_by_id[claim.id] ?? claim.status,
              citations: view.citations
                .filter(c => c.claim_id === claim.id)
                .map(c => ({
                  key: `${c.claim_id}-${c.source_id}`,
                  state: c.verification_status ?? 'PENDING',
                  sourceTitle: view.sources.find(s => s.id === c.source_id)?.title ?? c.source_id,
                  locator: (c.locator ?? '').trim(),
                  excerpt: c.evidence_excerpt ?? '',
                })),
            }))}
            columns={[
              { key: 'claim', header: '说法', renderCell: row => claimText(row.claimId, claims.get(row.claimId)?.value_text ?? '') },
              { key: 'kind', header: '哪类' },
              { key: 'certainty', header: '多有把握' },
              { key: 'status', header: '状态', renderCell: row => <ContentStatusMark status={row.status} /> },
              {
                key: 'citations',
                header: '出处',
                renderCell: row =>
                  row.citations.length === 0 ? (
                    <Text color="secondary">没有引用</Text>
                  ) : (
                    <VStack gap={1}>
                      {row.citations.map(c => (
                        <VStack key={c.key} gap={0.5}>
                          <HStack gap={2} align="center" wrap="wrap">
                            <VerificationMark status={c.state} />
                            <Link href={`#/sources?source=${encodeURIComponent(c.sourceTitle)}`}>{c.sourceTitle}</Link>
                          </HStack>
                          {c.locator === '' ? <LocatorMark state="MISSING" /> : <Text type="supporting" color="secondary">{`${c.locator}${c.excerpt ? ` · 摘:${c.excerpt}` : ''}`}</Text>}
                        </VStack>
                      ))}
                    </VStack>
                  ),
              },
            ]}
          />
        )}
      </VStack>
    </VStack>
  );
}

function ContentLoader({ workId }: { workId: string }) {
  const result = useAsync(signal => getOverview(workId, signal), [workId]);
  return (
    <AsyncView result={result} loadingLabel="正在加载作品内容…" errorTitle="作品内容加载失败">
      {view => <ContentBody view={view} />}
    </AsyncView>
  );
}

export function ContentPage() {
  return (
    <>
      <PageHeader title="作品" lead="这首诗现在长什么样:诗句、注释、四层背景、说法和它们的出处。只读,不改任何东西。" />
      <WorkScope>{work => <ContentLoader workId={work.work_id} />}</WorkScope>
    </>
  );
}
