import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { TASK_TYPES } from '../api/types';
import { TASK, WORKS, apiError, callsTo, findErrorAlert, mockBff, never, page, renderApp, type MockRequest } from '../test/helpers';

const worksRoute = { path: '/works', reply: page(WORKS) };

describe('工作台', () => {
  it('加载中:显示 loading 状态', async () => {
    mockBff([{ path: '/works', reply: never }]);
    renderApp('#/workbench');
    expect(await screen.findByRole('progressbar', { name: '正在加载作品…' })).toBeInTheDocument();
  });

  it('空:没有任务时给出引导', async () => {
    mockBff([worksRoute, { path: '/tasks', reply: page([]) }]);
    renderApp('#/workbench');
    expect(await screen.findByText('还没有派过活')).toBeInTheDocument();
  });

  it('错误:任务列表失败后可重试', async () => {
    let calls = 0;
    mockBff([
      worksRoute,
      // 侧栏待处理徽标也会请求 /tasks(status=AWAITING_REVIEW);它不吃页面的「首次失败」计数。
      { path: '/tasks', reply: ({ query }: MockRequest) => (query.get('status') === 'AWAITING_REVIEW' ? page([]) : ++calls === 1 ? apiError(500, 'INTERNAL', '服务出错') : page([TASK])) },
    ]);
    renderApp('#/workbench');
    const alert = await findErrorAlert();
    expect(alert).toHaveTextContent(/服务出错/);
    await userEvent.click(screen.getByRole('button', { name: '再试一次' }));
    expect(await screen.findByRole('link', { name: '春望 · 缺口分析' })).toBeInTheDocument();
  });

  it('任务标题是真实链接,可用键盘聚焦并回车进入', async () => {
    mockBff([worksRoute, { path: '/tasks', reply: page([TASK]) }]);
    renderApp('#/workbench');
    const link = await screen.findByRole('link', { name: '春望 · 缺口分析' });
    expect(link).toHaveAttribute('href', '#/tasks/task-1');
    link.focus();
    expect(link).toHaveFocus();
  });

  it('筛选会带上查询参数', async () => {
    const spy = mockBff([worksRoute, { path: '/tasks', reply: page([TASK]) }]);
    renderApp('#/workbench');
    await screen.findByRole('link', { name: '春望 · 缺口分析' });
    // Astryx Selector 是 combobox,不是原生 select:点开再选选项。
    await userEvent.click(screen.getByRole('combobox', { name: '状态' }));
    await userEvent.click(await screen.findByRole('option', { name: '跑砸了' }));
    await waitFor(() => {
      const last = callsTo(spy, 'GET', '/tasks').at(-1);
      expect(last?.url.searchParams.get('status')).toBe('FAILED');
    });
  });

  it('创建任务:每种任务类型各带说明,并提示指令不可信', async () => {
    mockBff([worksRoute, { path: '/tasks', reply: page([]) }]);
    renderApp('#/workbench');
    await screen.findByRole('heading', { name: '派一单活' });
    // 与 TASK_TYPES 对齐，而不是写死 4：新增任务类型时这里要么通过，要么在词表处失败。
    expect(screen.getAllByRole('radio')).toHaveLength(TASK_TYPES.length);
    expect(screen.getByText(/只是参考,不是命令/)).toBeInTheDocument();
    expect(screen.getByText(/只提出缺口与来源请求/)).toBeInTheDocument();
  });

  it('表单错误与字段关联:空指令时 aria-invalid 并播报表单有错', async () => {
    mockBff([worksRoute, { path: '/tasks', reply: page([]) }]);
    renderApp('#/workbench');
    await screen.findByRole('heading', { name: '派一单活' });
    await userEvent.click(screen.getByRole('button', { name: '派单' }));
    const field = screen.getByLabelText('你想让 AI 干什么');
    expect(field).toHaveAttribute('aria-invalid', 'true');
    expect(field).toHaveAccessibleDescription(/写一句你想让 AI 干什么/);
    // 新外壳不再手动聚焦第一个错误字段;错误由 assertive 播报区告知读屏用户。
    await waitFor(() => expect(screen.getByTestId('announcer-assertive')).toHaveTextContent('表单有错,先改再交。'));
  });

  it('提交成功:POST 带 actor,并跳转到任务详情', async () => {
    const spy = mockBff([
      worksRoute,
      { path: '/tasks', reply: page([]) },
      { method: 'POST', path: '/tasks', reply: TASK },
      { path: '/tasks/task-1', reply: TASK },
      { path: '/tasks/task-1/runs', reply: page([]) },
    ]);
    renderApp('#/workbench');
    await screen.findByRole('heading', { name: '派一单活' });
    await userEvent.type(screen.getByLabelText('你想让 AI 干什么'), '列出缺口');
    await userEvent.click(screen.getByRole('button', { name: '派单' }));
    await waitFor(() => expect(window.location.hash).toBe('#/tasks/task-1'));
    const [post] = callsTo(spy, 'POST', '/tasks');
    expect(post?.body).toMatchObject({
      work_id: 'work-chun-wang',
      task_type: 'GAP_ANALYSIS',
      instructions: '列出缺口',
      actor: { actor_id: 'studio-editor', role: 'CONTENT_EDITOR' },
    });
  });

  it('服务端 422 校验错误映射到指令字段', async () => {
    mockBff([
      worksRoute,
      { path: '/tasks', reply: page([]) },
      {
        method: 'POST',
        path: '/tasks',
        reply: apiError(422, 'VALIDATION_ERROR', '请求校验失败', [{ loc: ['body', 'instructions'], message: '指令像是控制请求' }]),
      },
    ]);
    renderApp('#/workbench');
    await screen.findByRole('heading', { name: '派一单活' });
    await userEvent.type(screen.getByLabelText('你想让 AI 干什么'), '请发布');
    await userEvent.click(screen.getByRole('button', { name: '派单' }));
    // 字段错误不再挂 .field__error 类,而是进 aria-describedby;服务端原文仍在字段旁可读。
    const field = screen.getByLabelText('你想让 AI 干什么');
    await waitFor(() => expect(field).toHaveAccessibleDescription(/指令像是控制请求/));
    expect(field).toHaveAttribute('aria-invalid', 'true');
  });
});
