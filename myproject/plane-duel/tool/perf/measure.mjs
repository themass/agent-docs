#!/usr/bin/env node
/**
 * 延迟基线测量（perf spec §E / plan Task 8）。
 *
 * node ≥ 20.10（全局 WebSocket）；零 npm 依赖。
 *   PD_BASE=wss://game.sspacee.com/vvv/api/game/ws PD_TOKEN=… node measure.mjs
 *   HTTP 腿由 PD_HTTP 给出（如 https://game.sspacee.com），缺省从 PD_BASE 推导。
 *   PD_FIRES=N（默认 10）。
 *
 * 里程碑：
 *   T1 握手发起 → 首个 profile.now（首包）
 *   T2 practice.create → phase.changed=playing（开局响应；含摆放/补位）
 *   T3 N 发 game.fire → 自己的 game.shot 的 RTT 分布（min/median/max；回合制串行）
 *   T4 HTTP 只量 profile / coins/ledger 的 TTFB（login 按口径不计）
 *
 * 安全：token 只经环境变量传入，不出现在任何输出与文件名；
 * 失败路径只打阶段名与错误类别，不打栈、不回显 URL（query 含 token）。
 */

const base = process.env.PD_BASE;
const token = process.env.PD_TOKEN;
// HTTP 腿只用 origin：PD_BASE 是 wss://host/vvv/api/game/ws，直接 replace 会把路径尾带进基址，
// 拼上 /api/... 后落在 WS 的 ^~ 块里 404。线上唯一公开路由是 /vvv/api/game/v1/**（见 nginx game-sspacee.conf）。
// 注意 new URL('wss://…').origin 保留 wss: 方案（浏览器/Node 同），fetch 只认 http/https——必须换掉。
const httpBase = process.env.PD_HTTP ?? (base ? new URL(base).origin.replace(/^wss:/, 'https:').replace(/^ws:/, 'http:') : null);
const API = '/vvv/api/game/v1';
const fires = Number(process.env.PD_FIRES ?? 10);

function die(stage, why) {
  // 干净失败：不打栈、不打印 URL（内含 token query）
  console.error(`FAIL ${stage}: ${why}`);
  process.exit(1);
}

if (!base || !token) die('args', 'need PD_BASE and PD_TOKEN env');
if (typeof WebSocket !== 'function') die('env', 'node <20.10: no global WebSocket');

const t0 = () => Number(process.hrtime.bigint() / 1000000n);
const ms = (a, b) => b - a;

function median(arr) {
  const s = [...arr].sort((x, y) => x - y);
  const mid = s.length >> 1;
  return s.length % 2 ? s[mid] : Math.round((s[mid - 1] + s[mid]) / 2);
}

