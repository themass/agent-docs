/**
 * 诗页氛围层：宣纸水墨底 + 随诗境的粒子（前半落花、后半余烬）+ 逐句墨迹显影。
 *
 * Discipline (architecture.md 边界与降级链):
 *  - 装饰专用。画布 aria-hidden，文字、注释、交互完全不依赖它；关掉后页面和原来一模一样。
 *  - 任何一道门都静默地整个不启动：prefers-reduced-motion、设置「关闭图片与动画」、低内存设备、
 *    设置里把氛围关了。不报错、不占资源、不留提示。
 *  - 路由切走 = 自清理：rAF 循环发现 host 不在文档里就自己停下并拆掉所有监听。不要求外壳传 cleanup。
 *  - 单文件、零依赖。水墨底优先用 ui/ink-gl.js 的 WebGL 版（全页至多 1 个 GL 上下文）；
 *    能力门过不了、或上下文丢了，同一层静默换成 2D 水墨。粒子与逐句显影始终是 2D/DOM。
 *  - 校验开关:?nogl=1 强制走 2D 兜底（只在调试时用）。
 * 设计来自 OpenDesign 原型 spring-hope-reading.html(本项目自己的产出)。
 */
import { el } from '../core/dom.js';
import { inkGlSupported, mountInkGl } from './ink-gl.js';

const PARTICLES = 42;           // 上限:中端安卓也扛得住的密度
const DPR_CAP = 2;

/** Pure gate, unit-tested: one false kills the whole layer. */
export function atmosphereAllowed({ reducedMotion = false, mediaOff = false, lowMemory = false, pref = true }) {
  return pref !== false && reducedMotion !== true && mediaOff !== true && lowMemory !== true;
}

