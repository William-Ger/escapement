#!/usr/bin/env node
/**
 * Post-build: write real, crawlable HTML into the built pages.
 *
 * The app is a WebGL scene driven by JavaScript, so without this a crawler (or a reader with
 * scripts off) gets an empty page. This script loads the same content modules the app renders
 * (chapter copy and per-part copy for each calibre) and writes, for each page:
 *   - the whole explanation as a semantic <article> inside #root (React replaces it on mount;
 *     a dark cover keeps it from flashing while the app loads)
 *   - title, description, canonical, Open Graph / Twitter card, JSON-LD
 * plus dist/tourbillon/index.html, sitemap.xml and robots.txt.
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
const { G01_CHAPTERS } = await load('/src/content/g01/chapters.ts')
const { G02_CHAPTERS } = await load('/src/content/g02/chapters.ts')
const { G01_COPY, G01_SYSTEMS } = await load('/src/content/g01/parts.ts')
const { G02_COPY, G02_SYSTEMS } = await load('/src/content/g02/parts.ts')
const { G01_PARTS } = await load('/src/data/parts.g01.ts')
const { G02_PARTS } = await load('/src/data/parts.g02.ts')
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

function article(page, chapters, systems, parts, copy) {
  const out = [`<h1>${esc(page.h1)}</h1>`, ...page.intro.map((t) => `<p>${t}</p>`)]
  out.push(`<nav aria-label="Contents"><ol>${chapters.filter((c) => c.title).map((c) => `<li><a href="#${esc(c.id)}">${esc(c.title)}</a></li>`).join('')}<li><a href="#parts">${esc(page.partsTitle)}</a></li></ol></nav>`)
  for (const ch of chapters) {
    const body = ch.beats.flatMap((b) => b.blocks.map(blockHtml)).filter(Boolean).join('\n')
    if (!body) continue
    out.push(`<section id="${esc(ch.id)}"><h2>${esc(ch.title)}</h2>\n${body}</section>`)
  }
  out.push(`<section id="parts"><h2>${esc(page.partsTitle)}</h2>`)
  for (const sys of systems) {
    const members = parts.filter((p) => sys.groups.includes(p.group) && copy[p.id])
    if (!members.length) continue
    out.push(`<h3>${esc(sys.title)}</h3>`)
    for (const p of members) {
      const c = copy[p.id]
      out.push(`<h4>${esc(c.name ?? p.label)}</h4><p>${esc(c.what)}</p>${c.numbers?.length ? `<dl>${c.numbers.map(([k, v]) => `<dt>${esc(k)}</dt><dd>${esc(v)}</dd>`).join('')}</dl>` : ''}`)
    }
  }
  out.push('</section>')
  out.push(`<footer><p>${page.footer}</p><p>The 3D model, every part and this site are open source (MIT): <a href="${REPO}">${REPO}</a>. By William Gerstung.</p></footer>`)
  return out.join('\n')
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
    footer: `See also: <a href="${SITE}/tourbillon">how a tourbillon works</a>, the same movement as an open-worked skeleton, with its regulator in a rotating cage.`,
    chapters: G01_CHAPTERS, systems: G01_SYSTEMS, parts: G01_PARTS, copy: G01_COPY,
    about: ['Mechanical watch', 'Watch movement', 'Escapement', 'Balance wheel', 'Mainspring', 'Horology'],
  },
  {
    file: 'tourbillon/index.html', url: `${SITE}/tourbillon`, og: `${SITE}/og-tourbillon.jpg`,
    title: 'How a Tourbillon Works: An Interactive 3D Explanation',
    description: 'See a tourbillon turn in 3D through the open dial of a skeleton watch: the cage, the fixed wheel and the escapement that rides inside it, explained step by step. Then take the movement apart yourself.',
    h1: 'How a tourbillon works',
    intro: [
      'A tourbillon is a mechanical watch whose regulator, the balance wheel, hairspring, pallet fork and escape wheel, is carried in a small cage that turns continuously, here once a minute. Abraham-Louis Breguet patented it in 1801 to average out the errors gravity causes when a watch sits on its edge.',
      'This page explains how it works on an interactive 3D model, Calibre G-02, a skeleton watch: its plate and bridges are open-worked and it has no solid dial, so the cage can be seen from the front, through an opening between four and five o’clock, turning behind a polished bar and a spoked fixed wheel. It shows what rides in the cage, why that one wheel is screwed down and never turns, and how the escape pinion rolling round it drives the escapement. Scroll through the explanation, then explore the movement freely.',
    ],
    partsTitle: 'Every part of the tourbillon movement and what it does',
    footer: `New to watch movements? Start with <a href="${SITE}/">how a mechanical watch works</a>.`,
    chapters: G02_CHAPTERS, systems: G02_SYSTEMS, parts: G02_PARTS, copy: G02_COPY,
    about: ['Tourbillon', 'Mechanical watch', 'Escapement', 'Abraham-Louis Breguet', 'Horology'],
  },
]

const COVER = '<div aria-hidden="true" style="position:fixed;inset:0;background:#0e0c0a;z-index:1"></div>'
const STYLE = 'max-width:44rem;margin:0 auto;padding:3rem 1.5rem;color:#e9e2d3;background:#0e0c0a;font:1.05rem/1.7 Georgia,serif'
const shell = fs.readFileSync(path.join(DIST, 'index.html'), 'utf8')
let words = 0
for (const pg of PAGES) {
  const art = article(pg, pg.chapters, pg.systems, pg.parts, pg.copy)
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
  html = html.replace('<div id="root"></div>', `<div id="root"><article style="${STYLE}">\n${art}\n</article>${COVER}</div>`)
  if (!html.includes('<article')) throw new Error('article not injected')
  const out = path.join(DIST, pg.file)
  fs.mkdirSync(path.dirname(out), { recursive: true })
  fs.writeFileSync(out, html)
}
fs.writeFileSync(path.join(DIST, 'sitemap.xml'), `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${PAGES.map((p) => `  <url><loc>${p.url}</loc><lastmod>${TODAY}</lastmod></url>`).join('\n')}\n</urlset>\n`)
fs.writeFileSync(path.join(DIST, 'robots.txt'), `User-agent: *\nAllow: /\n\nSitemap: ${SITE}/sitemap.xml\n`)
console.log(`[prerender] ${PAGES.length} pages, ~${words} words of crawlable text, sitemap.xml, robots.txt`)
