#!/usr/bin/env node
// 学生端 SEO 静态落地页生成器。
// 读 seo/works.json → 写 seo/dist/poems/{index,<slug>}.html + seo/dist/{sitemap.xml,robots.txt}。
// 为什么要有这个:app 是 hash 路由 SPA,爬虫看不到任何一首诗。爬虫要看的是真 HTML,
// 所以每首诗一份服务端可抓的静态页(无 JS、正文全在),canonical 指它,app 路由仍指 app。
// 纪律与产品一致:史实标出处;讲解/演绎标明是讲解。
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));
const data = JSON.parse(readFileSync(join(HERE, 'works.json'), 'utf8'));
const OUT = join(HERE, 'dist');
const ORIGIN = data.site.origin;

const esc = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const jl = o => JSON.stringify(o).replace(/</g, '\\u003c');

const CSS = `
:root{color-scheme:light}
body{margin:0;background:#f6f1e7;color:#1f1e1b;font:16px/1.75 "Songti SC","STSong","Noto Serif CJK SC",serif}
a{color:#8a3324}
.wrap{max-width:720px;margin:0 auto;padding:32px 20px 64px}
header.top{display:flex;justify-content:space-between;align-items:center;gap:12px;border-bottom:1px solid #d8cfbd;padding-bottom:12px}
.brand{font-weight:700;text-decoration:none}
h1{font-size:28px;margin:28px 0 4px}
.byline{color:#5b564c;margin:0 0 24px}
.poem{font-size:22px;line-height:2.1;margin:0 0 8px;padding:16px 0}
.poem p{margin:0}
section{margin:28px 0}
h2{font-size:19px;border-left:4px solid #b5342a;padding-left:10px}
.qa{margin:0 0 14px}
.qa h3{font-size:16px;margin:0 0 4px}
.badge{display:inline-block;font-size:12px;color:#5b564c;border:1px solid #c9bea8;border-radius:4px;padding:1px 6px;margin-left:8px;vertical-align:2px}
ol.notes{padding-left:22px}
nav.more{display:flex;gap:14px;flex-wrap:wrap}
footer{margin-top:48px;color:#5b564c;font-size:13px;border-top:1px solid #d8cfbd;padding-top:12px}
@media (max-width:480px){.poem{font-size:19px}}
`;

function page({ title, description, keywords, url, canonical, body, jsonLd, noindex = false }) {
  return `<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>${esc(title)}</title>
<meta name="description" content="${esc(description)}">
<meta name="keywords" content="${esc(keywords.join(','))}">
<link rel="canonical" href="${esc(canonical)}">
${noindex ? '<meta name="robots" content="noindex">' : ''}
<meta property="og:type" content="article">
<meta property="og:site_name" content="${esc(data.site.name)}">
<meta property="og:title" content="${esc(title)}">
<meta property="og:description" content="${esc(description)}">
<meta property="og:url" content="${esc(url)}">
<meta name="twitter:card" content="summary">
<style>${CSS}</style>
${jsonLd.length ? jsonLd.map(o => `<script type="application/ld+json">${jl(o)}</script>`).join('\n') : ''}
</head>
<body>
<div class="wrap">
<header class="top"><a class="brand" href="/app/">诗词时空</a><a href="/app/poems/">全部诗作</a></header>
${body}
<footer>诗词时空 · 把唐诗放回它写成的那一年。史实标注出处,讲解与演绎均已标明。</footer>
</div>
</body>
</html>
`;
}