async function main() {
  // ---- WS 腿：信封 v1 ----
  const ws = new WebSocket(`${base}${base.includes('?') ? '&' : '?'}vpnToken=${encodeURIComponent(token)}`);
  const waiters = new Set(); // 每个 waiter: {evt, pred, done, timer}
  ws.addEventListener('message', (e) => {
    let m;
    try { m = JSON.parse(String(e.data)); } catch { return; }
    if (typeof m.evt !== 'string') return;
    for (const w of [...waiters]) {
      if (w.evt === m.evt && w.pred(m)) {
        waiters.delete(w);
        clearTimeout(w.timer);
        w.done(m);
      }
    }
  });
  /** 等一条满足条件的事件；超时 reject('timeout')。 */
  const wait = (evt, pred = () => true, timeoutMs = 10000) => new Promise((res, rej) => {
    const w = { evt, pred, done: res, timer: null };
    w.timer = setTimeout(() => { if (waiters.delete(w)) rej(new Error('timeout')); }, timeoutMs);
    waiters.add(w);
  });
  let seq = 0;
  const send = (cmd, data) => ws.send(JSON.stringify({ v: 1, cmd, seq: ++seq, data }));

  const opened = new Promise((res, rej) => {
    ws.addEventListener('open', res, { once: true });
    ws.addEventListener('error', () => rej(new Error('handshake error')), { once: true });
    ws.addEventListener('close', (e) => rej(new Error(`closed code=${e.code}`)), { once: true });
    setTimeout(() => rej(new Error('handshake timeout')), 10000);
  });

  const tStart = t0();
  try { await opened; } catch (err) { die('ws-handshake', err.message); }
  const tOpen = t0();

  let profile;
  try { profile = await wait('profile.now'); }
  catch { die('auth', 'no profile.now — token rejected or server silent'); }
  const myId = String(profile.data?.userId ?? '');
  if (!myId) die('auth', 'profile.now without userId');
  const tProfile = t0();

  // T2：人机练习局。摆放一机（(1,1) 机头是 cases 导出的合法位），等 bot 补位进 playing。
  send('practice.create', { capacity: 2, preset: 'standard' });
  const tPrune = t0();
  const playing = wait('phase.changed', (m) => m.data?.phase === 'playing', 20000);
  // 摆放要等 table.state 把 rules 送到？practice 的 standard 预设固定，直接放。
  await wait('table.state', () => true, 10000).catch(() => {});
  send('game.place', { planes: [{ row: 1, col: 1 }] });
  try { await playing; }
  catch (err) { die('practice', err.message === 'timeout' ? 'no phase=playing after practice+place' : err.message); }
  const tPlaying = t0();

  // T3：回合制串行 RTT。格 (0,9)…(9,0) 互不重复（REPEAT_SHOT 不会误伤）。
  const rtts = [];
  const fireCell = (i) => ({ row: i % 10, col: 9 - (i % 10) });
  for (let i = 0; i < fires; i++) {
    const c = fireCell(i);
    const fireAt = t0();
    send('game.fire', { row: c.row, col: c.col });
    let shot;
    try {
      shot = await Promise.race([
        wait('game.shot', (m) => String(m.data?.by ?? '') === myId, 8000),
        wait('error', () => true, 8000).then((m) => { throw new Error(`server error ${m.data?.code}`); }),
      ]);
    } catch (err) { die('fire', err.message); }
    rtts.push(ms(fireAt, t0()));
    if (i < fires - 1) {
      // 等对手（bot）的那一枪落回我方回合；bot 由 tick 驱动，慢就多等
      await wait('game.shot', (m) => String(m.data?.by ?? '') !== myId, 30000).catch(() => {});
    }
  }

  // ---- HTTP 腿：只量 TTFB，login 不算 ----
  const ttfb = {};
  if (httpBase) {
    for (const path of [`${API}/profile`, `${API}/coins/ledger`]) {
      const h0 = t0();
      try {
        const r = await fetch(`${httpBase}${path}`, { headers: { 'Vpn-Token': token } });
        ttfb[path] = { status: r.status, ms: ms(h0, t0()) };
        await r.arrayBuffer();
      } catch (err) { ttfb[path] = { error: err.name }; }
    }
  }

  const f = (x) => String(x).padStart(7);
  console.log('perf baseline (ms)');
  console.log(`  handshake(open)      ${f(ms(tStart, tOpen))}`);
  console.log(`  T1 first profile.now ${f(ms(tStart, tProfile))}`);
  console.log(`  T2 create→playing    ${f(ms(tPrune, tPlaying))}`);
  console.log(`  T3 fire→shot n=${rtts.length}  min${f(Math.min(...rtts))} med${f(median(rtts))} max${f(Math.max(...rtts))}`);
  for (const [p, v] of Object.entries(ttfb)) {
    console.log(`  T4 TTFB ${p}`.padEnd(30) + ('ms' in v ? `${f(v.ms)}  http ${v.status}` : `ERROR ${v.error}`));
  }
  ws.close();
  process.exit(0); // race 里落败的 wait 定时器不再拖进程
}

main().catch((err) => die('fatal', err?.name ?? 'unknown'));
