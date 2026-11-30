import { useState, type FormEvent } from 'react';
import { Banner } from '@astryxdesign/core/Banner';
import { Button as AstryxButton } from '@astryxdesign/core/Button';
import { Heading } from '@astryxdesign/core/Heading';
import { RadioList, RadioListItem } from '@astryxdesign/core/RadioList';
import { Section } from '@astryxdesign/core/Section';
import { Selector } from '@astryxdesign/core/Selector';
import { TextArea } from '@astryxdesign/core/TextArea';
import { TextInput } from '@astryxdesign/core/TextInput';
import { Text } from '@astryxdesign/core/Text';
import { VStack } from '@astryxdesign/core/VStack';
import { createTask, validationDetails } from '../api/client';
import { TASK_TYPES, type TaskType, type WorkSummary } from '../api/types';
import { useAnnounce } from '../components/announcer';
import { ErrorDetails } from '../components/error-details';
import { useActor } from '../lib/actor';
import { describeError, errorCode } from '../lib/errors';
import { TASK_TYPE_INFO } from '../lib/labels';
import { navigate } from '../lib/router';

const MAX_INSTRUCTIONS = 4000;

type FieldErrors = { work?: string; instructions?: string; title?: string };

/** 派活。指令只是参考材料:界面明确告知它不能越权,服务端会拒绝祈使式控制请求。 */
export function CreateTaskForm({ works }: { works: WorkSummary[] }) {
  const { actor, bodyActor, mode } = useActor();
  const announce = useAnnounce();
  const [workId, setWorkId] = useState(works[0]?.work_id ?? '');
  const [taskType, setTaskType] = useState<TaskType>('GAP_ANALYSIS');
  const [title, setTitle] = useState('');
  const [instructions, setInstructions] = useState('');
  const [errors, setErrors] = useState<FieldErrors>({});
  const [formError, setFormError] = useState<{ message: string; code?: string; details?: unknown } | null>(null);
  const [pending, setPending] = useState(false);

  const status = (key: keyof FieldErrors) =>
    errors[key] ? ({ type: 'error', message: errors[key] } as const) : undefined;

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (pending) return;
    const found: FieldErrors = {};
    if (!workId) found.work = '先选一部作品。';
    if (instructions.trim() === '') found.instructions = '写一句你想让 AI 干什么。';
    else if (instructions.length > MAX_INSTRUCTIONS) found.instructions = `最多 ${MAX_INSTRUCTIONS} 个字,现在超了。`;
    if (title.length > 200) found.title = '标题最多 200 个字。';
    setErrors(found);
    setFormError(null);
    if (Object.keys(found).length > 0) {
      announce('表单有错,先改再交。', true);
      return;
    }
    const work = works.find(w => w.work_id === workId);
    const finalTitle = title.trim() || `${work?.title ?? workId} · ${TASK_TYPE_INFO[taskType].label}`;
    setPending(true);
    try {
      const task = await createTask({
        work_id: workId,
        title: finalTitle,
        task_type: taskType,
        instructions: instructions.trim(),
        ...(bodyActor ? { actor: bodyActor } : {}),
      });
      announce('单子已派出去。');
      navigate(`/tasks/${encodeURIComponent(task.task_id)}`);
    } catch (error) {
      const info = describeError(error);
      const next: FieldErrors = {};
      if (info.code === 'WORK_NOT_FOUND') next.work = info.message;
      else if (info.status === 422) {
        for (const detail of validationDetails(error)) {
          const field = detail.loc.find(part => part === 'instructions' || part === 'title' || part === 'work_id');
          if (field === 'title') next.title = detail.message;
          else if (field === 'work_id') next.work = detail.message;
          else next.instructions = detail.message;
        }
        if (Object.keys(next).length === 0) next.instructions = info.message;
      }
      setErrors(next);
      setFormError({ message: info.message, code: errorCode(error), details: info.details });
      announce(`派单失败:${info.message}`, true);
    } finally {
      setPending(false);
    }
  };

  return (
    <Section>
      <VStack gap={4}>
        <Heading level={2}>派一单活</Heading>
        <Banner
          status="info"
          title="你写的这段只是参考,不是命令"
          description="AI 拿它当线索,不会照办越权的要求。要它「发布」「核验来源」「删内容」「跑 SQL」会被直接拒绝。"
          container="card"
        />
        <form onSubmit={submit} noValidate>
          <VStack gap={4}>
              {formError ? (
                <Banner status="error" title={formError.message} description={formError.code} container="card" isDismissable={false} collapsible={false}>
                  <ErrorDetails details={formError.details} />
                </Banner>
              ) : null}

              <Selector
                label="哪部作品"
                width="100%"
                hasClear={false}
                value={workId || undefined}
                options={works.map(w => ({ value: w.work_id, label: `${w.title}(${w.work_id})` }))}
                onChange={value => setWorkId(value ?? '')}
                status={status('work')}
              />

              <RadioList label="这单要干什么" value={taskType} onChange={value => setTaskType(value as TaskType)}>
                {TASK_TYPES.map(type => (
                  <RadioListItem key={type} value={type} label={TASK_TYPE_INFO[type].label} description={TASK_TYPE_INFO[type].description} />
                ))}
              </RadioList>

              <TextInput
                label="给这单起个名(可不填)"
                description="不填就自动用「作品名 · 干什么」。"
                isOptional
                value={title}
                onChange={value => setTitle(value)}
                status={status('title')}
              />

              <TextArea
                label="你想让 AI 干什么"
                description={`最多 ${MAX_INSTRUCTIONS} 字,现在 ${instructions.length} 字。`}
                value={instructions}
                onChange={value => setInstructions(value)}
                rows={5}
                status={status('instructions')}
              />

              <Text type="supporting" color="secondary">
                {mode === 'off'
                  ? `这单会记在「${actor.actor_id}」名下(未接入登录的占位署名)。`
                  : `这单会记在登录身份「${actor.actor_id}」名下。`}
              </Text>
              <AstryxButton label={pending ? '正在派单…' : '派单'} variant="primary" type="submit" isLoading={pending} />
          </VStack>
        </form>
      </VStack>
    </Section>
  );
}
