/**
 * 目录. The timeline's coverage sentence tells readers that dateless content is found here — this page is
 * what makes that promise true. Every PUBLISHED work appears; dated ones sort by year, unknown-dated ones
 * get their own section and are never given a year. Listing is the honest place for "系年不详".
 */
import { el } from '../core/dom.js';
import { spanText, yearText } from '../core/time.js';

/** Split without touching rows: a half-entered year (one bound null) belongs to the unknown side. */
export function catalogSplit(works) {
  const dated = [], unknown = [];
  for (const w of works)
    (w.startYear != null && w.endYear != null && w.timePrecision !== 'UNKNOWN' ? dated : unknown).push(w);
  dated.sort((a, b) => a.startYear - b.startYear || a.title.localeCompare(b.title));
  return { dated, unknown };
}

export async function catalog(app) {
  const root = el('section', { class: 'page catalog' }, el('h1', { text: '目录' }),
    el('p', { class: 'soft', text: '已发布的诗都在这里：排了年的按年排，系年不详的单列一节——不给它们编年份。' }));
  let works;
  try { works = await app.repo.works(); } catch {
    root.append(el('div', { class: 'card' }, el('p', { text: '目录没有取到。' }),
      el('button', { class: 'btn', type: 'button', text: '重试', onclick: () => app.refresh() })));
    return root;
  }
  const { dated, unknown } = catalogSplit(works);
  root.append(section('有年代的', dated.map(w => el('a', { class: 'cat-row', href: `#/poem/${w.workId}` },
    el('span', { class: 'cat-year', text: yearText(w.startYear) }),
    el('strong', { text: w.title }),
    w.hasLesson ? el('span', { class: 'chip', text: '可进入' }) : null))),
    section('系年不详', unknown.map(w => el('a', { class: 'cat-row cat-unknown', href: `#/poem/${w.workId}` },
      el('span', { class: 'cat-year', text: '不可考' }),
      el('strong', { text: w.title }),
      el('span', { class: 'soft', text: ` ${spanText(w)}` }),
      w.hasLesson ? el('span', { class: 'chip', text: '可进入' }) : null))));
  return root;
}

function section(title, rows) {
  return el('div', { class: 'cat-section' }, el('h2', { text: `${title}（${rows.length}）` }),
    rows.length ? el('div', { class: 'cat-rows' }, ...rows) : el('p', { class: 'soft', text: '还没有。没有不等于不存在。' }));
}
