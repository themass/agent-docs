import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

// 首包守门：首页用到的东西之外，视图必须动态 import（路由级懒加载），
// 否则首屏要先拉几十个小文件（2026-12-03 实测 ~90 个请求）。
test('main.js boots light: heavy views load per route, not statically', () => {
  const src = readFileSync(new URL('../src/main.js', import.meta.url), 'utf8');
  const staticViews = [...src.matchAll(/^import\s.*from\s+['"](\.\/views\/[\w-]+\.js)['"]/gm)].map(m => m[1]);
  // 连目录页也懒；home 必须静态（首屏）。
  assert.deepEqual(staticViews, ['./views/home.js'], '首屏之外不许静态 import 视图');
  for (const v of ['timeline', 'overview', 'catalog', 'poem', 'lesson', 'parent', 'settings'])
    assert.match(src, new RegExp(`import\\(['"]\\./views/${v}\\.js['"]\\)`), `${v} 必须动态加载`);
});

test('main.js keeps the boot order contract: router starts no matter what', () => {
  const src = readFileSync(new URL('../src/main.js', import.meta.url), 'utf8');
  assert.match(src, /configReady\s*=\s*repo\.config\(\)[\s\S]*\.catch\(\(\) => null\)/);
});
