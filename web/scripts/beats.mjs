#!/usr/bin/env node
// Full-app screenshots (UI + canvas) of story beats:  node scripts/beats.mjs 0,5,10|all  [outDir] [w] [h] [--path /tourbillon]
import { chromium } from 'playwright'
import fs from 'node:fs'
const argv = process.argv.slice(2)
const pi = argv.indexOf('--path')
const PATH = pi >= 0 ? argv.splice(pi, 2)[1] : '/'
const BASE = new URL(PATH, 'http://127.0.0.1:5183/').href
const out = argv[1] ?? '../review/beats'
const W = Number(argv[2] ?? 1440), H = Number(argv[3] ?? 900)
fs.mkdirSync(out, { recursive: true })
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--ignore-gpu-blocklist', '--use-angle=metal'] })
const page = await browser.newPage({ viewport: { width: W, height: H } })
const errs = []
page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()) })
page.on('pageerror', (e) => errs.push(String(e)))
let beats = (argv[0] ?? '0') === 'all' ? null : (argv[0] ?? '0').split(',').map(Number)
if (!beats) {
  await page.goto(`${BASE}?skipload`)
  await page.waitForFunction(() => window.__watch?.telemetry.loaded === 1, null, { timeout: 60000 })
  const n = await page.evaluate(() => document.querySelectorAll('[data-beat]').length)
  beats = Array.from({ length: n }, (_, i) => i)
}
for (const b of beats) {
  await page.goto(`${BASE}?skipload&beat=${b}`)
  await page.waitForFunction(() => window.__watch?.telemetry.loaded === 1, null, { timeout: 60000 })
  await page.waitForTimeout(3500)
  await page.screenshot({ path: `${out}/beat${String(b).padStart(2, '0')}.png` })
}
console.log('errors:', errs.length, errs.slice(0, 5))
await browser.close()
