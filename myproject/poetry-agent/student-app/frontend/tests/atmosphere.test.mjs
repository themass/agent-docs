import test from 'node:test';
import assert from 'node:assert/strict';
import { atmosphereAllowed } from '../src/ui/atmosphere.js';
import { createStore } from '../src/core/store.js';
import { memKv } from './helpers.mjs';

test('atmosphere gate: any single door off kills the whole layer; default is on', () => {
  assert.equal(atmosphereAllowed({}), true);                                       // 默认:氛围开
  assert.equal(atmosphereAllowed({ reducedMotion: true }), false);                // 系统减少动效
  assert.equal(atmosphereAllowed({ mediaOff: true }), false);                     // 设置:关闭图片与动画
  assert.equal(atmosphereAllowed({ lowMemory: true }), false);                    // 低内存设备
  assert.equal(atmosphereAllowed({ pref: false }), false);                        // 设置:单独关掉诗页氛围
  assert.equal(atmosphereAllowed({ reducedMotion: false, mediaOff: false, lowMemory: false, pref: true }), true);
});

test('store: atmosphere pref defaults on, persists when turned off', () => {
  const kv = memKv();
  const s = createStore(kv);
  assert.equal(s.get('atmosphere'), true);
  s.set('atmosphere', false);
  assert.equal(createStore(kv).get('atmosphere'), false);                          // 关是被记住的
});
