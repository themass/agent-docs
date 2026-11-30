import { useState } from 'react';
import { Banner } from '@astryxdesign/core/Banner';
import { Dialog } from '@astryxdesign/core/Dialog';
import { Heading } from '@astryxdesign/core/Heading';
import { List, ListItem } from '@astryxdesign/core/List';
import { MetadataList, MetadataListItem } from '@astryxdesign/core/MetadataList';
import { Selector } from '@astryxdesign/core/Selector';
import { Section } from '@astryxdesign/core/Section';
import { TextArea } from '@astryxdesign/core/TextArea';
import { TextInput } from '@astryxdesign/core/TextInput';
import { Text } from '@astryxdesign/core/Text';
import { Grid } from '@astryxdesign/core/Grid';
import { HStack } from '@astryxdesign/core/HStack';
import { VStack } from '@astryxdesign/core/VStack';
import { getReadiness, listSources, postVerification, putLocator, sourceIdOf } from '../api/client';
import type { Source, SourceCitation } from '../api/types';
import { useAnnounce } from '../components/announcer';
import { AsyncView, EmptyView, ErrorView } from '../components/async-view';
import { ErrorDetails } from '../components/error-details';
import { PageHeader } from '../components/page-header';
import { Button, Pager } from '../components/ui';
import { LocatorMark, VerificationMark } from '../components/status';
import { useActor } from '../lib/actor';
import { describeError, errorCode } from '../lib/errors';
import { sourceDenyReason } from '../lib/permissions';
import { useQueryUpdater, useRoute } from '../lib/router';
import { useAsync } from '../lib/use-async';
import { validateLocator, validateSignature } from '../lib/validation';

const PAGE_SIZE = 20;

/** off 模式:署名作为 actor_id 随请求体提交;required 模式:不带 actor,服务端以令牌为准。 */
function actorField(mode: 'off' | 'required', signature: string, role: Parameters<typeof sourceDenyReason>[0]) {
  return mode === 'off' ? { actor: { actor_id: signature.trim(), role } } : {};
}

export interface VerifyGate {
  allowed: boolean;
  reasons: string[];
}

/** VERIFY 的前端门槛:角色、署名、且所有 citation 的 locator_state 必须为 SET。后端为准。 */
export function verifyGate(role: Parameters<typeof sourceDenyReason>[0], signature: string, citations: SourceCitation[]): VerifyGate {
  const reasons: string[] = [];
  const roleReason = sourceDenyReason(role);
  if (roleReason) reasons.push(roleReason);
  const sig = validateSignature(signature);
  if (sig) reasons.push(`署名:${sig}`);
  for (const c of citations) {
    if (c.locator_state !== 'SET') {
      reasons.push(`「${c.claim_value ?? c.claim_id}」这条的出处还没填实,先填完保存。`);
    }
  }
  return { allowed: reasons.length === 0, reasons };
}

export function rejectGate(role: Parameters<typeof sourceDenyReason>[0], signature: string): VerifyGate {
  const reasons: string[] = [];
  const roleReason = sourceDenyReason(role);
  if (roleReason) reasons.push(roleReason);
  const sig = validateSignature(signature);
  if (sig) reasons.push(`署名:${sig}`);
  return { allowed: reasons.length === 0, reasons };
}

