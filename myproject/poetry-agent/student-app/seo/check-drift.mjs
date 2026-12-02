#!/usr/bin/env node
// SEO 漂移闸：works.json 的收录清单必须与线上已发布作品一致。
//
// 为什么要有它：读者端只看得见 poetry_content 里 status=PUBLISHED 的行（StudentSql.PUBLIC_WORK），
// 而 /app/poems/ 的落地页清单来自手工维护的 seo/works.json。放量那天（60 首四层背景正要逐步
// 发布）两边一定会不一致：爬虫看不见新诗，sitemap 里还挂着已撤回的诗——都是静默的。
// 本脚本只读，不改任何东西：
//   node check-drift.mjs            # 比对，不一致退出 1 并列出差集
// 已发布但没落地页 = 缺页；有落地页但线上不可见 = 幽灵页（撤回/未发布）。
//
// 注意：落地页里的 background/faq/notes 是**人工挑选**的文字，不能从 API 自动生成，
// 所以这个闸只管「哪些诗有页」，不管「页里写了什么」。
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const data = JSON.parse(readFileSync(join(HERE, 'works.json'), 'utf8'));
const base = process.env.POETRY_API_BASE || 'https://studio.sspacee.com/api/student/v1';

const res = await fetch(`${base}/works`);
if (!res.ok) { console.error(`GET ${base}/works → HTTP ${res.status}`); process.exit(2); }
const body = await res.json();
if (body.errno !== 0) { console.error(`errno=${body.errno} ${body.error}`); process.exit(2); }
const live = new Set((body.data || []).map(w => w.workId));

const listed = new Map(data.works.map(w => [w.work_id, w.slug]));
const missing = [...live].filter(id => !listed.has(id));
const ghosts = [...listed.keys()].filter(id => !live.has(id));

console.log(`线上已发布 ${live.size}；works.json 收录 ${listed.size}`);
for (const id of missing) console.log(`  缺落地页   ${id}（已发布，爬虫看不见）`);
for (const id of ghosts) console.log(`  幽灵页     ${id}（页在，线上不可见）`);
if (missing.length || ghosts.length) { console.log('DRIFT'); process.exit(1); }
console.log('一致。sitemap 与线上发布面对齐。');
