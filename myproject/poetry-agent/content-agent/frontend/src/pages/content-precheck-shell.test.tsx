import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { ErrorBoundary } from '../components/error-boundary';
import { render } from '@testing-library/react';
import { ACTOR_STORAGE_KEY } from '../lib/actor';
import { OVERVIEW, PRECHECK, WORKS, apiError, findErrorAlert, mockBff, never, page, renderApp } from '../test/helpers';

const works = { path: '/works', reply: page(WORKS) };

describe('作品内容浏览', () => {
  const overview = { path: '/works/work-chun-wang/overview', reply: OVERVIEW };

  it('loading / error 带重试', async () => {
    mockBff([works, { path: '/works/work-chun-wang/overview', reply: never }]);
    const view = renderApp('#/content');
    expect(await screen.findByRole('progressbar', { name: '正在加载作品内容…' })).toBeInTheDocument();
    view.unmount();

    let n = 0;
    mockBff([works, { path: '/works/work-chun-wang/overview', reply: () => (++n === 1 ? apiError(500, 'X', '失败') : OVERVIEW) }]);
    renderApp('#/content');
    expect(await findErrorAlert()).toHaveTextContent('失败');
    await userEvent.click(screen.getByRole('button', { name: '再试一次' }));
    expect(await screen.findByRole('heading', { name: '诗句与注释' })).toBeInTheDocument();
  });

  it('empty:没有作品', async () => {
    mockBff([{ path: '/works', reply: page([]) }]);
    renderApp('#/content');
    expect(await screen.findByText('还没有作品')).toBeInTheDocument();
  });

  it('PUBLISHED 与 DRAFT 用文字、字形与线型永久区分', async () => {
    mockBff([works, overview]);
    renderApp('#/content');
    await screen.findByRole('heading', { name: '诗句与注释' });
    // Astryx StatusDot carries the words as the accessible name (role="img"), not as a class hook.
    expect(screen.getAllByRole('img', { name: '草稿,还没上线' }).length).toBeGreaterThan(0);
    const published = screen.getAllByRole('img', { name: '已发布' });
    expect(published.length).toBeGreaterThan(0);
  });

  it('演绎带“演绎”前缀,未考写“不可考/待核”,无出处的史实标“出处待核”', async () => {
    mockBff([works, overview]);
    renderApp('#/content');
    await screen.findByRole('heading', { name: '四层背景' });
    // 两条演绎条目各带前缀,数量不作断言重点,重点是有这个前缀。
    expect(screen.getAllByText('演绎:').length).toBeGreaterThan(0);
    expect(screen.getAllByText(/不可考\/待核/).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/出处还没核实/).length).toBeGreaterThan(0);
  });

  it('背景显示与诗句的关联,没有绑定时明说', async () => {
    mockBff([works, overview]);
    renderApp('#/content');
    expect(await screen.findByText('挂在第 1 句上')).toBeInTheDocument();
    expect(screen.getByText('这条背景还没挂到任何一句诗')).toBeInTheDocument();
  });
});

describe('发布前检查', () => {
  const precheck = { path: '/works/work-chun-wang/precheck', reply: PRECHECK };

  it('loading / empty / error', async () => {
    mockBff([works, { path: '/works/work-chun-wang/precheck', reply: never }]);
    const view = renderApp('#/precheck');
    expect(await screen.findByRole('progressbar', { name: '正在评估规则…' })).toBeInTheDocument();
    view.unmount();

    mockBff([works, { path: '/works/work-chun-wang/precheck', reply: { ...PRECHECK, rules: [] } }]);
    const second = renderApp('#/precheck');
    expect(await screen.findByText('没有规则结果')).toBeInTheDocument();
    second.unmount();

    mockBff([works, { path: '/works/work-chun-wang/precheck', reply: apiError(500, 'X', '评估失败') }]);
    renderApp('#/precheck');
    expect(await findErrorAlert()).toHaveTextContent('评估失败');
    expect(screen.getByRole('button', { name: '再试一次' })).toBeInTheDocument();
  });

  it('列出规则的 DATA/BUNDLE 与 PASS/FAIL/NOT_EVALUATED,details 可展开收起', async () => {
    mockBff([works, precheck]);
    renderApp('#/precheck');
    const table = await screen.findByRole('table', { name: /发布前检查规则/ });
    expect(within(table).getByText('BUNDLE')).toBeInTheDocument();
    // 状态词改用编辑的话:没评估 / 不过。
    expect(within(table).getByRole('img', { name: '没评估' })).toBeInTheDocument();
    expect(within(table).getByRole('img', { name: '不过' })).toBeInTheDocument();
    // Collapsible 默认展开:详情本来就在;收起再展开一次,验证开合仍然可用。
    // 两行都有「1 条」的开关,先经由详情文本定位它所在的行。
    // Astryx Collapsible 收起时不摘除内容节点,只切换 aria-expanded(可见性靠样式,jsdom 不套用)。
    const details = within(table).getByText('entity x 是 DRAFT');
    const row = details.closest('tr')!;
    await userEvent.click(within(row).getByRole('button', { name: /1 条/, expanded: true }));
    expect(within(row).getByRole('button', { name: /1 条/, expanded: false })).toBeInTheDocument();
    await userEvent.click(within(row).getByRole('button', { name: /1 条/, expanded: false }));
    expect(within(row).getByRole('button', { name: /1 条/, expanded: true })).toBeInTheDocument();
    expect(within(row).getByText('entity x 是 DRAFT')).toBeInTheDocument();
  });

  it('没有任何“发布”按钮,只有“不等于已发布”的说明', async () => {
    mockBff([works, { path: '/works/work-chun-wang/precheck', reply: { ...PRECHECK, verdict: 'READY_FOR_HUMAN_PUBLISH' } }]);
    renderApp('#/precheck');
    await screen.findByRole('heading', { name: '总判定' });
    const main = screen.getByRole('main');
    expect(within(main).queryByRole('button', { name: /发布|publish/i })).not.toBeInTheDocument();
    expect(within(main).queryByRole('link', { name: /发布|publish/i })).not.toBeInTheDocument();
    expect(within(main).getByText(/READY_FOR_HUMAN_PUBLISH 不等于已发布/)).toBeInTheDocument();
    expect(within(main).getByRole('note')).toHaveTextContent('没有、也不会有发布入口');
  });
});