function CitationEditor({
  source,
  citation,
  signature,
  disabled,
  onSaved,
}: {
  source: Source;
  citation: SourceCitation;
  signature: string;
  disabled: boolean;
  onSaved: () => void;
}) {
  const { actor, mode } = useActor();
  const announce = useAnnounce();
  const [locator, setLocator] = useState(citation.locator_state === 'SET' ? citation.locator ?? '' : '');
  const [excerpt, setExcerpt] = useState(citation.evidence_excerpt ?? '');
  const [note, setNote] = useState('');
  const [locatorError, setLocatorError] = useState<string | null>(null);
  const [sigError, setSigError] = useState<string | null>(null);
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [saved, setSaved] = useState(false);

  const save = async () => {
    if (pending) return;
    const lerr = validateLocator(locator);
    const serr = validateSignature(signature);
    setLocatorError(lerr);
    setSigError(serr);
    setError(null);
    setSaved(false);
    if (lerr || serr) {
      announce('表单有错,先改再存。', true);
      return;
    }
    setPending(true);
    try {
      await putLocator(citation.claim_id, sourceIdOf(source), {
        ...actorField(mode, signature, actor.role),
        locator: locator.trim(),
        ...(excerpt.trim() ? { evidence_excerpt: excerpt.trim() } : {}),
        ...(note.trim() ? { note: note.trim() } : {}),
      });
      setSaved(true);
      announce('出处存好了。');
      onSaved();
    } catch (e) {
      setError(e);
      announce(`没存上:${describeError(e).message}`, true);
    } finally {
      setPending(false);
    }
  };

  return (
    <Section>
      <VStack gap={2}>
        <HStack gap={3} align="center" wrap="wrap">
          <Text weight="semibold">{citation.claim_value ?? citation.claim_id}</Text>
          <LocatorMark state={citation.locator_state} />
        </HStack>
        <TextInput
          label="出处(卷 / 页 / 篇名)"
          description="只填你亲眼对着原文核过的定位。别抄 AI 猜的,也别填占位词。"
          value={locator}
          onChange={value => setLocator(value)}
          isDisabled={disabled}
          status={locatorError ? { type: 'error', message: locatorError } : undefined}
        />
        <TextArea
          label="摘原文几句(可不填)"
          description="留着方便下次复核。"
          isOptional
          isDisabled={disabled}
          value={excerpt}
          onChange={value => setExcerpt(value)}
          rows={2}
        />
        <TextInput label="备注(可不填)" isOptional isDisabled={disabled} value={note} onChange={value => setNote(value)} />
        {sigError ? <Text color="secondary">{sigError}</Text> : null}
        <HStack gap={2} align="center">
          <Button label={pending ? '正在存…' : '存出处'} blocked={pending} onClick={() => void save()} />
          {saved ? <Text type="supporting" color="secondary">已存好</Text> : null}
        </HStack>
        {error ? <ErrorView error={error} title="出处没存上" /> : null}
      </VStack>
    </Section>
  );
}

function DecisionDialog({
  source,
  decision,
  signature,
  onClose,
  onDone,
}: {
  source: Source;
  decision: 'VERIFY' | 'REJECT';
  signature: string;
  onClose: () => void;
  onDone: () => void;
}) {
  const { actor, mode } = useActor();
  const announce = useAnnounce();
  const [note, setNote] = useState('');
  const [pending, setPending] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const verifying = decision === 'VERIFY';

  const submit = async () => {
    if (pending) return;
    setPending(true);
    setError(null);
    try {
      await postVerification(sourceIdOf(source), {
        ...actorField(mode, signature, actor.role),
        decision,
        ...(note.trim() ? { note: note.trim() } : {}),
      });
      announce(verifying ? '这个来源核过了。' : '这个来源驳掉了。');
      onDone();
    } catch (e) {
      setError(e);
      announce(`没办成:${describeError(e).message}`, true);
    } finally {
      setPending(false);
    }
  };

  const code = errorCode(error);
  return (
    <Dialog isOpen onOpenChange={open => { if (!open) onClose(); }} width={520} purpose="form">
      <VStack gap={3}>
        <Heading level={2}>{verifying ? '核实这个来源?' : '驳回这个来源?'}</Heading>
        <Text weight="semibold">{source.title ?? sourceIdOf(source)}</Text>
        {verifying ? (
          <Text>这是你对史料的判断。服务端会走发布闸门跑一遍全量审计;署名 {signature.trim()} 会进审计记录。AI 没有这个权限。</Text>
        ) : (
          <Text>驳回后,这个来源不能再支撑任何说法。署名 {signature.trim()} 会进审计记录。</Text>
        )}
        <TextArea label="备注(可不填)" isOptional value={note} onChange={value => setNote(value)} rows={3} />
        {error ? (
          <Banner status="error" title={describeError(error).message} description={code} container="card" isDismissable={false} collapsible={false}>
            <VStack gap={1}>
              {code === 'STUDIO_CONFLICT' ? <Text>服务端觉得状态对不上,常见原因是还有出处没填全。</Text> : null}
              {code === 'STUDIO_UNAVAILABLE' ? <Text>读写通道没配好(审核令牌或 Java 地址)。这是部署的事,不是你操作错了。</Text> : null}
              <ErrorDetails details={describeError(error).details} />
            </VStack>
          </Banner>
        ) : null}
        <HStack gap={2}>
          <Button label="返回" blocked={pending} onClick={onClose} />
          <Button
            label={pending ? '正在提交…' : verifying ? '确认核实' : '确认驳回'}
            variant="primary"
            blocked={pending}
            onClick={() => void submit()}
          />
        </HStack>
      </VStack>
    </Dialog>
  );
}

