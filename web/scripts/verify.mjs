#!/usr/bin/env node
// End-to-end check on a cold load: real wheel scroll down and up at DPR 2, explore mode entered
// mid-story, and motion probes (winding, setting, train).  node scripts/verify.mjs [outDir]
import { chromium } from 'playwright'
import fs from 'node:fs'
const out = process.argv[2] ?? '../review/verify'
fs.mkdirSync(out, { recursive: true })
const URL = 'http://127.0.0.1:5183/'
const browser = await chromium.launch({ channel: 'chrome', headless: true, args: ['--ignore-gpu-blocklist', '--use-angle=metal'] })
const errs = []
const open = async (url, dpr = 1) => {
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: dpr })
  const page = await ctx.newPage()
  page.on('console', (m) => { if (m.type() === 'error') errs.push(m.text()) })
  page.on('pageerror', (e) => errs.push(String(e)))
  await page.goto(url)
  await page.waitForFunction(() => window.__watch?.telemetry.loaded === 1, null, { timeout: 90000 })
  return page
}
const visible = (page) => page.evaluate(() => {
  const ps = window.__watch.engine.parts.parts
  return { total: ps.length, hidden: ps.filter((n) => !n.root.visible).map((n) => n.def.id) }
})
const angle = (page, id) => page.evaluate((id) => {
  const n = window.__watch.engine.parts.parts.find((n) => n.def.id === id)
  const q = n.pivot.quaternion, p = n.pivot.position, r = n.root.position
  return { q: [q.x, q.y, q.z, q.w].map((v) => +v.toFixed(4)), p: [p.x + r.x, p.y + r.y, p.z + r.z].map((v) => +v.toFixed(3)) }
}, id)
const report = {}

// A. cold load, DPR 2, wait for adaptive quality to act, then a real scroll down and back
let page = await open(URL, 2)
await page.waitForTimeout(8000)
await page.screenshot({ path: `${out}/cold-dpr2.png` })
const H = await page.evaluate(() => document.documentElement.scrollHeight)
report.pageHeight = H
const chapters = new Set()
let shot = 0
await page.mouse.move(700, 450)
for (let y = 0; y < H; y += 300) {
  await page.mouse.wheel(0, 300)
  await page.waitForTimeout(90)
  chapters.add(await page.evaluate(() => window.__watch.useUI.getState().chapter))
  if (Math.floor(y / 300) % 14 === 13) { await page.waitForTimeout(1200); await page.screenshot({ path: `${out}/scroll-${String(shot++).padStart(2, '0')}.png` }) }
}
report.chaptersSeenDown = [...chapters].sort((a, b) => a - b)
report.modeAtEnd = await page.evaluate(() => window.__watch.useUI.getState().mode)
for (let y = H; y > 0; y -= 900) { await page.mouse.wheel(0, -900); await page.waitForTimeout(40) }
await page.waitForTimeout(2500)
report.chapterBackAtTop = await page.evaluate(() => window.__watch.useUI.getState().chapter)
report.hiddenAtTop = await visible(page)
await page.screenshot({ path: `${out}/back-at-top-dpr2.png` })
report.fps = await page.evaluate(() => window.__watch.telemetry.fps)
await page.context().close()

// B. explore entered mid-story from a beat with hidden parts
page = await open(URL + '?beat=27')
await page.waitForTimeout(2500)
report.hiddenInBeat27 = (await visible(page)).hidden.length
await page.evaluate(() => window.__watch.useUI.getState().setMode('explore'))
await page.waitForTimeout(3000)
report.hiddenInExplore = await visible(page)
await page.screenshot({ path: `${out}/explore-from-beat27.png` })
await page.getByRole('navigation', { name: 'Parts' }).getByText('Escape wheel', { exact: false }).first().click()
await page.waitForTimeout(2000)
report.selected = await page.evaluate(() => window.__watch.useUI.getState().selected)
await page.screenshot({ path: `${out}/explore-selected.png` })
await page.keyboard.press('Escape')
await page.getByRole('slider', { name: 'Explode all' }).focus()
for (let i = 0; i < 70; i++) await page.keyboard.press('ArrowRight')
await page.waitForTimeout(2500)
await page.screenshot({ path: `${out}/explore-exploded.png` })
for (let i = 0; i < 70; i++) await page.keyboard.press('ArrowLeft')
await page.getByRole('button', { name: /Turn over/ }).click()
await page.waitForTimeout(2500)
await page.screenshot({ path: `${out}/explore-flipped.png` })
report.flipTarget = await page.evaluate(() => window.__watch.stage.target.flip)
await page.context().close()

// C. motion probes
page = await open(URL + '?beat=17')           // winding: crown wheel -> ratchet
await page.waitForTimeout(2500)
const w0 = { wound: await page.evaluate(() => window.__watch.telemetry.wound), ratchet: await angle(page, 'ratchet_wheel'), crownWheel: await angle(page, 'crown_wheel'), pinion: await angle(page, 'winding_pinion') }
await page.waitForTimeout(700)
const w1 = { wound: await page.evaluate(() => window.__watch.telemetry.wound), ratchet: await angle(page, 'ratchet_wheel'), crownWheel: await angle(page, 'crown_wheel'), pinion: await angle(page, 'winding_pinion') }
report.winding = { crownTurn: await page.evaluate(() => window.__watch.stage.target.crownTurn), before: w0, after: w1 }
await page.goto(URL + '?beat=45'); await page.waitForFunction(() => window.__watch?.telemetry.loaded === 1); await page.waitForTimeout(2500)
const k0 = { lever: await angle(page, 'setting_lever'), yoke: await angle(page, 'yoke'), sliding: await angle(page, 'sliding_pinion') }
await page.goto(URL + '?beat=48'); await page.waitForFunction(() => window.__watch?.telemetry.loaded === 1); await page.waitForTimeout(2500)
const pose48 = await page.evaluate(() => ({ crownOut: window.__watch.stage.target.crownOut, crownTurn: window.__watch.stage.target.crownTurn }))
const k1 = { lever: await angle(page, 'setting_lever'), yoke: await angle(page, 'yoke'), sliding: await angle(page, 'sliding_pinion'), minute: await angle(page, 'hand_minute'), disp: await page.evaluate(() => window.__watch.telemetry.displaySeconds) }
await page.waitForTimeout(700)
const k2 = { minute: await angle(page, 'hand_minute'), disp: await page.evaluate(() => window.__watch.telemetry.displaySeconds), minuteWheel: await angle(page, 'minute_wheel') }
report.setting = { windState: k0, pose48, setState: k1, later: k2 }
console.log(JSON.stringify(report, null, 1))
console.log('console errors:', errs.length, errs.slice(0, 6))
await browser.close()
