/** Year wording. Pure, so it is unit-tested. Disputed or unknown dates are said out loud, never smoothed over. */
export const yearText = y => (y < 0 ? `公元前${-y}年` : `${y}年`);

const yearRange = (s, e) => `${s < 0 ? `前${-s}` : s}—${e < 0 ? `前${-e}` : e}年`;

/**
 * Timeline option C (docs/timeline-visibility-2026-12-03.md): a WORK whose own year is unknown may be
 * *placed* on the axis by its ACCEPTED author's lifetime. This is presentation, not dating — the server
 * sends only the author's span and the work's year columns stay NULL in the database. The point sits at
 * the middle of the author's life, not at its start, so the placement itself refuses to pick a year.
 */
export function positionedItem(p) {
  const mid = Math.round((p.authorStartYear + p.authorEndYear) / 2);
  return {
    id: p.id, title: p.title, entityType: 'WORK', slug: '', summary: '', revision: null,
    startYear: mid, endYear: mid, timePrecision: 'UNKNOWN',
    positionedBy: p.positionedBy, authorName: p.authorName,
    authorStartYear: p.authorStartYear, authorEndYear: p.authorEndYear,
  };
}

export function spanText(item) {
  const { startYear: s, endYear: e, timePrecision: p } = item || {};
  // Placed, not dated: the sentence must never collapse to a bare year.
  if (item?.positionedBy === 'AUTHOR')
    return `系年不详，按作者年代放置（${item.authorName} ${yearRange(item.authorStartYear, item.authorEndYear)}）`;
  if (p === 'UNKNOWN' || s == null) return '年代不可考';
  if (p === 'EXACT' || s === e) return yearText(s);
  const range = yearRange(s, e);
  return p === 'APPROXIMATE' ? `约 ${range}` : range;
}

/** Segments of [from,to] that none of the given [start,end] ranges cover: drawn as "not organised yet", not as empty. */
export function gaps(from, to, ranges) {
  const sorted = ranges.filter(r => r.end >= from && r.start <= to).map(r => ({ start: Math.max(r.start, from), end: Math.min(r.end, to) }))
    .sort((a, b) => a.start - b.start);
  const out = [];
  let cursor = from;
  for (const r of sorted) {
    if (r.start > cursor) out.push({ start: cursor, end: r.start });
    cursor = Math.max(cursor, r.end);
  }
  if (cursor < to) out.push({ start: cursor, end: to });
  return out;
}

/** Greedy lane packing so labels do not overlap. minWidth is in years. */
export function lanes(items, minWidth) {
  const ends = [];
  const placed = [...items].sort((a, b) => a.start - b.start).map(it => {
    const end = Math.max(it.end, it.start + minWidth);
    let lane = ends.findIndex(e => e <= it.start);
    if (lane < 0) { lane = ends.length; ends.push(end); } else ends[lane] = end;
    return { ...it, lane };
  });
  return { placed, count: Math.max(1, ends.length) };
}

export const overlaps = (a, b) => a.start <= b.end && b.start <= a.end;
