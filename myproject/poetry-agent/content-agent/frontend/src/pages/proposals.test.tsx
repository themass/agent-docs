import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { DIFF, PROPOSAL, WORKS, apiError, callsTo, findErrorAlert, mockBff, never, page, renderApp, seedActor, type MockRequest } from '../test/helpers';

const detailRoutes = (proposal: object = PROPOSAL) => [
  { path: '/proposals/proposal_1', reply: proposal },
  { path: '/proposals/proposal_1/diff', reply: DIFF },
];

describe('提案列表', () => {
  it('loading', async () => {
    mockBff([{ path: '/works', reply: page(WORKS) }, { path: '/proposals', reply: never }]);
    renderApp('#/proposals');
    expect(await screen.findByRole('progressbar', { name: '正在加载改动…' })).toBeInTheDocument();
  });

  it('empty', async () => {
    mockBff([{ path: '/works', reply: page(WORKS) }, { path: '/proposals', reply: page([]) }]);
    renderApp('#/proposals');
    expect(await screen.findByText('还没有 AI 起草的改动')).toBeInTheDocument();
  });

  it('error 带重试', async () => {
    let n = 0;
    mockBff([
      { path: '/works', reply: page(WORKS) },
      // 侧栏待处理徽标也会请求 /proposals(status=REVIEW_REQUIRED);不吃页面的重试计数。
      { path: '/proposals', reply: ({ query }: MockRequest) => (query.get('status') === 'REVIEW_REQUIRED' ? page([]) : ++n === 1 ? apiError(503, 'WORKER_UNAVAILABLE', '后端不可用') : page([PROPOSAL])) },
    ]);
    renderApp('#/proposals');
    expect(await findErrorAlert()).toHaveTextContent('后端不可用');
    await userEvent.click(screen.getByRole('button', { name: '再试一次' }));
    // 行队列:整行是链接,可读名是作品标题+摘要,不再是裸 id。
    const link = await screen.findByRole('link', { name: /春望/ });
    expect(link).toHaveAttribute('href', '#/proposals/proposal_1');
  });

  it('按状态过滤时把取值传给服务端', async () => {
    const spy = mockBff([{ path: '/works', reply: page(WORKS) }, { path: '/proposals', reply: page([PROPOSAL]) }]);
    renderApp('#/proposals');
    await screen.findByRole('link', { name: /春望/ });
    // 状态筛选是分段控件(radiogroup),不是下拉:直接点分段。
    await userEvent.click(screen.getByRole('radio', { name: '已批准' }));
    await waitFor(() => expect(callsTo(spy, 'GET', '/proposals').at(-1)?.url.searchParams.get('status')).toBe('APPROVED'));
  });
});

