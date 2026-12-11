#!/usr/bin/env node
/**
 * Post-build: write real, crawlable HTML into the built pages.
 *
 * The app is a WebGL scene driven by JavaScript, so without this a crawler (or a reader with
 * scripts off) gets an empty page. This script loads the same content modules the app renders
 * (chapter copy and per-part copy) and writes, for each page:
 *   - the whole explanation as a semantic <article> inside #root (React replaces it on mount;
 *     a dark cover keeps it from flashing while the app loads)
 *   - title, description, canonical, Open Graph / Twitter card, JSON-LD
 * plus one page per chapter address (src/content/routes.ts → dist/<slug>.html, served at /<slug>
 * by Vercel's cleanUrls), sitemap.xml and robots.txt. The article stays in the document after
 * the app mounts (outside #root), so each address keeps its own text in the rendered page.
 *
 *   node scripts/prerender.mjs        (run by `npm run build`)
 */
import { createServer } from 'vite'
import fs from 'node:fs'
import path from 'node:path'
import { fileURLToPath } from 'node:url'

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..')
const DIST = path.join(ROOT, 'dist')
const SITE = 'https://escapement.willgerstung.com'
const REPO = 'https://github.com/William-Ger/escapement'
const TODAY = new Date().toISOString().slice(0, 10)

const vite = await createServer({ root: ROOT, server: { middlewareMode: true, hmr: false }, appType: 'custom', logLevel: 'error' })
const load = (p) => vite.ssrLoadModule(p)
const { CHAPTERS } = await load('/src/content/chapters.ts')
const { PART_COPY, SYSTEMS } = await load('/src/content/parts.ts')
const { PARTS } = await load('/src/data/parts.ts')
const { ROUTES, ROUTE_BY_CHAPTER } = await load('/src/content/routes.ts')
await vite.close()

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')

function blockHtml(b) {
  switch (b.k) {
    case 'lede': return `<p><strong>${esc(b.text)}</strong></p>`
    case 'p': return `<p>${esc(b.text)}</p>`
    case 'step': return `<h3>${esc(b.name)}${b.sub ? ` <small>(${esc(b.sub)})</small>` : ''}</h3><p>${esc(b.text)}</p>`
    case 'chain': return `<p>${b.items.map((i) => esc(i.name) + (i.value ? ` ${esc(i.value)}` : '')).join(' → ')}${b.result ? ` = ${esc(b.result)}` : ''}</p>`
    case 'specs': return `<dl>${b.items.map((i) => `<dt>${esc(i.label)}</dt><dd>${esc(i.value)}${i.unit ? ` ${esc(i.unit)}` : ''}</dd>`).join('')}</dl>`
    default: return ''
  }
}

const partHtml = (p, h) => {
  const c = PART_COPY[p.id]
  return `<${h}>${esc(c.name ?? p.label)}</${h}><p>${esc(c.what)}</p>${c.numbers?.length ? `<dl>${c.numbers.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join('')}</dl>` : ''}`
}
const chapterBody = (ch) => ch.beats.flatMap((b) => b.blocks.map(blockHtml)).filter(Boolean).join('\n')
const FOOT = `<footer><p>The 3D model, every part and this site are open source (MIT): <a href="${REPO}">${REPO}</a>. By William Gerstung.</p></footer>`
const contents = (current) => `<nav aria-label="Chapters"><h2>All chapters</h2><ol>${ROUTES.map((r) => (r.slug === current ? `<li>${esc(r.h1)}</li>` : `<li><a href="/${r.slug}">${esc(r.h1)}</a></li>`)).join('')}</ol></nav>`

/** The whole explanation: the home page. */
function fullArticle(page) {
  const out = [`<h1>${esc(page.h1)}</h1>`, ...page.intro.map((t) => `<p>${t}</p>`)]
  for (const ch of CHAPTERS) {
    const body = chapterBody(ch)
    if (!body) continue
    const r = ROUTE_BY_CHAPTER[ch.id]
    out.push(`<section id="${esc(ch.id)}"><h2>${r ? `<a href="/${r.slug}">${esc(ch.title)}</a>` : esc(ch.title)}</h2>\n${body}</section>`)
  }
  out.push(`<section id="parts"><h2>${esc(page.partsTitle)}</h2>`)
  for (const sys of SYSTEMS) {
    const members = PARTS.filter((p) => sys.groups.includes(p.group) && PART_COPY[p.id])
    if (!members.length) continue
    out.push(`<h3>${esc(sys.title)}</h3>`, ...members.map((p) => partHtml(p, 'h4')))
  }
  out.push('</section>', contents(null), FOOT)
  return out.join('\n')
}