describe('外壳', () => {
  it('侧导航有 7 个入口,当前页带 aria-current', async () => {
    mockBff([works, { path: '/tasks', reply: page([]) }]);
    renderApp('#/workbench');
    const nav = await screen.findByRole('navigation', { name: 'Side navigation' });
    // 导航含品牌标题链接(诗词时空)+ 7 个页面入口。
    expect(within(nav).getAllByRole('link')).toHaveLength(8);
    expect(within(nav).getByRole('link', { name: '工作台' })).toHaveAttribute('aria-current', 'page');
  });

  it('语义地标:banner / main,并有跳到主要内容的链接', async () => {
    mockBff([works, { path: '/tasks', reply: page([]) }]);
    renderApp('#/workbench');
    // findAll*: the shell renders a page-level banner and the app chrome also exposes one; the property
    // under test is that both landmarks exist at all, not that exactly one does.
    expect((await screen.findAllByRole('banner')).length).toBeGreaterThan(0);
    expect(screen.getAllByRole('main').length).toBeGreaterThan(0);
    // Astryx AppShell 不再输出 contentinfo 地标;页脚承载的状态说明仍在。
    expect(screen.getByText(/AI 只会起草草稿,发布权在人手上。/)).toBeInTheDocument();
    expect(screen.getAllByRole('link', { name: 'Skip to content' }).length).toBeGreaterThan(0);
  });

  it('未知路径显示 404 页', async () => {
    mockBff([]);
    renderApp('#/no-such-page');
    expect(await screen.findByRole('heading', { name: /页面不存在 \(404\)/ })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: '回到工作台' })).toHaveAttribute('href', '#/workbench');
  });

  it('actor 选择器:写明占位身份,保存到 localStorage,Esc 可关闭', async () => {
    mockBff([works, { path: '/tasks', reply: page([]) }]);
    renderApp('#/workbench');
    const button = await screen.findByRole('button', { name: '切换身份' });
    await userEvent.click(button);
    const dialog = await screen.findByRole('dialog');
    expect(dialog).toHaveTextContent('现在是离线演示模式,没接登录');
    await userEvent.keyboard('{Escape}');
    await waitFor(() => expect(screen.queryByRole('dialog')).not.toBeInTheDocument());
    // Astryx Dialog closes by cancelling the native <dialog>; focus goes back to the opener.
    expect(button).toHaveFocus();

    await userEvent.click(button);
    const id = await screen.findByLabelText('署名(审计里记的名字)');
    await userEvent.clear(id);
    await userEvent.type(id, 'wang-shi');
    await userEvent.click(screen.getByRole('radio', { name: /史料审核/ }));
    await userEvent.click(screen.getByRole('button', { name: '保存身份' }));
    expect(JSON.parse(window.localStorage.getItem(ACTOR_STORAGE_KEY) ?? '{}')).toEqual({ actor_id: 'wang-shi', role: 'HISTORICAL_REVIEWER' });
    await waitFor(() => expect(screen.getByTestId('announcer-polite')).toHaveTextContent('现在的身份:wang-shi,史料审核人'));
  });

  it('全局错误边界:渲染异常不白屏,给出重试', async () => {
    function Boom(): never {
      throw new Error('渲染炸了');
    }
    render(
      <ErrorBoundary>
        <Boom />
      </ErrorBoundary>,
    );
    expect(await findErrorAlert()).toHaveTextContent('渲染炸了');
    expect(screen.getByRole('button', { name: '重试' })).toBeInTheDocument();
  });
});
