#!/usr/bin/env node
/**
 * Zero-dependency build. Node's own type stripper turns the shared TypeScript kernel and the Web
 * platform layer into browser ESM (this also proves they use erasable syntax only, so a WebView shell
 * can run them without a bundler).
 *
 *   node build.mjs          runtime -> dist/runtime, dist/platform-web        (what `make student-dev` needs)
 *   node build.mjs --web    also assemble dist/web/ : a self-contained static folder for any host,
 *                           and the folder a Capacitor shell points `webDir` at.
 *
 * Upgrade trigger to Vite (see design/architecture.md 4.1): a dependency that needs bundling (Live2D, pixi),
 * or ~15+ views. Until then there is no node_modules to audit.
 */
import { stripTypeScriptTypes } from 'node:module';
import { readFileSync, writeFileSync, mkdirSync, readdirSync, cpSync, rmSync, existsSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = fileURLToPath(new URL('.', import.meta.url));
const runtimeRoot = join(here, '..', 'runtime');

function strip(srcDir, outDir) {
  mkdirSync(outDir, { recursive: true });
  let n = 0;
  for (const file of readdirSync(srcDir).filter(f => f.endsWith('.ts'))) {
    const js = stripTypeScriptTypes(readFileSync(join(srcDir, file), 'utf8'), { mode: 'strip' })
      .replace(/(from\s+['"])(\.\.?\/[^'"]+)\.ts(['"])/g, '$1$2.js$3')
      .replace(/(import\(['"])(\.\.?\/[^'"]+)\.ts(['"]\))/g, '$1$2.js$3');
    writeFileSync(join(outDir, file.replace(/\.ts$/, '.js')), js);
    n++;
  }
  return n;
}

const out = join(here, 'dist');
const a = strip(join(runtimeRoot, 'scene-runtime', 'src'), join(out, 'runtime'));
const b = strip(join(runtimeRoot, 'platform-web', 'src'), join(out, 'platform-web'));

// src/kernel/ is generated from the same source as dist/runtime, for one reason only: source files must
// never import a build output (architecture rule A1). Importing ../dist/... meant "you cannot read or edit
// src/ until you have run a build", and it made the IDE unable to resolve anything. Both copies come from
// runtime/scene-runtime/src, so they cannot disagree. Generated, never edited, not committed.
const kernel = join(here, 'src', 'kernel');
rmSync(kernel, { recursive: true, force: true });
const c = strip(join(runtimeRoot, 'scene-runtime', 'src'), kernel);
const webPlatform = join(here, 'src', 'platform-web');
rmSync(webPlatform, { recursive: true, force: true });
strip(join(runtimeRoot, 'platform-web', 'src'), webPlatform);
console.log(`refreshed src/kernel + src/platform-web from runtime/ (${c} files; generated, do not edit)`);
// platform-web imports its types from the kernel package name; those are type-only and already erased.
console.log(`built ${a} kernel + ${b} platform-web modules -> dist/ (no bundler, no deps)`);

if (process.argv.includes('--web')) {
  const web = join(out, 'web');
  rmSync(web, { recursive: true, force: true });
  mkdirSync(web, { recursive: true });
  for (const f of ['index.html', 'sw.js']) if (existsSync(join(here, f))) cpSync(join(here, f), join(web, f));
  for (const f of ['manifest.webmanifest', 'icon.svg']) {
    const src = join(here, 'public', f);
    if (existsSync(src)) cpSync(src, join(web, f));
  }
  for (const d of ['src', 'public']) cpSync(join(here, d), join(web, d), { recursive: true });
  mkdirSync(join(web, 'dist'), { recursive: true });
  cpSync(join(out, 'runtime'), join(web, 'dist', 'runtime'), { recursive: true });
  cpSync(join(out, 'platform-web'), join(web, 'dist', 'platform-web'), { recursive: true });
  console.log('assembled dist/web (point Capacitor webDir here; set public/runtime-config.js for the shell)');

  // --base /app: 部署到站点子路径时,把 dist/web 里所有 root-relative 引用改挂到该前缀下。
  // 线上 studio.sspacee.com 的 /app/ 由 Java :8888 直接服务,nginx 只把 /app/** 转给它;
  // 未重写的 dist/web 一旦被拷上服务器,冷启动的 CSS/JS/manifest 会落到老师端 SPA 壳上
  // (返回 200 text/html)——2026-11-30 与 12-01 各坏过一次,重写必须跟着构建走。
  const bi = process.argv.indexOf('--base');
  if (bi !== -1) {
    const base = (process.argv[bi + 1] || '/app').replace(/\/+$/, '');
    const pre = (f, from, to) => {
      const p = join(web, f);
      if (existsSync(p)) writeFileSync(p, readFileSync(p, 'utf8').split(from).join(to));
    };
    pre('index.html', 'href="/', `href="${base}/`);   // canonical/og 是绝对 URL,不受影响
    pre('index.html', 'src="/', `src="${base}/`);
    pre('src/main.js', `register('/sw.js')`, `register('${base}/sw.js')`);
    const sp = join(web, 'sw.js');
    if (existsSync(sp)) {
      let s = readFileSync(sp, 'utf8');
      s = s.replace(/(const SHELL = \[)([^\]]*\])/, (_, head, tail) => head + tail.replace(/'(\/[^']*)'/g, `'${base}$1'`));
      s = s.replace(/const VERSION = '([^']+)';/, `const VERSION = '$1@${base.replace(/\//g, '')}';`); // 换 base 即换 cache key
      writeFileSync(sp, s);
    }
    const mp = join(web, 'manifest.webmanifest');
    if (existsSync(mp)) {
      const m = JSON.parse(readFileSync(mp, 'utf8'));
      m.start_url = base + m.start_url;
      m.scope = base + m.scope;
      for (const ic of m.icons || []) ic.src = base + ic.src;
      writeFileSync(mp, JSON.stringify(m, null, 2) + '\n');
    }
    console.log(`rewrote dist/web for mount at ${base}/ (index.html, sw.js SHELL+VERSION, main.js register, manifest)`);
  }
}
