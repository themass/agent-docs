import { Banner } from '@astryxdesign/core/Banner';
import { HStack } from '@astryxdesign/core/HStack';
import { MetadataList, MetadataListItem } from '@astryxdesign/core/MetadataList';
import { RadioList, RadioListItem } from '@astryxdesign/core/RadioList';
import { Section } from '@astryxdesign/core/Section';
import { TextArea } from '@astryxdesign/core/TextArea';
import { Text } from '@astryxdesign/core/Text';
import { Token } from '@astryxdesign/core/Token';
import { VStack } from '@astryxdesign/core/VStack';
import type { DiffChange } from '../api/types';
import { CheckGlyph } from '../components/hold-button';
import { isRecord } from '../lib/guards';
import { ANNOTATION_KIND_LABEL, CERTAINTY_LABEL, labelOr } from '../lib/labels';
import type { LocalDecision } from '../lib/review-rules';

// 三态编码:这条改动是什么性质 —— 史实/解释/演绎,颜色之外永远带文字。
// 未标性质的类(BFF 里的 DRAFT/UNKNOWN)诚实标出,不混进三态。
export const CLASS_TOKEN: Record<string, { color: 'green' | 'blue' | 'orange' | 'gray'; label: string }> = {
  FACT: { color: 'green', label: '史实' },
  INTERPRETATION: { color: 'blue', label: '解释' },
  DRAMATIZATION: { color: 'orange', label: '演绎' },
  DRAFT: { color: 'gray', label: '草稿' },
  UNKNOWN: { color: 'gray', label: '性质待标' },
};

// 字段名与枚举值翻成人话;认不出的原样显示,不猜。
const FIELD_LABEL: Record<string, string> = {
  audience: '学段',
  certainty: '把握',
  line_seq: '第几句',
  annotation_kind: '注释类型',
  content: '正文',
};
const FIELD_VALUES: Record<string, Record<string, string>> = {
  certainty: CERTAINTY_LABEL,
  audience: { EARLY_CHILDHOOD: '幼儿', PRIMARY: '小学', JUNIOR: '初中', SENIOR: '高中', GENERAL: '通用' },
  annotation_kind: ANNOTATION_KIND_LABEL,
};

function scalar(value: unknown, field: string): string {
  if (value === null || value === undefined) return '—';
  if (typeof value === 'string') return FIELD_VALUES[field]?.[value] ?? value;
  if (typeof value === 'number' || typeof value === 'boolean') return String(value);
  return JSON.stringify(value);
}

function KeyValues({ data }: { data: Record<string, unknown> }) {
  const entries = Object.entries(data);
  if (entries.length === 0) return <Text color="secondary">(空)</Text>;
  return (
    <MetadataList columns="single">
      {entries.map(([key, value]) => (
        <MetadataListItem key={key} label={labelOr(FIELD_LABEL, key)}>
          {Array.isArray(value) ? value.map(v => scalar(v, key)).join('、') : scalar(value, key)}
        </MetadataListItem>
      ))}
    </MetadataList>
  );
}

/** 风险码(如 certainty=LIKELY)翻成人话;认不出的原样显示。 */
function riskText(risk: string): string {
  const m = /^([a-z_]+)=(.+)$/.exec(risk);
  if (!m) return risk;
  const [, field, value] = m;
  return `${labelOr(FIELD_LABEL, field)}:${labelOr(FIELD_VALUES[field] ?? {}, value)}`;
}

/** 一条改动:它改哪儿、现在是什么、AI 想改成什么、有什么风险、这条怎么定。 */
export function ChangeCard({
  change,
  decision,
  canDecide,
  recorded,
  onDecide,
}: {
  change: DiffChange;
  decision: LocalDecision | undefined;
  /** 是否允许现在做逐项决定(提案待评审且角色允许)。 */
  canDecide: boolean;
  /** 提案已评审时,显示服务端已记录的决定(只读)。 */
  recorded: boolean;
  onDecide: (index: number, next: Partial<LocalDecision>) => void;
}) {
  const current = decision?.decision ?? null;

  return (
    <Section>
      <VStack gap={3}>
        <HStack gap={2} align="center" wrap="wrap">
          <Token size="sm" color={CLASS_TOKEN[change.classification]?.color ?? 'gray'} label={CLASS_TOKEN[change.classification]?.label ?? change.classification} />
          <Text weight="semibold">
            第 {change.index} 项 · {change.label} · {change.executable ? '批了就会写进草稿' : '只留个记录,不会改内容'}
          </Text>
          {/* 这条已经定下来的标记:挂上即自绘(动效在 styles/motion.css),没定就没有。 */}
          {change.executable && current ? (
            <HStack gap={1} align="center" aria-label={`第 ${change.index} 项已定:${current === 'APPROVE' ? '批准' : '驳回'}`}>
              {current === 'APPROVE' ? <CheckGlyph /> : <span className="od-reject-mark" aria-hidden="true">×</span>}
              <Text color="secondary">{current === 'APPROVE' ? '已定批' : '已定驳'}</Text>
            </HStack>
          ) : null}
        </HStack>
        {change.target_ref ? <Text type="supporting" color="secondary">改的是:{change.target_ref}</Text> : null}

        <VStack gap={1}>
          <Text type="label" weight="semibold">现在</Text>
          {change.before ? <KeyValues data={change.before} /> : <Text color="secondary">这儿原来是空的(新增)。</Text>}
        </VStack>
        <VStack gap={1}>
          <Text type="label" weight="semibold">AI 想改成</Text>
          <Text>{change.after}</Text>
        </VStack>

        {change.annotation && isRecord(change.annotation) ? (
          <KeyValues data={change.annotation} />
        ) : null}

        <VStack gap={1}>
          <Text type="label" weight="semibold">风险</Text>
          {change.risks.length > 0 ? (
            <Banner status="warning" title={`${change.risks.length} 条提醒`} container="card" collapsible={false}>
              <VStack gap={0.5}>
                {change.risks.map(risk => (
                  <Text key={risk}>{riskText(risk)}</Text>
                ))}
              </VStack>
            </Banner>
          ) : (
            <Text color="secondary">规则没发现风险。不等于没有,还是得你看。</Text>
          )}
        </VStack>

        {change.executable ? (
          recorded ? (
            <Text>
              当时这条定的是:
              <Text weight="semibold">{change.item_decision ? (change.item_decision.decision === 'APPROVE' ? '批准' : '驳回') : '没记录'}</Text>
              {change.item_decision?.comment ? `(${change.item_decision.comment})` : ''}
            </Text>
          ) : (
            <VStack gap={2}>
              <RadioList
                label={`第 ${change.index} 项怎么定(必选)`}
                data-decision-group=""
                value={current ?? ''}
                onChange={value => onDecide(change.index, { decision: value as 'APPROVE' | 'REJECT' })}
                isDisabled={!canDecide}
              >
                <RadioListItem value="APPROVE" label="批这一条(写进草稿)" />
                <RadioListItem value="REJECT" label="驳这一条" />
              </RadioList>
              <TextArea
                label={`第 ${change.index} 项的评语(可不填)`}
                isOptional
                isDisabled={!canDecide}
                value={decision?.comment ?? ''}
                onChange={value => onDecide(change.index, { comment: value })}
                rows={2}
              />
            </VStack>
          )
        ) : (
          <Text color="secondary">这条不会写进内容,不用逐项定。</Text>
        )}
      </VStack>
    </Section>
  );
}
