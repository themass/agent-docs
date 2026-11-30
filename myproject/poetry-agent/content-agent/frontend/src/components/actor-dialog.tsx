import { useState, type FormEvent } from 'react';
import { ROLES, type Role } from '../api/types';
import { useActor } from '../lib/actor';
import { ROLE_LABEL } from '../lib/labels';
import { PERMISSION_MATRIX } from '../lib/permissions';
import { looksLikeAgent } from '../lib/validation';
import { useAnnounce } from './announcer';
import { Banner } from '@astryxdesign/core/Banner';
import { Button } from '@astryxdesign/core/Button';
import { Dialog } from '@astryxdesign/core/Dialog';
import { Heading } from '@astryxdesign/core/Heading';
import { RadioList, RadioListItem } from '@astryxdesign/core/RadioList';
import { Table } from '@astryxdesign/core/Table';
import { TextInput } from '@astryxdesign/core/TextInput';
import { HStack } from '@astryxdesign/core/HStack';
import { VStack } from '@astryxdesign/core/VStack';

export function ActorDialog({ onClose }: { onClose: () => void }) {
  const { actor, setActor } = useActor();
  const announce = useAnnounce();
  const [id, setId] = useState(actor.actor_id);
  const [role, setRole] = useState<Role>(actor.role);
  const [error, setError] = useState<string | null>(null);

  const save = () => {
    if (id.trim() === '') {
      setError('署名不能为空。');
      return;
    }
    setActor({ actor_id: id, role });
    announce(`现在的身份:${id.trim()},${ROLE_LABEL[role]}`);
    onClose();
  };
  const submit = (event: FormEvent) => {
    event.preventDefault();
    save();
  };

  const warn = looksLikeAgent(id) && id.trim() !== '';

  return (
    <Dialog isOpen onOpenChange={open => { if (!open) onClose(); }} width={560} purpose="form">
      <VStack gap={3}>
        <Heading level={2}>当前身份(占位)</Heading>
        <Banner
          status="warning"
          title="现在是离线演示模式,没接登录"
          description="id 与角色由这里自行填写,存在浏览器里,随请求提交。服务端只校验角色白名单,证明不了你是谁。启用登录后这个选择器会被登录替换。"
          container="card"
        />
        <form onSubmit={submit} noValidate>
          <VStack gap={3}>
            <TextInput
              label="署名(审计里记的名字)"
              description={
                warn
                  ? '提示:这个 id 带 agent/bot/ai 之类的字样,评审与核验时会被服务端拒绝。'
                  : '用于评审与审计的署名,2–100 个字符。'
              }
              value={id}
              onChange={value => {
                setId(value);
                setError(null);
              }}
              status={error ? { type: 'error', message: error } : undefined}
            />
            <RadioList label="角色" value={role} onChange={value => setRole(value as Role)}>
              {ROLES.map(r => (
                <RadioListItem key={r} value={r} label={ROLE_LABEL[r]} description={r} />
              ))}
            </RadioList>
            <HStack gap={2}>
              <Button label="取消" variant="ghost" onClick={onClose} />
              <Button label="保存身份" variant="primary" type="submit" />
            </HStack>
          </VStack>
        </form>
        <Table
          idKey="action"
          density="compact"
          aria-label="各角色能做什么(以服务端为准)"
          data={PERMISSION_MATRIX.map(row => ({ key: row.action, action: row.action, roles: row.roles }))}
          columns={[
            { key: 'action', header: '动作' },
            ...ROLES.map(r => ({
              key: r.toLowerCase(),
              header: ROLE_LABEL[r],
              renderCell: (row: { roles: readonly Role[] }) => (row.roles.includes(r) ? '可以' : '不可'),
            })),
          ]}
        />
      </VStack>
    </Dialog>
  );
}
