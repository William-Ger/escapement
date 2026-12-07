#!/usr/bin/env node
// Contact sheets from a folder of PNGs:  node scripts/sheet.mjs <dir> [perSheet=9] [cols=3]
import { chromium } from 'playwright'
import fs from 'node:fs'
import path from 'node:path'
const dir = path.resolve(process.argv[2]); const per = Number(process.argv[3] ?? 9); const cols = Number(process.argv[4] ?? 3)
const files = fs.readdirSync(dir).filter((f) => /^beat.*\.png$/.test(f)).sort()
const browser = await chromium.launch({ channel: 'chrome' })
const page = await browser.newPage({ viewport: { width: 640 * cols, height: 400 * Math.ceil(per / cols) } })
for (let s = 0; s < files.length; s += per) {
  const html = `<body style="margin:0;background:#000;display:grid;grid-template-columns:repeat(${cols},640px)">` +
    files.slice(s, s + per).map((f) => `<div style="position:relative"><img src="file://${dir}/${f}" width=640 height=400><b style="position:absolute;left:4px;top:2px;color:#0f0;font:14px monospace">${f}</b></div>`).join('')
  const tmp = path.join(dir, '_sheet.html'); fs.writeFileSync(tmp, html)
  await page.goto('file://' + tmp); await page.waitForLoadState('networkidle')
  await page.screenshot({ path: path.join(dir, `sheet${s / per}.jpg`), quality: 82, type: 'jpeg' })
}
await browser.close()
