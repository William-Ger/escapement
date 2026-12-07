#!/usr/bin/env node
// Cold load, real wheel scroll top to bottom at DPR 2; one frame per chapter.  node scripts/scrollrun.mjs [outDir] [--path /tourbillon]
import { chromium } from 'playwright'
import fs from 'node:fs'
const argv = process.argv.slice(2)
const pi = argv.indexOf('--path')
const PATH = pi >= 0 ? argv.splice(pi, 2)[1] : '/'
const out = argv[0] ?? '../review/verify'
fs.mkdirSync(out, { recursive: true })
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--ignore-gpu-blocklist', '--use-angle=metal'] })
const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 })
const page = await ctx.newPage()
const errs = []
page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()) })
page.on('pageerror', (e) => errs.push(String(e)))
await page.goto(new URL(PATH, 'http://127.0.0.1:5183/').href)
await page.waitForFunction(() => window.__watch?.telemetry.loaded === 1, null, { timeout: 90000 })
await page.waitForTimeout(3000)
await page.mouse.move(700, 450)
const H = await page.evaluate(() => document.documentElement.scrollHeight)
const seen = {}
let last = -1, stuck = 0
for (let i = 0; i < 1200; i++) {
  await page.mouse.wheel(0, 240)
  await page.waitForTimeout(60)
  const st = await page.evaluate(() => ({ y: Math.round(window.scrollY), ch: window.__watch.useUI.getState().chapter, mode: window.__watch.useUI.getState().mode, vis: window.__watch.engine.parts.parts.filter((n) => n.root.visible).length }))
  if (!(st.ch in seen)) {
    await page.waitForTimeout(1500)
    await page.screenshot({ path: `${out}/run-ch${String(st.ch).padStart(2, '0')}.jpg`, type: 'jpeg', quality: 80 })
    seen[st.ch] = { y: st.y, visibleParts: st.vis }
  }
  stuck = st.y === last ? stuck + 1 : 0
  last = st.y
  if (stuck > 25 || st.mode === 'explore') break
}
const end = await page.evaluate(() => ({ y: Math.round(window.scrollY), mode: window.__watch.useUI.getState().mode, fps: window.__watch.telemetry.fps, dpr: window.__watch.engine.camera ? document.querySelector('canvas').width / document.querySelector('canvas').clientWidth : 0 }))
console.log(JSON.stringify({ path: PATH, pageHeight: H, seen, end }, null, 0))
console.log('console errors:', errs.length, errs.slice(0, 5))
await browser.close()