function hexRgb(hex) {
  const m = /^#?([0-9a-f]{6})$/i.exec((hex || '').trim());
  if (!m) return [31, 30, 27];
  const n = parseInt(m[1], 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
}

/**
 * host: the .atmo-stage element wrapping the poem lines (must already be inside the returned page;
 * the mount defers one frame so the router has time to append the page).
 * Returns a cleanup fn; the layer also self-cleans when host leaves the DOM.
 */
export function mountAtmosphere({ host, enabled, win = globalThis }) {
  if (!enabled || !win.document) return () => {};
  const doc = win.document;

  let stopped = false, started = false;
  let raf = 0, inkRaf = 0, timers = [];
  let inkCanvas, ictx, glCanvas = null, glHandle = null, pctx, pts = [], W = 0, H = 0, scrollY = 0, touch = null;
  const off = [];
  const on = (target, ev, fn, opts) => { target.addEventListener(ev, fn, opts); off.push([target, ev, fn]); };
  const cleanup = () => {
    if (stopped) return;
    stopped = true;
    cancelAnimationFrame(raf); cancelAnimationFrame(inkRaf);
    for (const t of timers) clearTimeout(t);
    timers = [];
    mo?.disconnect(); mo = null;
    for (const [target, ev, fn] of off) target.removeEventListener(ev, fn);
    off.length = 0;
    glHandle?.stop(); glHandle = null;
    glCanvas?.remove(); glCanvas = null;
    inkCanvas?.remove();
    host.classList.remove('revealing');
  };

  let mo = null;
  const start = () => {
    if (stopped || !doc.contains(host) || started) return;
    started = true;
    mo?.disconnect(); mo = null;
    init();
  };
  // 路由是在本任务稍后才把页面 append 进 #app,而后台页里 rAF 可能整段不触发——用 MutationObserver
  // 等挂载,挂载即启动;它不在文档里就永不启动(也没东西可拆)。
  if (doc.contains(host)) start();
  else if (win.MutationObserver) {
    mo = new win.MutationObserver(() => { if (doc.contains(host)) start(); });
    mo.observe(doc.getElementById('app') || doc.body || doc.documentElement, { childList: true, subtree: true });
  }

  function init() {
    const cs = getComputedStyle(doc.documentElement);
    const ink = hexRgb(cs.getPropertyValue('--ink'));
    const ember = hexRgb(cs.getPropertyValue('--accent'));
    const rgba = (c, a) => `rgba(${c[0]},${c[1]},${c[2]},${a})`;

    const pc = el('canvas', { class: 'atmo-particles', 'aria-hidden': 'true' });
    pctx = pc.getContext('2d');
    host.append(pc);

    // 水墨底：优先 WebGL（全屏一张三角，整页至多 1 个上下文）；?nogl=1 或能力门过不了 → 2D 兜底。
    // 上下文丢失是一次性的静默降级：拆掉 GL 画布，换一张同 class 的 2D 画布，不再回到 GL。
    const nogl = /[?&]nogl=1/.test((win.location && win.location.search) || '');
    if (!nogl && inkGlSupported(win)) {
      glCanvas = el('canvas', { class: 'atmo-ink atmo-ink--gl', 'aria-hidden': 'true' });
      doc.body.append(glCanvas);
      glHandle = mountInkGl({
        win, canvas: glCanvas, ink,
        scroll: () => (win.scrollY || 0) / Math.max(1, win.innerHeight),   // 一屏 = 1 个噪声单位
        onLost: () => {
          glHandle?.stop(); glHandle = null;
          glCanvas?.remove(); glCanvas = null;
          startInk2D();
          resize();                                    // 2D 兜底要补上 GL 之前跳过的尺寸与第一帧
        },
      });
      if (!glHandle) { glCanvas.remove(); glCanvas = null; }   // 挂不上就把画布也撤了，走 2D
    }
    if (!glHandle) startInk2D();

    // 只负责建画布;尺寸与首帧由 init 末尾的 resize()（或 onLost 里补的那次）完成。
    function startInk2D() {
      inkCanvas = el('canvas', { class: 'atmo-ink', 'aria-hidden': 'true' });
      ictx = inkCanvas.getContext('2d');
      doc.body.append(inkCanvas);
    }

    const dpr = () => Math.min(win.devicePixelRatio || 1, DPR_CAP);

    function sizeInk() {
      if (!inkCanvas) return;
      const d = dpr();
      inkCanvas.width = W * d; inkCanvas.height = H * d;
      ictx.setTransform(d, 0, 0, d, 0, 0);
    }

    function resize() {
      const d = dpr();
      W = win.innerWidth; H = win.innerHeight;
      sizeInk();
      pctx.canvas.width = Math.max(1, host.clientWidth * d);
      pctx.canvas.height = Math.max(1, host.clientHeight * d);
      pctx.setTransform(d, 0, 0, d, 0, 0);
      seed();
      paintInk();
    }

    // 水墨：几团低透明度的墨晕,随滚动缓慢位移 —— 纸是活的,但不抢字。
    // GL 接管时 ictx 不存在:这里必须静默退出（滚动/resize 仍会走到这）。
    function paintInk() {
      if (!ictx || !W) { inkRaf = 0; return; }
      ictx.clearRect(0, 0, W, H);
      const sy = scrollY * 0.10;
      for (let i = 0; i < 7; i++) {
        const x = W * (0.08 + ((i * 37) % 83) / 100);
        const y = ((i * 177 + sy) % (H + 240)) - 120;
        const rad = Math.min(W, H) * (0.12 + (i % 3) * 0.035);
        const g = ictx.createRadialGradient(x, y, 0, x, y, rad);
        g.addColorStop(0, rgba(ink, 0.13));
        g.addColorStop(0.42, rgba(ink, 0.06));
        g.addColorStop(1, rgba(ink, 0));
        ictx.fillStyle = g;
        ictx.beginPath();
        ictx.ellipse(x, y, rad * 1.15, rad * 0.62, (i % 2 - 0.5) * 0.45, 0, Math.PI * 2);
        ictx.fill();
      }
      inkRaf = 0;
    }

    // 粒子：上半首是落花（淡墨偏灰）,下半首是余烬（朱砂点）—— 跟着诗的处境换,不跟着鼠标讨好。
    function seed() {
      const w = Math.max(1, host.clientWidth), h = Math.max(100, host.clientHeight);
      pts = Array.from({ length: PARTICLES }, (_, i) => ({
        x: Math.random() * w, y: Math.random() * h,
        vx: (Math.random() - 0.5) * 0.24, vy: 0.12 + Math.random() * 0.34,
        s: 1 + Math.random() * 2, a: 0.15 + Math.random() * 0.24,
        ember: i >= PARTICLES / 2, spin: Math.random() * 6.28,
      }));
    }

    function drawParticles() {
      if (stopped) return;
      if (!doc.contains(host)) { cleanup(); return; }          // route changed: self-clean
      const w = pctx.canvas.width / dpr(), h = pctx.canvas.height / dpr();
      pctx.clearRect(0, 0, w, h);
      for (const p of pts) {
        p.x += p.vx; p.y += p.vy;
        if (p.y > h + 8) { p.y = -8; p.x = Math.random() * w; }
        if (p.x > w + 8) p.x = -8;
        if (p.x < -8) p.x = w + 8;
        pctx.save();
        pctx.globalAlpha = p.a;
        pctx.translate(p.x, p.y);
        pctx.rotate(p.spin += 0.003);
        pctx.fillStyle = p.ember ? rgba(ember, 0.5) : rgba(ink, 0.35);
        pctx.beginPath();
        if (p.ember) pctx.arc(0, 0, p.s * 0.8, 0, Math.PI * 2);
        else pctx.ellipse(0, 0, p.s * 1.7, p.s * 0.7, 0.45, 0, Math.PI * 2);
        pctx.fill();
        pctx.restore();
      }
      raf = win.requestAnimationFrame(drawParticles);
    }

    // 逐句显影：一句一句从纸上洇出来（透明+微移,用的是令牌里的 --ease-ink,不是打字机）。
    function revealLines() {
      host.classList.add('revealing');
      [...host.querySelectorAll('.poem-line')].forEach((line, i) => {
        timers.push(setTimeout(() => line.classList.add('shown'), 180 + i * 340));
      });
    }

    // 手指划过的墨痕：只在按下后跟手,轻,不留永久痕迹（下一次 paintInk 会把它冲掉）。
    on(host, 'pointerdown', e => { if (e.pointerType === 'touch' || e.pointerType === 'pen') touch = true; });
    on(host, 'pointermove', e => {
      if (!touch) return;
      const r = host.getBoundingClientRect();
      const x = e.clientX - r.left, y = e.clientY - r.top;
      const g = pctx.createRadialGradient(x, y, 1, x, y, 58);
      g.addColorStop(0, rgba(ink, 0.16));
      g.addColorStop(1, rgba(ink, 0));
      pctx.fillStyle = g;
      pctx.fillRect(x - 60, y - 60, 120, 120);
    });
    for (const ev of ['pointerup', 'pointercancel', 'pointerleave']) on(host, ev, () => { touch = null; });

    on(win, 'scroll', () => {
      scrollY = win.scrollY;
      if (!inkRaf) inkRaf = win.requestAnimationFrame(paintInk);
    }, { passive: true });
    on(win, 'resize', resize);

    resize();
    raf = win.requestAnimationFrame(drawParticles);
    revealLines();
  }

  return cleanup;
}