/** One chapter on its own address: its text, the parts it shows, and the way on. */
function chapterArticle(r) {
  const i = ROUTES.indexOf(r)
  const ch = CHAPTERS.find((c) => c.id === r.chapter)
  if (!ch) throw new Error(`route ${r.slug}: no chapter ${r.chapter}`)
  const ids = [...new Set(ch.beats.flatMap((b) => (b.labels ?? []).map((l) => l.part)))]
  const parts = ids.map((id) => PARTS.find((p) => p.id === id)).filter((p) => p && PART_COPY[p.id])
  const prev = ROUTES[i - 1], next = ROUTES[i + 1]
  return [
    `<p><a href="/">How a mechanical watch works</a> › ${esc(ch.title)}</p>`,
    `<h1>${esc(r.h1)}</h1>`, `<p>${esc(r.intro)}</p>`,
    `<section><h2>${esc(ch.title)}</h2>\n${chapterBody(ch)}</section>`,
    parts.length ? `<section><h2>The parts in this chapter</h2>\n${parts.map((p) => partHtml(p, 'h3')).join('\n')}</section>` : '',
    `<p>${prev ? `Previous: <a href="/${prev.slug}">${esc(prev.h1)}</a>. ` : ''}${next ? `Next: <a href="/${next.slug}">${esc(next.h1)}</a>. ` : ''}Or start from the beginning: <a href="/">how a mechanical watch works</a>, the whole movement from crown to hands.</p>`,
    contents(r.slug), FOOT,
  ].filter(Boolean).join('\n')
}

const PAGES = [
  {
    file: 'index.html', url: `${SITE}/`, og: `${SITE}/og.jpg`,
    title: 'How a Mechanical Watch Works: An Interactive 3D Explanation',
    description: 'Scroll through a mechanical watch in 3D: mainspring, gear train, escapement, balance wheel and hands, explained part by part. Then take the movement apart yourself.',
    h1: 'How a mechanical watch works',
    intro: [
      'A mechanical watch keeps time with no battery and no electronics. A coiled spring stores energy, a train of gears carries it, an escapement releases it in equal pieces, and a balance wheel swinging on a hairspring decides how long each piece lasts.',
      'This page explains every part of that chain on an interactive 3D model of a complete hand-wound movement, Calibre G-01: 48 parts, 17 jewels, 18,000 beats an hour. Scroll to follow the energy from the crown to the hands, then explore the movement freely: pick any part, explode the watch, slow time down and watch the escapement work.',
    ],
    partsTitle: 'Every part of the watch and what it does',
    about: ['Mechanical watch', 'Watch movement', 'Escapement', 'Balance wheel', 'Mainspring', 'Horology'],
  },
]
PAGES[0].html = fullArticle(PAGES[0])
for (const r of ROUTES) {
  PAGES.push({
    file: `${r.slug}.html`, url: `${SITE}/${r.slug}`, og: `${SITE}/og.jpg`,
    title: r.title, description: r.description, html: chapterArticle(r),
    about: [r.h1.replace(/^(How|What) /, ''), 'Mechanical watch', 'Watch movement', 'Horology'],
    partOf: `${SITE}/`,
  })
}

