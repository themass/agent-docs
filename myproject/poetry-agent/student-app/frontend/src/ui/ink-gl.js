/**
 * 水墨底的 WebGL 版：一张全屏三角，墨晕由 fbm 噪声 + 域扭曲在着色器里算出来。
 *
 * 为什么手写而不是引库（调研结论，见 memory: reference-webgl-atmosphere-stack）：
 * 零依赖外壳里 three.js 是 197KB gzip 且摇不掉；这段 ~200 行就够，且随时可以不启动。
 *
 * 降级链（和 atmosphere.js 同一套纪律）：
 *  - 能力门 inkGlSupported()：拿不到 WebGL / 驱动被判定太慢 → false，调用方用 2D 水墨兜底。
 *  - 上下文丢失：webglcontextlost → preventDefault + 停 rAF + 通知调用方回落到 2D；
 *    webglcontextrestored → 重建。每帧还有 isContextLost() 兜底。
 *  - 页面隐藏时停 rAF；resize 只改 viewport，不重建程序。
 */

const VERT = `
attribute vec2 aPos;
void main() { gl_Position = vec4(aPos, 0.0, 1.0); }
`;

// fbm(value noise) + 域扭曲 + 纸纹。GL 只是增强：纸色由 CSS 在那儿等着。
const FRAG = `
#ifdef GL_FRAGMENT_PRECISION_HIGH
precision highp float;
#else
precision mediump float;
#endif
uniform vec2 uRes;        // 画布像素尺寸
uniform float uTime;      // 秒，只让它极慢地呼吸
uniform float uScroll;    // 归一化滚动量，纸随阅读移动
uniform vec3 uInk;        // 令牌里的 --ink，0..1

float hash(vec2 p) {
  p = fract(p * vec2(233.34, 857.91));
  p += dot(p, p + 23.45);
  return fract(p.x * p.y);
}
float noise(vec2 p) {
  vec2 i = floor(p), f = fract(p);
  vec2 u = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), u.x),
             mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), u.x), u.y);
}
float fbm(vec2 p) {
  float v = 0.0, a = 0.5;
  for (int i = 0; i < 4; i++) { v += a * noise(p); p = p * 2.03 + vec2(11.3, 7.7); a *= 0.5; }
  return v;
}

void main() {
  vec2 uv = gl_FragCoord.xy / uRes;
  float aspect = uRes.x / max(uRes.y, 1.0);
  vec2 p = vec2(uv.x * aspect, uv.y);

  // 域扭曲：墨不是均匀的雾，是被推开的洇。
  float t = uTime * 0.015;
  vec2 w = vec2(fbm(p * 2.2 + t), fbm(p * 2.2 - t * 0.7));
  float m = fbm(p * 1.6 + w * 1.8 - vec2(0.0, uScroll * 0.35));

  // 大的墨团压得重，小的纹理压得轻；整层始终远低于文字。
  float blot = smoothstep(0.42, 0.86, m);
  float grain = hash(gl_FragCoord.xy + vec2(t * 13.0)) * 0.035;   // 纸纹
  float alpha = blot * 0.16 + grain * blot + 0.02;

  // 边缘淡出，别在屏幕上留一个矩形。
  float edge = smoothstep(0.0, 0.22, uv.x) * smoothstep(1.0, 0.78, uv.x)
             * smoothstep(0.0, 0.18, uv.y) * smoothstep(1.0, 0.82, uv.y);
  alpha *= edge;

  gl_FragColor = vec4(uInk * alpha, alpha);   // 预乘 alpha（默认 premultipliedAlpha:true）
}
`;

let probeResult = null;   // 一次会话里只探一次

/**
 * 能力门（PixiJS v8 的探针写法）：stencil 属性才算真的可用；
 * failIfMajorPerformanceCaveat 让中低端安卓直接走 2D 兜底。拿到就立刻 loseContext。
 */
export function inkGlSupported(win = globalThis) {
  if (probeResult !== null) return probeResult;
  probeResult = false;
  try {
    const c = win.document.createElement('canvas');
    // stencil:true 是探针的一部分：先索要,再看回来的属性是否真给了。不给 stencil 的驱动
    // 通常就是被砍了功能的老驱动,拿它跑真实着色器更容易半途丢上下文。
    const gl = c.getContext('webgl', { failIfMajorPerformanceCaveat: true, stencil: true });
    if (gl && gl.getContextAttributes() && gl.getContextAttributes().stencil) probeResult = true;
    gl && gl.getExtension('WEBGL_lose_context')?.loseContext();
  } catch { /* 拿不到上下文就是不支持，静默 */ }
  return probeResult;
}

/** 测试注入用（??nogl=1 之外，单测里强制门的结果）。传非布尔则清掉缓存。 */
export function setInkGlProbe(value) { probeResult = typeof value === 'boolean' ? value : null; }

