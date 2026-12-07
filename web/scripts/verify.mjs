#!/usr/bin/env node
// End-to-end check on a cold load: real wheel scroll down and up at DPR 2, explore mode entered
// mid-story, and motion probes (G-01: winding, setting, train; G-02: the cage carrier).
//   node scripts/verify.mjs [outDir] [--path /tourbillon]
import { chromium } from 'playwright'
import fs from 'node:fs'
const argv = process.argv.slice(2)
const pi = argv.indexOf('--path')
const PATH = pi >= 0 ? argv.splice(pi, 2)[1] : '/'
const G02 = PATH.replace(/\/+$/, '') === '/tourbillon'
const out = argv[0] ?? '../review/verify'
fs.mkdirSync(out, { recursive: true })
const URL = new globalThis.URL(PATH, 'http://127.0.0.1:5183/').href
/** a beat with parts hidden, to enter explore from */
const MID_BEAT = G02 ? 6 : 27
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
page = await open(URL + `?beat=${MID_BEAT}`)
await page.waitForTimeout(2500)
report[`hiddenInBeat${MID_BEAT}`] = (await visible(page)).hidden.length
await page.evaluate(() => window.__watch.useUI.getState().setMode('explore'))
await page.waitForTimeout(3000)
report.hiddenInExplore = await visible(page)
await page.screenshot({ path: `${out}/explore-from-beat${MID_BEAT}.png` })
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

if (G02) {
  // C (G-02). the cage carrier: the escape arbor rides at cageXY + R(θc)·escapeXY, its own angle is
  // the cage-frame escape angle, its label anchor follows it, and it can be picked while it moves
  page = await open(URL + '?explore')
  await page.waitForTimeout(2500)
  // G-02 explore opens on the dial: pick the open-worked minute hand near its lume
  report.exploreFlip = await page.evaluate(() => window.__watch.stage.target.flip)
  const handPick = async (id) => {
    const xy = await page.evaluate((id) => {
      const e = window.__watch.engine, n = e.parts.byId.get(id), cam = e.camera
      const V = n.pivot.position.constructor
      const axis = n.pivot.getWorldPosition(new V())
      let far = null, best = -1
      n.pivot.traverse((o) => {
        const g = o.geometry; if (!g || !o.isMesh) return
        const a = g.attributes.position, v = new V()
        for (let i = 0; i < a.count; i += 3) {
          v.fromBufferAttribute(a, i); o.localToWorld(v)
          const d = Math.hypot(v.x - axis.x, v.z - axis.z); if (d > best) { best = d; far = v.clone() }
        }
      })
      const p = axis.clone().lerp(far, 0.84).project(cam)
      return [(p.x * 0.5 + 0.5) * innerWidth, (-p.y * 0.5 + 0.5) * innerHeight]
    }, id)
    await page.evaluate(() => window.__watch.useUI.getState().select(null))
    await page.mouse.click(xy[0], xy[1])
    await page.waitForTimeout(600)
    return { id, at: xy.map(Math.round), picked: await page.evaluate(() => window.__watch.useUI.getState().selected) }
  }
  report.handPicks = [await handPick('hand_minute'), await handPick('hand_hour')]
  await page.screenshot({ path: `${out}/explore-hand-g02.png` })
  await page.evaluate(() => window.__watch.useUI.getState().select(null))
  await page.getByRole('button', { name: /Turn over/ }).click()
  await page.waitForTimeout(2500)
  const probe = (t) => page.evaluate(async (t) => {
    const w = window.__watch, e = w.engine
    e.pin(t)
    await new Promise((r) => { let n = 0; const f = () => (++n > 4 ? r() : requestAnimationFrame(f)); f() })
    const rig = e.rig, n = e.parts.byId.get('escape_wheel'), c = e.meta.cage
    const spin = rig.spinG
    const wp = n.pivot.getWorldPosition(new n.pivot.position.constructor())
    const lp = spin.worldToLocal(wp.clone())
    const th = rig.sim.out.cage
    const want = [c.cageXY[0] + Math.cos(th) * c.escapeXY[0] - Math.sin(th) * c.escapeXY[1], c.cageXY[1] + Math.sin(th) * c.escapeXY[0] + Math.cos(th) * c.escapeXY[1]]
    const lab = spin.worldToLocal(rig.partCenter('escape_wheel', wp.clone()))
    return { t, cageDeg: +(th * 180 / Math.PI).toFixed(4), pivotMM: [+lp.x.toFixed(4), +(-lp.z).toFixed(4)], wantMM: want.map((v) => +v.toFixed(4)),
      labelMM: [+lab.x.toFixed(4), +(-lab.z).toFixed(4)], pivotAngleDeg: +(n.pivot.rotation.y * 180 / Math.PI).toFixed(4), simEscapeDeg: +(rig.sim.out.angle.escape_wheel * 180 / Math.PI).toFixed(4),
      carrierDeg: +(n.carrier.rotation.y * 180 / Math.PI).toFixed(4), source: e.meta.sources, fellBack: e.parts.fellBack, missing: e.parts.missing }
  }, t)
  report.carrier = [await probe(12.3), await probe(31.7)]
  report.carrierError = report.carrier.map((p) => Math.hypot(p.pivotMM[0] - p.wantMM[0], p.pivotMM[1] - p.wantMM[1]))
  // pick the escape wheel on screen with the cage turned so the wheel faces the movement centre (clear
  // of the caseback ring): a point on its rim, away from the balance
  const c0 = (await probe(0)).cageDeg
  const toward = Math.atan2(8.6, -9.2) * 180 / Math.PI - Math.atan2(1.9132, -3.3095) * 180 / Math.PI
  report.pick = await probe(((((toward - c0) % 360) + 360) % 360) / 6)
  const xy = await page.evaluate(() => {
    const e = window.__watch.engine, n = e.parts.byId.get('escape_wheel'), cam = e.camera
    const p = n.pivot.localToWorld(new n.pivot.position.constructor(0, -1.75, 0))
    const q = n.pivot.getWorldPosition(new n.pivot.position.constructor()); const axis = e.rig.spinG.localToWorld(new n.pivot.position.constructor(e.meta.cage.cageXY[0], -1.75, -e.meta.cage.cageXY[1]))
    const out = q.clone().sub(axis).setY(0).normalize().multiplyScalar(1.15)
    p.add(out).project(cam)
    return [(p.x * 0.5 + 0.5) * innerWidth, (-p.y * 0.5 + 0.5) * innerHeight]
  })
  await page.evaluate(() => window.__watch.useUI.getState().select(null))
  await page.mouse.click(xy[0], xy[1])
  await page.waitForTimeout(600)
  report.pickedAt = xy.map(Math.round)
  report.picked = await page.evaluate(() => window.__watch.useUI.getState().selected)
  await page.screenshot({ path: `${out}/explore-picked-g02.png` })
  console.log(JSON.stringify(report, null, 1))
  console.log('console errors:', errs.length, errs.slice(0, 6))
  await browser.close()
  process.exit(0)
}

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