function workPage(w) {
  const url = `${ORIGIN}/app/poems/${w.slug}.html`;
  // 深链只在库里真有这首诗时(work_id=null 表示本库尚未收录,不链进产品);
  // 路由用 #/poem/<id>(诗页),不用 #/lesson/<id>——课景 poetry_script 还没有,lesson 会 404。
  const appLink = w.work_id
    ? `<p style="font-size:13px;color:#5b564c"><a href="/app/#/poem/${esc(w.work_id)}">在「诗词时空」里读这首诗 →</a></p>`
    : '';
  const otherLinks = data.works.filter(o => o.slug !== w.slug).map(o => `<a href="${esc(o.slug)}.html">《${esc(o.title)}》(${esc(o.author)})</a>`).join('');
  const description = `${w.author}《${w.title}》:${w.summary}本页含全文、逐词注释、创作背景与常见问题,史实标注出处。`;
  const body = `
<article>
<h1>${esc(w.title)}</h1>
<p class="byline">${esc(w.author)}(${esc(w.author_dates)}) · ${esc(w.dynasty)} · ${esc(w.form)} · ${esc(w.written)}</p>
<div class="poem">${w.lines.map(l => `<p>${esc(l)}</p>`).join('')}
${appLink}
</div>
<section><h2>为什么写这首诗<span class="badge">史实,据正传与编年</span></h2><p>${esc(w.background)}</p></section>
<section><h2>逐词注释<span class="badge">解释</span></h2><ol class="notes">${w.notes.map(n => `<li><strong>${esc(n.word)}</strong>:${esc(n.say)}</li>`).join('')}</ol></section>
<section><h2>怎么读<span class="badge">编者讲解,非史实</span></h2><p>${esc(w.reading)}</p></section>
<section><h2>常见问题</h2>${w.faq.map(f => `<div class="qa"><h3>${esc(f.q)}</h3><p>${esc(f.a)}</p></div>`).join('')}</section>
<nav class="more" aria-label="其他诗作">${otherLinks}</nav>
</article>`;
  const jsonLd = [
    {
      '@context': 'https://schema.org', '@type': 'CreativeWork',
      name: w.title, author: { '@type': 'Person', name: w.author },
      inLanguage: 'zh-CN', abstract: w.summary, url,
      dateCreated: w.slug === 'chun-wang' ? '0757' : undefined,
      genre: `${w.dynasty}代${w.form}`,
    },
    {
      '@context': 'https://schema.org', '@type': 'FAQPage',
      mainEntity: w.faq.map(f => ({ '@type': 'Question', name: f.q, acceptedAnswer: { '@type': 'Answer', text: f.a } })),
    },
    {
      '@context': 'https://schema.org', '@type': 'BreadcrumbList',
      itemListElement: [
        { '@type': 'ListItem', position: 1, name: '诗词时空', item: `${ORIGIN}/app/` },
        { '@type': 'ListItem', position: 2, name: '全部诗作', item: `${ORIGIN}/app/poems/` },
        { '@type': 'ListItem', position: 3, name: w.title, item: url },
      ],
    },
  ];
  return page({ title: `《${w.title}》全文、注释、创作背景 · ${w.author} · 诗词时空`, description, keywords: w.keywords, url, canonical: url, body, jsonLd });
}

function indexPage() {
  const url = `${ORIGIN}/app/poems/`;
  const body = `
<h1>全部诗作</h1>
<p>每一首都有全文、注释、创作背景和常见问题。读法只有一种:先弄清他为什么写。</p>
<ul>${data.works.map(w => `<li><a href="${esc(w.slug)}.html">《${esc(w.title)}》</a> — ${esc(w.author)},${esc(w.written)}。${esc(w.summary)}</li>`).join('')}</ul>`;
  return page({
    title: '全部诗作 · 诗词时空',
    description: data.site.home_description,
    keywords: data.site.home_keywords,
    url, canonical: url, body,
    jsonLd: [{ '@context': 'https://schema.org', '@type': 'CollectionPage', name: '全部诗作', url, isPartOf: { '@type': 'WebSite', name: data.site.name, url: `${ORIGIN}/app/` } }],
  });
}

function sitemap() {
  const now = new Date().toISOString();
  const urls = [
    { loc: `${ORIGIN}/app/`, priority: '0.9' },
    { loc: `${ORIGIN}/app/poems/`, priority: '0.9' },
    ...data.works.map(w => ({ loc: `${ORIGIN}/app/poems/${w.slug}.html`, priority: '1.0' })),
  ];
  return `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls.map(u => `  <url><loc>${u.loc}</loc><lastmod>${now}</lastmod><changefreq>monthly</changefreq><priority>${u.priority}</priority></url>`).join('\n')}\n</urlset>\n`;
}

function robots() {
  // 域名根是老师端(审核台,在 nginx 侧加 X-Robots-Tag: noindex);可被抓的是学生端 /app/。
  return `User-agent: *\nAllow: /app/\nDisallow: /api/\nDisallow: /assets/\n\nSitemap: ${ORIGIN}/sitemap.xml\n`;
}

mkdirSync(join(OUT, 'poems'), { recursive: true });
for (const w of data.works) writeFileSync(join(OUT, 'poems', `${w.slug}.html`), workPage(w));
writeFileSync(join(OUT, 'poems', 'index.html'), indexPage());
writeFileSync(join(OUT, 'sitemap.xml'), sitemap());
writeFileSync(join(OUT, 'robots.txt'), robots());
console.log(`wrote ${data.works.length} poem pages + index + sitemap + robots into seo/dist/`);
