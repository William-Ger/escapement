#!/usr/bin/env node
// Full-app screenshots (UI + canvas) of story beats:  node scripts/beats.mjs 0,5,10  [outDir] [w] [h]
import { chromium } from 'playwright'
import fs from 'node:fs'
const beats = (process.argv[2] ?? '0').split(',').map(Number)
const out = process.argv[3] ?? '../review/beats'
const W = Number(process.argv[4] ?? 1440), H = Number(process.argv[5] ?? 900)
fs.mkdirSync(out, { recursive: true })
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--ignore-gpu-blocklist', '--use-angle=metal'] })
const page = await browser.newPage({ viewport: { width: W, height: H } })
const errs = []
page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()) })
page.on('pageerror', (e) => errs.push(String(e)))
for (const b of beats) {
  await page.goto(`http://127.0.0.1:5183/?skipload&beat=${b}`)
  await page.waitForFunction(() => window.__watch?.telemetry.loaded === 1, null, { timeout: 60000 })
  await page.waitForTimeout(3500)
  await page.screenshot({ path: `${out}/beat${String(b).padStart(2, '0')}.png` })
}
console.log('errors:', errs.length, errs.slice(0, 5))
await browser.close()
