const { test } = require('node:test');
const assert = require('node:assert/strict');
const ts = require('typescript');
const fs = require('node:fs');
const path = require('node:path');

const code = ts.transpileModule(fs.readFileSync(path.join(__dirname, '../lib/question-types.ts'), 'utf8'),
 { compilerOptions: { target: ts.ScriptTarget.ES2022, module: ts.ModuleKind.CommonJS } }).outputText;
const mod = { exports: {} }; new Function('exports', code)(mod.exports);
const { QUESTION_TYPES, questionTypeLabel } = mod.exports;
const { translator } = require('./next-intl-mock.cjs');
const t = translator('workbench.bank');
const labels = () => Object.fromEntries(QUESTION_TYPES.map((id) => [id, t(`types.${id}`)]));

test('the types that already exist keep their ids and their labels', () => {
  const byId = labels();
  assert.equal(byId.behavioral, '行为/STAR');
  assert.equal(byId.project_deep, '项目深挖');
  assert.equal(byId.technical, '技术');
  assert.equal(byId.system_design, '系统设计');
  assert.equal(byId.other, '其他');
});

test('there are types for work that is not engineering', () => {
  const byId = labels();
  assert.equal(byId.case, '案例/情景');
  assert.equal(byId.domain, '专业技能');
});

test('"other" stays last, so the list reads from specific to general', () => {
  assert.equal(QUESTION_TYPES[QUESTION_TYPES.length - 1], 'other');
});

test('ids are unique', () => {
  assert.equal(new Set(QUESTION_TYPES).size, QUESTION_TYPES.length);
});

test('a type a newer server sends is shown as itself, not as nothing', () => {
  assert.equal(questionTypeLabel('behavioral', t), '行为/STAR');
  assert.equal(questionTypeLabel('case', t), '案例/情景');
  assert.equal(questionTypeLabel('something_new', t), 'something_new');
});