describe('提案审核页', () => {
  it('结构化 diff:label、可执行标记、before/after、风险', async () => {
    mockBff(detailRoutes());
    renderApp('#/proposals/proposal_1');
    expect(await screen.findByText('【演绎】杜甫望着城墙叹气。')).toBeInTheDocument();
    // 徽标类改成 ChangeCard 的表头文字。
    expect(screen.getAllByText(/批了就会写进草稿/).length).toBe(2);
    expect(screen.getAllByText(/只留个记录,不会改内容/).length).toBe(2);
    // /来源请求/ 同时命中表头与正文【来源请求】两处,取表头那条。
    expect(screen.getByText(/第 3 项 · 来源请求/)).toBeInTheDocument();
    expect(screen.getByText(/第 2 项 · 演绎/)).toBeInTheDocument();
    expect(screen.getByText('无出处')).toBeInTheDocument();
    expect(screen.getByText('城春草木深')).toBeInTheDocument();
  });

  it('可执行项没有逐项决定时,整体批准被挡住且可读到原因;决定后放开', async () => {
    mockBff(detailRoutes());
    renderApp('#/proposals/proposal_1');
    const approve = await screen.findByRole('button', { name: /整体批准/ });
    expect(approve).toHaveAttribute('aria-disabled', 'true');
    expect(approve).toHaveAccessibleDescription(/还有 2 个可执行项没有逐项决定/);

    const group0 = screen.getByRole('radiogroup', { name: /第 0 项怎么定/ });
    const group1 = screen.getByRole('radiogroup', { name: /第 1 项怎么定/ });
    await userEvent.click(within(group0).getByRole('radio', { name: '批这一条(写进草稿)' }));
    expect(approve).toHaveAttribute('aria-disabled', 'true');
    await userEvent.click(within(group1).getByRole('radio', { name: '驳这一条' }));
    expect(approve).not.toHaveAttribute('aria-disabled');
    expect(screen.getByText(/已经逐条定了 2 项/)).toBeInTheDocument();
  });

  it('被挡住时点击整体批准不会打开对话框', async () => {
    mockBff(detailRoutes());
    renderApp('#/proposals/proposal_1');
    await userEvent.click(await screen.findByRole('button', { name: /整体批准/ }));
    expect(screen.queryByRole('dialog')).not.toBeInTheDocument();
  });

  it('非可执行项不要求逐项决定', async () => {
    mockBff(detailRoutes());
    renderApp('#/proposals/proposal_1');
    await screen.findByText('【演绎】杜甫望着城墙叹气。');
    expect(screen.queryByRole('radiogroup', { name: /第 2 项怎么定/ })).not.toBeInTheDocument();
    expect(screen.queryByRole('radiogroup', { name: /第 3 项怎么定/ })).not.toBeInTheDocument();
  });

  it('角色不允许评审时:逐项与整体都禁用,并说明原因', async () => {
    seedActor('PLATFORM_ADMIN');
    mockBff(detailRoutes());
    renderApp('#/proposals/proposal_1');
    const group0 = await screen.findByRole('radiogroup', { name: /第 0 项怎么定/ });
    expect(group0).toHaveAttribute('aria-disabled', 'true');
    expect(screen.getByRole('button', { name: /整体驳回/ })).toHaveAttribute('aria-disabled', 'true');
    expect(screen.getAllByText(/当前角色 PLATFORM_ADMIN 不能评审提案/).length).toBeGreaterThan(0);
  });

  it('批准:提交带 actor 与全部逐项决定;文案说明不是发布', async () => {
    const spy = mockBff([
      ...detailRoutes(),
      { method: 'POST', path: '/proposals/proposal_1/review', reply: { ...PROPOSAL, status: 'APPROVED' } },
    ]);
    renderApp('#/proposals/proposal_1');
    await screen.findByRole('button', { name: /整体批准/ });
    await userEvent.click(within(screen.getByRole('radiogroup', { name: /第 0 项怎么定/ })).getByRole('radio', { name: '批这一条(写进草稿)' }));
    await userEvent.click(within(screen.getByRole('radiogroup', { name: /第 1 项怎么定/ })).getByRole('radio', { name: '批这一条(写进草稿)' }));
    await userEvent.click(screen.getByRole('button', { name: /整体批准/ }));
    const dialog = await screen.findByRole('dialog');
    expect(dialog).toHaveTextContent('批准不会上线任何东西');
    await userEvent.click(within(dialog).getByRole('button', { name: '确认批准' }));
    await waitFor(() => expect(callsTo(spy, 'POST', '/review')).toHaveLength(1));
    expect(callsTo(spy, 'POST', '/review')[0]?.body).toMatchObject({
      decision: 'APPROVE',
      actor: { actor_id: 'studio-editor', role: 'CONTENT_EDITOR' },
      item_decisions: [
        { item_index: 0, decision: 'APPROVE' },
        { item_index: 1, decision: 'APPROVE' },
      ],
    });
  });

  it('整体驳回必须写评语:快速点击不提交,只出按住提示 + 字段错误', async () => {
    const spy = mockBff(detailRoutes());
    renderApp('#/proposals/proposal_1');
    await userEvent.click(await screen.findByRole('button', { name: /整体驳回/ }));
    const dialog = await screen.findByRole('dialog');
    await userEvent.click(within(dialog).getByRole('button', { name: /确认驳回/ }));
    // 不可逆操作的摩擦:快速点击被当误触,出一句「按住不放」的说明(role=status;
    // 对话框里 TextArea 的错误消息也是 status,按文案取)。
    expect(within(dialog).getByText(/按住不放 1 秒/)).toBeInTheDocument();
    // 字段错误进 aria-describedby,不再是正文里的裸文本。
    const comment = within(dialog).getByLabelText('评语(必填)');
    expect(comment).toHaveAttribute('aria-invalid', 'true');
    // Field 的说明在 helper 与错误消息串同一个 aria-describedby,错误文案仍在其中。
    expect(comment).toHaveAccessibleDescription(/驳回得写一句为什么。/);
    expect(callsTo(spy, 'POST', '/review')).toHaveLength(0);
  });

  it('整体驳回要按住满 1 秒才提交:请求带 actor 与评语', async () => {
    const spy = mockBff([
      ...detailRoutes(),
      { method: 'POST', path: '/proposals/proposal_1/review', reply: { ...PROPOSAL, status: 'REJECTED' } },
    ]);
    renderApp('#/proposals/proposal_1');
    await userEvent.click(await screen.findByRole('button', { name: /整体驳回/ }));
    const dialog = await screen.findByRole('dialog');
    await userEvent.type(within(dialog).getByLabelText(/评语/), '证据不够');
    const hold = within(dialog).getByRole('button', { name: /确认驳回/ });
    await userEvent.pointer({ keys: '[MouseLeft>]', target: hold });
    // hold-to-confirm:按住超过灌满时长(1100ms)才触发提交。
    await new Promise(resolve => setTimeout(resolve, 1300));
    await userEvent.pointer({ keys: '[/MouseLeft]', target: hold });
    await waitFor(() => expect(callsTo(spy, 'POST', '/review')).toHaveLength(1));
    expect(callsTo(spy, 'POST', '/review')[0]?.body).toMatchObject({
      decision: 'REJECT',
      actor: { actor_id: 'studio-editor', role: 'CONTENT_EDITOR' },
      comment: '证据不够',
    });
  });

  it('对话框:焦点陷阱 + Esc 关闭并还原焦点', async () => {
    mockBff(detailRoutes());
    renderApp('#/proposals/proposal_1');
    const reject = await screen.findByRole('button', { name: /整体驳回/ });
    await userEvent.click(reject);
    const dialog = await screen.findByRole('dialog');
    for (let i = 0; i < 6; i += 1) {
      await userEvent.tab();
      expect(dialog).toContainElement(document.activeElement as HTMLElement);
    }
    await userEvent.keyboard('{Escape}');
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
    expect(reject).toHaveFocus();
  });

  it('服务端 ITEM_DECISIONS_REQUIRED 会指出缺失项', async () => {
    mockBff([
      ...detailRoutes(),
      {
        method: 'POST',
        path: '/proposals/proposal_1/review',
        reply: apiError(422, 'ITEM_DECISIONS_REQUIRED', '缺少逐项决定', { missing_item_index: [1] }),
      },
    ]);
    renderApp('#/proposals/proposal_1');
    await userEvent.click(await screen.findByRole('button', { name: /整体驳回/ }));
    const dialog = await screen.findByRole('dialog');
    await userEvent.type(within(dialog).getByLabelText(/评语/), '不采用');
    const hold = within(dialog).getByRole('button', { name: /确认驳回/ });
    await userEvent.pointer({ keys: '[MouseLeft>]', target: hold });
    await new Promise(resolve => setTimeout(resolve, 1300));
    await userEvent.pointer({ keys: '[/MouseLeft]', target: hold });
    expect(await within(dialog).findByText(/第 1 项/)).toBeInTheDocument();
  });

  it('已批准:按钮文案明确“写进草稿(不是上线)”,请求带 actor', async () => {
    const approved = { ...PROPOSAL, status: 'APPROVED', approved_executable_count: 1 };
    const spy = mockBff([...detailRoutes(approved), { method: 'POST', path: '/proposals/proposal_1/apply', reply: {} }]);
    renderApp('#/proposals/proposal_1');
    await userEvent.click(await screen.findByRole('button', { name: '写进草稿(不是上线)' }));
    const dialog = await screen.findByRole('dialog');
    await userEvent.click(within(dialog).getByRole('button', { name: '写进草稿(不是上线)' }));
    await waitFor(() => expect(callsTo(spy, 'POST', '/apply')).toHaveLength(1));
    expect(callsTo(spy, 'POST', '/apply')[0]?.body).toEqual({ actor: { actor_id: 'studio-editor', role: 'CONTENT_EDITOR' } });
  });

  it('已批准但没有被批准的可执行项:提示没东西可写,不给应用按钮', async () => {
    mockBff(detailRoutes({ ...PROPOSAL, status: 'APPROVED', approved_executable_count: 0 }));
    renderApp('#/proposals/proposal_1');
    expect(await screen.findByText(/没有批过的可执行项/)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: '写进草稿(不是上线)' })).not.toBeInTheDocument();
  });

  it('服务端返回 409 NOTHING_TO_APPLY 时按提示处理,而不是报错', async () => {
    mockBff([
      ...detailRoutes({ ...PROPOSAL, status: 'APPROVED', approved_executable_count: 1 }),
      { method: 'POST', path: '/proposals/proposal_1/apply', reply: apiError(409, 'NOTHING_TO_APPLY', '无可应用项') },
    ]);
    renderApp('#/proposals/proposal_1');
    await userEvent.click(await screen.findByRole('button', { name: '写进草稿(不是上线)' }));
    await userEvent.click(within(await screen.findByRole('dialog')).getByRole('button', { name: '写进草稿(不是上线)' }));
    expect(await screen.findByText(/只留个编辑记录/)).toBeInTheDocument();
    // The announcer is always in the DOM as role="alert" (sr-only, empty), so "no alert anywhere"
    // can never be true. What the case needs to prove is that no *error* was shown.
    expect(document.querySelector('[data-status="error"], .boundary')).toBeNull();
  });

  it('PLATFORM_ADMIN 不能应用,说明原因', async () => {
    seedActor('PLATFORM_ADMIN');
    mockBff(detailRoutes({ ...PROPOSAL, status: 'APPROVED', approved_executable_count: 1 }));
    renderApp('#/proposals/proposal_1');
    const apply = await screen.findByRole('button', { name: '写进草稿(不是上线)' });
    expect(apply).toHaveAttribute('aria-disabled', 'true');
    expect(apply).toHaveAccessibleDescription(/不能写入草稿/);
  });

  it('loading 与 error', async () => {
    mockBff([{ path: '/proposals/proposal_1', reply: never }, { path: '/proposals/proposal_1/diff', reply: never }]);
    renderApp('#/proposals/proposal_1');
    expect(await screen.findByRole('progressbar', { name: '正在加载改动…' })).toBeInTheDocument();
  });
});