function compile(gl, type, src) {
  const sh = gl.createShader(type);
  gl.shaderSource(sh, src);
  gl.compileShader(sh);
  if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
    gl.deleteShader(sh);
    return null;
  }
  return sh;
}

/**
 * 挂一张 GL 水墨画布（canvas 必须已插入文档）。
 * 返回 null 表示这条路走不通（调用方用 2D 兜底）；
 * 返回 { stop } 表示接管成功，之后若上下文丢失会调 onLost() 并自行停循环。
 *
 * win: window; canvas: 画布; ink: [r,g,b] 0..255; scroll: () => 归一化滚动量。
 */
export function mountInkGl({ win, canvas, ink, scroll, onLost }) {
  let gl = null;
  try {
    gl = canvas.getContext('webgl', {
      alpha: true, antialias: false, depth: false, stencil: false,
      failIfMajorPerformanceCaveat: true, powerPreference: 'low-power',
    });
  } catch { return null; }
  if (!gl) return null;

  let program = null, aPos = -1, u = {}, raf = 0, lost = false, stopped = false;
  const off = [];
  const on = (target, ev, fn, opts) => { target.addEventListener(ev, fn, opts); off.push([target, ev, fn]); };

  const build = () => {
    const vs = compile(gl, gl.VERTEX_SHADER, VERT);
    const fs = compile(gl, gl.FRAGMENT_SHADER, FRAG);
    if (!vs || !fs) { vs && gl.deleteShader(vs); fs && gl.deleteShader(fs); return false; }
    const prg = gl.createProgram();
    gl.attachShader(prg, vs); gl.attachShader(prg, fs); gl.linkProgram(prg);
    gl.deleteShader(vs); gl.deleteShader(fs);
    if (!gl.getProgramParameter(prg, gl.LINK_STATUS)) { gl.deleteProgram(prg); return false; }
    const buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    // 全屏三角：一个三角形盖满 NDC，比两个三角形少一次退化顶点。
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    program = prg;
    aPos = gl.getAttribLocation(prg, 'aPos');
    u = {
      res: gl.getUniformLocation(prg, 'uRes'), time: gl.getUniformLocation(prg, 'uTime'),
      scroll: gl.getUniformLocation(prg, 'uScroll'), ink: gl.getUniformLocation(prg, 'uInk'),
    };
    gl.useProgram(prg);
    gl.enableVertexAttribArray(aPos);
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.vertexAttribPointer(aPos, 2, gl.FLOAT, false, 0, 0);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);            // 预乘 alpha
    gl.clearColor(0, 0, 0, 0);
    gl.uniform3f(u.ink, ink[0] / 255, ink[1] / 255, ink[2] / 255);
    return true;
  };

  if (!build()) { stop(); return null; }

  const dpr = () => Math.min(win.devicePixelRatio || 1, 2);
  const size = () => {
    const d = dpr();
    const w = Math.max(1, Math.round((win.innerWidth || 1) * d));
    const h = Math.max(1, Math.round((win.innerHeight || 1) * d));
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; }
    gl.viewport(0, 0, canvas.width, canvas.height);
  };

  const t0 = Date.now();
  const frame = () => {
    if (stopped) return;
    if (lost || gl.isContextLost()) { lost = true; raf = 0; onLost && onLost(); return; }
    size();
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.uniform2f(u.res, canvas.width, canvas.height);
    gl.uniform1f(u.time, (Date.now() - t0) / 1000);
    gl.uniform1f(u.scroll, scroll ? scroll() : 0);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    raf = win.requestAnimationFrame(frame);
  };

  const start = () => { if (!stopped && !raf && !lost) raf = win.requestAnimationFrame(frame); };

  // 页面在后台就不画（省电，也不让 rAF 攒一堆积）。
  on(win.document, 'visibilitychange', () => {
    if (win.document.hidden) { cancelAnimationFrame(raf); raf = 0; } else start();
  });
  on(win, 'resize', size);

  on(canvas, 'webglcontextlost', e => {
    e.preventDefault();
    lost = true;
    cancelAnimationFrame(raf); raf = 0;
    onLost && onLost();                                      // 调用方切 2D 兜底
  });
  on(canvas, 'webglcontextrestored', () => {
    lost = false;
    if (build()) start();
  });

  size();
  start();

  function stop() {
    stopped = true;
    cancelAnimationFrame(raf); raf = 0;
    for (const [target, ev, fn] of off) target.removeEventListener(ev, fn);
    off.length = 0;
    program && gl.deleteProgram(program); program = null;
    try { gl.getExtension('WEBGL_lose_context')?.loseContext(); } catch { /* 没了就没了 */ }
  }

  return { stop };
}
