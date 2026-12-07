#!/usr/bin/env node
/**
 * Screenshot harness for the 3D engine.
 *
 *   node scripts/shot.mjs --pose '{"cam":{"el":90,"dist":90}}' --out shots/hero.png
 *
 * Options
 *   --pose <json>     partial Pose, deep-merged into defaultPose()
 *   --out <png>       output path (default shots/shot.png); several --t values → <out>-<i>.png
 *   --t <s>[,<s>...]  pin simTime (seconds) for reproducible instants
 *   --w/--h <px>      viewport (default 1280×800);  --dpr <n> device scale factor (default 1)
 *   --clean           hide everything except the engine canvas and its labels (default on; --ui to keep)
 *   --explore         switch the UI store to explore mode
 *   --fps <s>         after settling, measure uncapped fps for <s> seconds
 *   --url <url>       dev server (default http://127.0.0.1:5183/)
 *   --path <p>        calibre page on that server: / (G-01, default) or /tourbillon (G-02)
 *   --swiftshader     force software GL (no GPU)
 *   --batch <json>    file with [{ "out": "a.png", "pose": {...}, "t": 0.13 }, ...] rendered in one page load
 */
import { chromium } from 'playwright'
import fs from 'node:fs'
import path from 'node:path'

const args = process.argv.slice(2)
const opt = (k, d) => { const i = args.indexOf(`--${k}`); return i >= 0 ? args[i + 1] : d }
const flag = (k) => args.includes(`--${k}`)

const url = new URL(opt('path', '/'), opt('url', 'http://127.0.0.1:5183/')).href
const W = Number(opt('w', 1280)), H = Number(opt('h', 800)), DPR = Number(opt('dpr', 1))
const out = opt('out', 'shots/shot.png')
const pose = JSON.parse(opt('pose', '{}'))
const times = opt('t', null)?.split(',').map(Number) ?? [null]
const fpsSecs = Number(opt('fps', 0))
const clean = !flag('ui')

const launchArgs = ['--ignore-gpu-blocklist', '--enable-gpu-rasterization', '--use-angle=metal']
if (fpsSecs) launchArgs.push('--disable-frame-rate-limit', '--disable-gpu-vsync')
if (flag('swiftshader')) launchArgs.push('--use-angle=swiftshader', '--enable-unsafe-swiftshader')

let browser
try { browser = await chromium.launch({ channel: 'chrome', headless: true, args: launchArgs }) }
catch { browser = await chromium.launch({ headless: true, args: launchArgs }) }
const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: DPR })
const problems = []
page.on('console', (m) => {
  const t = m.type()
  if (t === 'error' || t === 'warning') problems.push(`[${t}] ${m.text()}`)
  else if (t === 'info' && m.text().includes('escapement')) console.log(m.text())
})
page.on('pageerror', (e) => problems.push(`[pageerror] ${e.message}`))

const t0 = Date.now()
await page.goto(`${url}?dpr=${DPR}${opt("query", "") ? "&" + opt("query", "") : ""}`, { waitUntil: 'domcontentloaded' })
await page.waitForFunction(() => window.__watch?.telemetry?.loaded === 1, null, { timeout: 180000, polling: 250 })
const gpu = await page.evaluate(() => window.__watch.engine.gpu)
const timings = await page.evaluate(() => window.__watch.engine.timings)
console.log(`loaded in ${((Date.now() - t0) / 1000).toFixed(1)} s  gpu: ${gpu}  ${JSON.stringify(timings)}`)

if (clean) await page.addStyleTag({ content: 'body *{visibility:hidden!important} [data-engine],[data-engine] *{visibility:visible!important}' })
if (flag('explore')) await page.evaluate(() => window.__watch.useUI.getState().setMode('explore'))

const jobs = opt('batch', null)
  ? JSON.parse(fs.readFileSync(opt('batch'), 'utf8'))
  : times.map((t, i) => ({ out: times.length > 1 ? out.replace(/\.png$/, `-${i}.png`) : out, pose, t }))

const setPose = (p) => page.evaluate((p) => {
  const w = window.__watch
  const merge = (a, b) => {
    if (b === null || typeof b !== 'object' || Array.isArray(b)) return b
    const o = { ...a }
    for (const k of Object.keys(b)) o[k] = merge(a?.[k], b[k])
    return o
  }
  w.engine.override = merge(w.defaultPose(), p)
}, p)

for (const job of jobs) {
  const t = job.t ?? null
  fs.mkdirSync(path.dirname(path.resolve(job.out)), { recursive: true })
  await setPose(job.pose ?? {})
  await page.evaluate((h) => { window.__watch.engine.hide = new Set(h) }, job.hide ?? [])
  await page.evaluate((tt) => window.__watch.engine.pin(tt), t)
  // wait for the damping to settle (several consecutive settled frames), then a few more frames
  const f0 = await page.evaluate(() => window.__watch.engine.frame)
  await page.waitForFunction((f0) => {
    const e = window.__watch.engine
    if (e.frame === e.__f) return false // count engine frames, not polls
    e.__f = e.frame
    e.__n = e.settled && e.frame > f0 + 3 ? (e.__n ?? 0) + 1 : 0
    return e.__n > 30
  }, f0, { timeout: 30000, polling: 50 }).catch(async () => console.log('warning: pose did not settle in 30 s; worst field', await page.evaluate(() => { const r = window.__watch.engine.rig; return [r.errField, r.cur[3], window.__watch.engine.override.cam.az, r.settled, window.__watch.engine.frame] })))
  await page.evaluate(() => new Promise((r) => { let n = 0; const f = () => (++n > 10 ? r() : requestAnimationFrame(f)); f() }))
  const file = job.out
  await page.screenshot({ path: file })
  console.log(`saved ${file}${t !== null ? `  (simTime ${t})` : ''}`)
}

if (fpsSecs) {
  await page.evaluate(() => window.__watch.engine.pin(null))
  const r = await page.evaluate((secs) => new Promise((res) => {
    let n = 0; const s = performance.now(); const times = []
    let last = s
    const f = (now) => {
      n++; times.push(now - last); last = now
      if (now - s < secs * 1000) requestAnimationFrame(f)
      else {
        times.sort((a, b) => a - b)
        res({ fps: n / ((now - s) / 1000), p95ms: times[Math.floor(times.length * 0.95)], dpr: window.__watch.engine.dpr })
      }
    }
    requestAnimationFrame(f)
  }), fpsSecs)
  console.log(`fps ${r.fps.toFixed(1)}  p95 frame ${r.p95ms.toFixed(1)} ms  dpr ${r.dpr}  (${W}×${H} @${DPR}, gpu ${gpu})`)
}

if (problems.length) { console.log(`console problems (${problems.length}):`); for (const p of [...new Set(problems)].slice(0, 30)) console.log('  ' + p) }
else console.log('console clean')
await browser.close()