const COVER = '<div aria-hidden="true" style="position:fixed;inset:0;background:#0e0c0a;z-index:1"></div>'
// With scripts on, the article sits behind the app (which draws the same story) instead of under it.
const CSS = '<style>html:not(.js) .cover{display:none}.js #seo{position:absolute;top:0;left:0;right:0;height:100vh;overflow:hidden;z-index:-1}#seo a{color:#c9a961}#seo h1{font-size:2.2rem;line-height:1.2;margin:.6em 0}#seo h2{font-size:1.5rem;margin:1.6em 0 .4em}#seo h3,#seo h4,#seo dt{font-weight:bold;margin:1em 0 .2em}#seo p{margin:.7em 0}#seo ol{list-style:decimal;padding-left:1.5em}</style>'
const STYLE = 'max-width:44rem;margin:0 auto;padding:3rem 1.5rem;color:#e9e2d3;background:#0e0c0a;font:1.05rem/1.7 Georgia,serif'
const shell = fs.readFileSync(path.join(DIST, 'index.html'), 'utf8')
if (shell.includes('id="seo"')) throw new Error('dist is already prerendered: run `npm run build`, not this script alone')
let words = 0
for (const pg of PAGES) {
  const art = pg.html
  words += art.replace(/<[^>]+>/g, ' ').split(/\s+/).length
  const ld = {
    '@context': 'https://schema.org', '@type': ['Article', 'LearningResource'],
    headline: pg.title, name: pg.title, description: pg.description, url: pg.url, image: pg.og,
    inLanguage: 'en', isAccessibleForFree: true, learningResourceType: 'Interactive 3D explanation',
    datePublished: '2026-12-07', dateModified: TODAY,
    author: { '@type': 'Person', name: 'William Gerstung', url: 'https://willgerstung.com' },
    about: pg.about.map((name) => ({ '@type': 'Thing', name })),
    license: 'https://opensource.org/licenses/MIT', codeRepository: REPO,
    mainEntityOfPage: pg.url,
    ...(pg.partOf ? { isPartOf: { '@type': 'Article', url: pg.partOf } } : {}),
  }
  const head = [
    `<title>${esc(pg.title)}</title>`,
    `<meta name="description" content="${esc(pg.description)}" />`,
    `<link rel="canonical" href="${pg.url}" />`,
    `<meta name="author" content="William Gerstung" />`,
    `<meta name="theme-color" content="#0e0c0a" />`,
    `<meta property="og:type" content="article" />`,
    `<meta property="og:site_name" content="Escapement" />`,
    `<meta property="og:title" content="${esc(pg.title)}" />`,
    `<meta property="og:description" content="${esc(pg.description)}" />`,
    `<meta property="og:url" content="${pg.url}" />`,
    `<meta property="og:image" content="${pg.og}" />`,
    `<meta property="og:image:width" content="1200" />`,
    `<meta property="og:image:height" content="630" />`,
    `<meta name="twitter:card" content="summary_large_image" />`,
    `<meta name="twitter:title" content="${esc(pg.title)}" />`,
    `<meta name="twitter:description" content="${esc(pg.description)}" />`,
    `<meta name="twitter:image" content="${pg.og}" />`,
    `<script type="application/ld+json">${JSON.stringify(ld).replace(/</g, '\\u003c')}</script>`,
  ].join('\n    ')
  let html = shell.replace(/<title>[\s\S]*?<\/title>/, head)
  if (!html.includes(pg.description.slice(0, 20))) throw new Error('head not injected')
  html = html.replace('</head>', `  ${CSS}\n  </head>`)
  html = html.replace('<div id="root"></div>', `<div id="seo"><article style="${STYLE}">\n${art}\n</article></div>\n    <div id="root">${COVER.replace('<div ', '<div class="cover" ')}</div>`)
  if (!html.includes('<article')) throw new Error('article not injected')
  const out = path.join(DIST, pg.file)
  fs.mkdirSync(path.dirname(out), { recursive: true })
  fs.writeFileSync(out, html)
}
fs.writeFileSync(path.join(DIST, 'sitemap.xml'), `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${PAGES.map((p) => `  <url><loc>${p.url}</loc><lastmod>${TODAY}</lastmod></url>`).join('\n')}\n</urlset>\n`)
fs.writeFileSync(path.join(DIST, 'robots.txt'), `User-agent: *\nAllow: /\n\nSitemap: ${SITE}/sitemap.xml\n`)
console.log(`[prerender] ${PAGES.length} pages, ~${words} words of crawlable text, sitemap.xml, robots.txt`)