function SourceDetail({ source, onChanged }: { source: Source; onChanged: () => void }) {
  const { actor, mode } = useActor();
  const [signature, setSignature] = useState(actor.actor_id);
  const [dialog, setDialog] = useState<'VERIFY' | 'REJECT' | null>(null);
  const roleReason = sourceDenyReason(actor.role);
  const verify = verifyGate(actor.role, signature, source.citations);
  const reject = rejectGate(actor.role, signature);
  const sigError = signature.trim() === '' ? null : validateSignature(signature);

  return (
    <Section>
      <VStack gap={3}>
        <Heading level={2}>{source.title ?? sourceIdOf(source)}</Heading>
        <MetadataList columns="multi">
          <MetadataListItem label="来源编号">{sourceIdOf(source)}</MetadataListItem>
          <MetadataListItem label="核验状态">{<VerificationMark status={source.verification_status} />}</MetadataListItem>
          <MetadataListItem label="类型 / 可靠度">{source.source_kind ?? '—'} / {source.reliability ?? '—'}</MetadataListItem>
          <MetadataListItem label="作者 / 版本">{source.author ?? '—'} / {source.edition ?? '—'}</MetadataListItem>
          {source.url ? <MetadataListItem label="链接">{source.url}</MetadataListItem> : null}
        </MetadataList>

        {roleReason ? <Banner status="warning" title={roleReason} description="下面的输入已经点不动。" container="card" /> : null}

        <TextInput
          label="署名(核这件事的人)"
          description={
            mode === 'required'
              ? '署名就是你的登录身份,改不了;服务端按令牌写进审计记录。'
              : '会作为审计署名随请求提交。必填,不能长得像 AI 或系统账号。'
          }
          value={signature}
          onChange={value => setSignature(value)}
          isReadOnly={mode === 'required'}
          status={sigError ? { type: 'error', message: sigError } : undefined}
        />

        <Heading level={3}>它撑着哪些说法</Heading>
        {source.citations.length === 0 ? (
          <EmptyView title="没有说法引用这个来源">没有要填的出处。核不核由服务端规则说。</EmptyView>
        ) : (
          source.citations.map(citation => (
            <CitationEditor
              key={citation.claim_id}
              source={source}
              citation={citation}
              signature={signature}
              disabled={roleReason !== null}
              onSaved={onChanged}
            />
          ))
        )}

        <VStack gap={1}>
          <HStack gap={2}>
            <Button
              label="核实这个来源"
              variant="primary"
              blocked={!verify.allowed}
              describedBy={verify.allowed ? undefined : 'verify-reasons'}
              onClick={() => setDialog('VERIFY')}
            />
            <Button
              label="驳回这个来源"
              blocked={!reject.allowed}
              describedBy={reject.allowed ? undefined : 'verify-reasons'}
              onClick={() => setDialog('REJECT')}
            />
          </HStack>
          {!verify.allowed ? (
            <VStack gap={0.5} id="verify-reasons">
              {verify.reasons.map(reason => (
                <Text key={reason} color="secondary">{reason}</Text>
              ))}
            </VStack>
          ) : null}
        </VStack>

        {dialog ? (
          <DecisionDialog
            source={source}
            decision={dialog}
            signature={signature}
            onClose={() => setDialog(null)}
            onDone={() => {
              setDialog(null);
              onChanged();
            }}
          />
        ) : null}
      </VStack>
    </Section>
  );
}

