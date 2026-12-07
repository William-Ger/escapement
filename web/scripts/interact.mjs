#!/usr/bin/env node
/**
 * Interaction + adaptive-quality check with real input (no pinned DPR).
 *
 *   node scripts/interact.mjs [--w 1440 --h 900 --dpr 2] [--url http://127.0.0.1:5183/] [--out dir]
 *
 * 1. adaptive: loads unpinned at the device scale factor, samples engine.dpr + telemetry.fps for ~12 s
 * 2. story mode: a wheel event over the canvas must scroll the page (canvas passes pointer/scroll through)
 * 3. explore mode: real mouse hover → useUI.hovered + pointer cursor; click → useUI.selected;
 *    drag → camera azimuth changes. Screenshots after the DPR drop and after selection.
 */
import { chromium } from 'playwright'
import path from 'node:path'

const args = process.argv.slice(2)
const opt = (k, d) => { const i = args.indexOf(`--${k}`); return i >= 0 ? args[i + 1] : d }
const url = opt('url', 'http://127.0.0.1:5183/')
const W = Number(opt('w', 1440)), H = Number(opt('h', 900)), DPR = Number(opt('dpr', 2))
const outDir = opt('out', 'shots')

const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--ignore-gpu-blocklist', '--use-angle=metal'] })
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: DPR })
const problems = []
page.on('console', (m) => { if (['error', 'warning'].includes(m.type())) problems.push(`[${m.type()}] ${m.text()}`) })
page.on('pageerror', (e) => problems.push(`[pageerror] ${e.message}`))
const ok = (cond, msg) => console.log(`${cond ? 'PASS' : 'FAIL'}  ${msg}`)
const wait = (ms) => page.waitForTimeout(ms)

await page.goto(url, { waitUntil: 'domcontentloaded' })
await page.waitForFunction(() => window.__watch?.telemetry?.loaded === 1, null, { timeout: 180000, polling: 250 })

// 1. adaptive quality
const samples = []
for (let i = 0; i < 12; i++) {
  await wait(1000)
  samples.push(await page.evaluate(() => ({ dpr: window.__watch.engine.dpr, fps: window.__watch.telemetry.fps })))
}
console.log('adaptive samples (dpr@fps):', samples.map((s) => `${s.dpr}@${s.fps}`).join(' '))
const last = samples.at(-1)
ok(last.fps >= 55, `settled at dpr ${last.dpr}, ${last.fps} fps`)
await page.screenshot({ path: path.join(outDir, 'adaptive.png') })

// 2. story mode: page scrolls under a wheel over the canvas
await page.evaluate(() => window.scrollTo(0, 0))
await page.mouse.move(W / 2, H / 2)
await page.mouse.wheel(0, 600)
await wait(400)
const sy = await page.evaluate(() => window.scrollY)
const pe = await page.evaluate(() => getComputedStyle(document.querySelector('[data-engine="canvas"]')).pointerEvents)
ok(sy > 0, `story: wheel scrolls page (scrollY ${sy}), canvas pointer-events ${pe}`)

// 3. explore
await page.evaluate(() => { window.scrollTo(0, 0); window.__watch.useUI.getState().setMode('explore') })
await wait(1500)
let hit = null
for (const [fx, fy] of [[0.5, 0.5], [0.45, 0.45], [0.55, 0.55], [0.5, 0.4], [0.4, 0.5], [0.6, 0.45]]) {
  await page.mouse.move(W * fx, H * fy, { steps: 4 })
  await wait(250)
  const h = await page.evaluate(() => window.__watch.useUI.getState().hovered)
  if (h) { hit = [W * fx, H * fy, h]; break }
}
const cursor = await page.evaluate(() => document.querySelector('[data-engine="canvas"] canvas')?.style.cursor)
ok(!!hit, `explore: hover → ${hit?.[2] ?? 'nothing'}, cursor '${cursor}'`)
if (hit) {
  await page.mouse.click(hit[0], hit[1])
  await wait(1500)
  const sel = await page.evaluate(() => window.__watch.useUI.getState().selected)
  ok(sel === hit[2], `explore: click selects ${sel}`)
  await page.screenshot({ path: path.join(outDir, 'explore-select.png') })
}
const az0 = await page.evaluate(() => Math.atan2(window.__watch.engine.camera.position.x, window.__watch.engine.camera.position.z))
await page.mouse.move(W * 0.8, H * 0.8)
await page.mouse.down()
await page.mouse.move(W * 0.5, H * 0.8, { steps: 12 })
await page.mouse.up()
await wait(800)
const az1 = await page.evaluate(() => Math.atan2(window.__watch.engine.camera.position.x, window.__watch.engine.camera.position.z))
ok(az0 !== az1, `explore: drag orbits (az ${Number(az0).toFixed(2)} → ${Number(az1).toFixed(2)})`)

const real = problems.filter((p) => !p.includes('THREE.Clock'))
ok(real.length === 0, `console clean${real.length ? ': ' + real.slice(0, 5).join(' | ') : ''}`)
await browser.close()
