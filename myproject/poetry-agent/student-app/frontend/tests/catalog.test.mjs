import test from 'node:test';
import assert from 'node:assert/strict';
import { catalogSplit } from '../src/views/catalog.js';

// 服务端 coverage notice 说「年代不可考的内容请通过目录查询」——目录页必须真把
// 这些诗端出来，而且绝不给它们编年份。
test('catalog: unknown-dated works are listed, never dated', () => {
  const works = [
    { workId: 'a', title: '春望', startYear: 757, endYear: 757, timePrecision: 'EXACT' },
    { workId: 'b', title: '寒夜思', startYear: null, endYear: null, timePrecision: 'UNKNOWN' },
    { workId: 'c', title: '早发白帝城', startYear: 759, endYear: 759, timePrecision: 'EXACT' },
    { workId: 'd', title: '佚题', startYear: null, endYear: null, timePrecision: 'UNKNOWN' },
  ];
  const { dated, unknown } = catalogSplit(works);
  assert.deepEqual(dated.map(w => w.workId), ['a', 'c']);            // 有年的按年排
  assert.deepEqual(unknown.map(w => w.workId), ['b', 'd']);          // 无年的一条不落
  // 分组不许改数据：unknown 行仍然没有年份。
  assert.ok(unknown.every(w => w.startYear == null && w.timePrecision === 'UNKNOWN'));
});

test('catalog: a dated row missing one bound falls to the unknown side, not a fake range', () => {
  const { dated, unknown } = catalogSplit([
    { workId: 'a', title: '半录入', startYear: 750, endYear: null, timePrecision: 'RANGE' },
    { workId: 'b', title: '全的', startYear: 750, endYear: 760, timePrecision: 'RANGE' },
  ]);
  assert.deepEqual(dated.map(w => w.workId), ['b']);
  assert.deepEqual(unknown.map(w => w.workId), ['a']);
});