function ChannelNotice() {
  const result = useAsync(signal => getReadiness(signal), []);
  if (result.state.status !== 'ready') return null;
  if (result.state.data.reviewer_token_configured !== false) return null;
  return (
    <Banner status="error" title="审核通道没配好" description="这一页的写入都会失败。这是部署的事。" container="section" />
  );
}

export function SourcesPage() {
  const { query } = useRoute();
  const update = useQueryUpdater();
  const status = query.status ?? 'PENDING';
  const offset = Number(query.offset ?? '0') || 0;
  const selectedId = query.source ?? '';
  const result = useAsync(
    signal => listSources({ verification_status: status || undefined, limit: PAGE_SIZE, offset }, signal),
    [status, offset],
  );

  return (
    <>
      <PageHeader title="出处" lead="人来填出处、核实或驳回来源。这是对史料的判断,只能人做。" />
      <Banner status="info" title="AI 没有这个权限" description="AI 不能填出处,也不能核实或驳回。这里的每一次写入都记你的署名。" container="section" />
      <ChannelNotice />
      <Selector
        label="核验状态"
        width={220}
        value={status}
        options={[
          { value: 'PENDING', label: '待核' },
          { value: 'VERIFIED', label: '已核实' },
          { value: 'REJECTED', label: '已驳回' },
          { value: '', label: '全部' },
        ]}
        onChange={value => update({ status: value ?? '', offset: undefined, source: undefined })}
      />

      <AsyncView
        result={result}
        loadingLabel="正在加载来源…"
        errorTitle="来源列表加载失败"
        empty={page =>
          page.items.length === 0 ? (
            <EmptyView title={status === 'PENDING' ? '没有待核的来源' : '没有符合条件的来源'}>
              {status === 'PENDING' ? '来源都处理完了。换个筛选看看已核实或已驳回的。' : '换个筛选条件试试。'}
            </EmptyView>
          ) : null
        }
      >
        {page => {
          const selected = page.items.find(s => sourceIdOf(s) === selectedId);
          return (
            <Grid columns={{ minWidth: 340 }} gap={5}>
              <VStack gap={2}>
                <Heading level={2}>来源</Heading>
                <List density="compact" hasDividers>
                  {page.items.map(source => {
                    const id = sourceIdOf(source);
                    const missing = source.citations.filter(c => c.locator_state !== 'SET').length;
                    return (
                      <ListItem
                        key={id}
                        label={source.title ?? id}
                        description={<Text type="supporting" color="secondary">撑着 {source.citations.length} 条说法 · {missing} 条出处没填</Text>}
                        startContent={<VerificationMark status={source.verification_status} />}
                        href={`#/sources?${new URLSearchParams({ ...(status !== 'PENDING' ? { status } : {}), source: id }).toString()}`}
                        isSelected={id === selectedId}
                      />
                    );
                  })}
                </List>
                <Pager
                  offset={page.offset}
                  limit={page.limit || PAGE_SIZE}
                  count={page.items.length}
                  hasMore={page.has_more}
                  onChange={next => update({ offset: next === 0 ? undefined : String(next) })}
                />
              </VStack>
              <VStack gap={2}>
                {selected ? (
                  <SourceDetail
                    key={`${sourceIdOf(selected)}:${selected.verification_status}`}
                    source={selected}
                    onChanged={result.refresh}
                  />
                ) : (
                  <EmptyView title="点左边挑一个来源">
                    {selectedId ? `没找到来源 ${selectedId}(可能已处理,或不在当前筛选里)。` : '挑中后,在这边填出处、做核验。'}
                  </EmptyView>
                )}
              </VStack>
            </Grid>
          );
        }}
      </AsyncView>
    </>
  );
}
