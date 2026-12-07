// node scripts/sim-test.mjs : asserts the kinematics in src/three/sim.ts (rates, signs, continuity).
import { readFileSync } from 'node:fs'
import { Sim } from '../src/three/sim.ts'

const mv = JSON.parse(readFileSync(new URL('../../spec/movement.json', import.meta.url)))
const meta = {
  escapement: { forkHalfAngleDeg: 8, engageHalfAngleDeg: 25, impulseRadius: 0.9, escapePhaseDeg: 0,
    hairspring: { colletRadius: 0.55, outerRadius: 3, z: -3.3, studAngleDeg: 200, turns: 11 } },
  keyless: { windingPinionTeeth: 16, slidingPinionTeeth: 12, states: {} },
  click: { pivot: null, liftDeg: 4 }, arbors: {}, sources: [],
}
const TAU = Math.PI * 2
let fails = 0
const ok = (c, msg) => { if (!c) { fails++; console.log('FAIL', msg) } else console.log('ok  ', msg) }
const near = (a, b, tol) => Math.abs(a - b) <= tol

const clock = 10 * 3600 + 8 * 60 + 30 // 10:08:30
const sim = new Sim(mv, meta, clock)
const run = { timeScale: 1, crownOut: 0, crownTurn: 0, wound: -1 }
const a0 = { ...sim.out.angle }
// hands at load
const handTime = (ang, period) => ((-ang / TAU) * period % period + period) % period
ok(near(handTime(a0.hand_seconds, 60), 30, 1e-6), `seconds hand shows 30 s (${handTime(a0.hand_seconds, 60).toFixed(3)})`)
ok(near(handTime(a0.hand_minute, 3600), clock % 3600, 1e-6), 'minute hand shows 08:30')
ok(near(handTime(a0.hand_hour, 43200), clock % 43200, 1e-3), 'hour hand shows 10:08:30')

// rates over one hour (pinned time, evaluated at beat boundaries so the escapement is at rest)
const at = (t) => { sim.step(0, run, t); return { ...sim.out.angle, beat: sim.out.beat } }
const s0 = at(0.1), s1 = at(3600.1)
const rev = (k) => (s1[k] - s0[k]) / TAU
ok(near(rev('escape_wheel'), 3600 / 6, 1e-6), `escape +1 rev / 6 s (${rev('escape_wheel')})`)
ok(near(rev('fourth_wheel'), -60, 1e-6), `fourth −1 rev / 60 s (${rev('fourth_wheel')})`)
ok(rev('third_wheel') > 0, `third + (${rev('third_wheel').toFixed(4)})`)
ok(near(rev('center_wheel'), -1, 1e-9), `centre −1 rev / h (${rev('center_wheel')})`)
ok(near(rev('barrel'), 1 / 6.5, 1e-9), `barrel +1 rev / 6.5 h (${rev('barrel')})`)
ok(near(rev('hand_minute'), -1, 1e-9), 'minute hand −1 rev / h')
ok(near(rev('hand_hour'), -1 / 12, 1e-9), `hour hand −1/12 rev / h (${rev('hand_hour')})`)
ok(rev('minute_wheel') > 0, 'minute wheel +')
ok(rev('hour_wheel') < 0, 'hour wheel −')
ok(near(rev('hand_seconds'), -60, 1e-6), 'seconds hand −60 rev / h')

// continuity across beat boundaries and through a whole beat
let maxJump = { k: '', v: 0, t: 0 }
let prev = at(0)
for (let i = 1; i <= 40000; i++) {
  const t = i * 0.00005
  const cur = at(t)
  for (const k of ['escape_wheel', 'fourth_wheel', 'third_wheel', 'center_wheel', 'barrel', 'pallet_fork', 'balance_wheel', 'hand_seconds']) {
    const j = Math.abs(cur[k] - prev[k])
    if (j > maxJump.v) maxJump = { k, v: j, t }
  }
  prev = cur
}
ok(maxJump.v < 0.06, `no jumps over 2 s at 50 µs steps (largest ${maxJump.k} ${(maxJump.v * 180 / Math.PI).toFixed(3)}° at t=${maxJump.t.toFixed(5)})`)

// escape wheel advances exactly 12° per beat, never backwards
let back = 0; prev = at(0)
for (let i = 1; i <= 20000; i++) { const c = at(i * 0.0001); if (c.escape_wheel < prev.escape_wheel - 1e-12) back++; prev = c }
ok(back === 0, 'escape wheel never runs backwards')
const e1 = at(0.3).escape_wheel, e2 = at(0.5).escape_wheel
ok(near((e2 - e1) * 180 / Math.PI, 12, 1e-9), `12° per beat (${((e2 - e1) * 180 / Math.PI).toFixed(4)})`)
ok(near(at(1).beat, 5, 0), '5 beats per second')

// fork and balance signs: balance positive → fork negative
const q = at(0.05)
ok(q.balance_wheel > 0 && q.pallet_fork < 0, 'fork rotation = −θf·S')

// meshing: driven wheel tooth gap faces the driver's tooth
const A = mv.arbors.escape.xy, B = mv.arbors.fourth.xy
const alpha = Math.atan2(B[1] - A[1], B[0] - A[0])
const m = sim.mesh('escapePinion', 'fourthWheel', alpha) // pinion leaf pointing at the wheel
ok(near(m, alpha + Math.PI + Math.PI / 70, 1e-12), 'meshing: a tooth gap faces the driving leaf')

// winding: crown in, turning, wound rises, ratchet +, crown wheel −
const w = new Sim(mv, meta, clock)
const w0 = w.out.wound
const r0 = w.out.angle.ratchet_wheel, c0 = w.out.angle.crown_wheel
for (let i = 0; i < 60; i++) w.step(1 / 60, { timeScale: 0, crownOut: 0, crownTurn: 2, wound: -1 })
ok(w.out.wound > w0, `winding raises wound ${w0.toFixed(3)} → ${w.out.wound.toFixed(3)}`)
ok(w.out.angle.ratchet_wheel > r0 && w.out.angle.crown_wheel < c0, 'ratchet +, crown wheel −')
const hm = w.out.angle.hand_minute
// setting: crown out, hands move forwards (negative), wound unchanged
const wb = w.out.wound
for (let i = 0; i < 60; i++) w.step(1 / 60, { timeScale: 0, crownOut: 1, crownTurn: 1, wound: -1 })
ok(w.out.angle.hand_minute < hm - 1, `setting moves the minute hand forwards (${((w.out.angle.hand_minute - hm) / TAU).toFixed(3)} rev)`)
ok(near(w.out.wound, wb, 1e-9), 'setting does not wind')
ok(near(w.out.angle.hand_hour - w.out.angle.hour_wheel, w.state.hourOffset, 1e-9), 'hour hand rides the hour wheel')
// let-down
const l = new Sim(mv, meta, clock)
const lw = l.out.wound
l.step(6.5 * 3600, { timeScale: 1, crownOut: 0, crownTurn: 0, wound: -1 })
ok(near(lw - l.out.wound, 1 / 7, 1e-6), `one barrel turn lets down 1/7 (${(lw - l.out.wound).toFixed(5)})`)

// ================================================================= G-02 tourbillon (spec/G02.md)
console.log('\n-- G-02 tourbillon')
{
  const mv2 = JSON.parse(readFileSync(new URL('../../spec/movement.g02.json', import.meta.url)))
  const escG01 = JSON.parse(readFileSync(new URL('../../spec/meta/escapement.json', import.meta.url)))
  const cageFile = new URL('../../spec/meta/g02/cage.json', import.meta.url)
  const D = Math.PI / 180
  // the meta contract: spec/meta/g02/cage.json if published, else the app's fallback (src/three/meta.ts cageFallback)
  const c = mv2.cage, k = c.scale
  const al0 = Math.atan2(c.escapeXY[1], c.escapeXY[0])
  const zf = mv2.gears.fixedWheel.z, zp = mv2.gears.escapePinion.z
  let cj = {
    cageXY: mv2.keepOut.cageSwing.center, scale: k, escapeXY: c.escapeXY, palletXY: c.palletXY,
    fixedWheelPhaseDeg: (al0 + (al0 + Math.PI + Math.PI / zp - escG01.escapePhaseDeg * D) * zp / zf) / D,
    escapePhaseDeg: escG01.escapePhaseDeg, forkHalfAngleDeg: escG01.forkHalfAngleDeg, engageHalfAngleDeg: escG01.engageHalfAngleDeg,
    impulseRadius: escG01.impulseRadius * k, cageWheelPhaseDeg: 0,
    hairspring: { colletRadius: escG01.hairspring.colletRadius * k, outerRadius: escG01.hairspring.outerRadius * k, z: c.zLevels.hairspring, studAngleDeg: escG01.hairspring.studAngleDeg, turns: escG01.hairspring.turns },
  }
  let source = 'fallback from spec/movement.g02.json'
  try { cj = { ...cj, ...JSON.parse(readFileSync(cageFile)) }; source = 'spec/meta/g02/cage.json' } catch { /* not published yet */ }
  console.log(`cage meta: ${source}`)
  const meta2 = {
    escapement: { forkHalfAngleDeg: cj.forkHalfAngleDeg, engageHalfAngleDeg: cj.engageHalfAngleDeg, impulseRadius: cj.impulseRadius, escapePhaseDeg: cj.escapePhaseDeg, hairspring: cj.hairspring },
    keyless: meta.keyless, click: meta.click, arbors: { cage: cj.cageXY }, sources: [],
    cage: { cageXY: cj.cageXY, scale: cj.scale, escapeXY: cj.escapeXY, palletXY: cj.palletXY, fixedWheelPhaseDeg: cj.fixedWheelPhaseDeg, cageWheelPhaseDeg: cj.cageWheelPhaseDeg, parts: {}, published: false },
  }
  const g = new Sim(mv2, meta2, clock)
  const b0 = { ...g.out.angle }
  ok(near(handTime(b0.hand_seconds, 60), 30, 1e-6), `G-02 seconds hand shows 30 s at load (${handTime(b0.hand_seconds, 60).toFixed(3)})`)
  ok(near(handTime(b0.hand_minute, 3600), clock % 3600, 1e-6), 'G-02 minute hand shows 08:30')
  const st = (t) => { g.step(0, run, t); return { ...g.out.angle, cage: g.out.cage, beat: g.out.beat } }
  // whole minute and whole hour, at beat boundaries (escapement at rest)
  const m0 = st(0.1), m1 = st(60.1)
  const dCage = (m1.cage - m0.cage) / TAU
  ok(near(dCage, 1, 1e-9), `cage turns +360° in 60 s, anticlockwise from the dial (${(dCage * 360).toFixed(6)}°)`)
  const p0 = st(0.3).cage, p1 = st(0.5).cage
  ok(near((p1 - p0) / D, 1.2, 1e-9), `cage 1.2° per beat (${((p1 - p0) / D).toFixed(6)}°)`)
  const dEsc = (m1.escape_wheel - m0.escape_wheel) / TAU
  ok(near(dEsc / dCage, 10, 1e-9), `escape wheel: 10 turns relative to the cage per cage turn (${(dEsc / dCage).toFixed(6)})`)
  const dWorld = dEsc + dCage
  ok(near(dWorld, 11, 1e-9), `escape wheel world: 11 turns / min = 10 in the cage + 1 with it (${dWorld.toFixed(6)})`)
  const dFourth = (m1.fourth_wheel - m0.fourth_wheel) / TAU
  ok(near(dFourth, -1, 1e-9), `fourth wheel −1 turn / min (${dFourth.toFixed(6)})`)
  // fixed wheel: no simulated angle, so the engine never turns it (static part)
  let fixedMoves = false
  for (let i = 0; i <= 600; i++) { const a = st(i * 0.1).fixed_wheel; if (a !== undefined && a !== 0) fixedMoves = true }
  ok(!fixedMoves, 'fixed wheel never moves (no angle output; static part)')
  // fourth and cage turn at equal and opposite rates, at every instant
  let worstSum = 0
  const sum0 = st(0).fourth_wheel + st(0).cage
  for (let i = 1; i <= 60000; i++) { const s = st(i * 0.001); worstSum = Math.max(worstSum, Math.abs(s.fourth_wheel + s.cage - sum0)) }
  ok(worstSum < 1e-9, `fourth + cage constant over 60 s at 1 ms steps (worst drift ${worstSum.toExponential(2)} rad)`)
  // hand rates over an hour equal G-01's
  const h0 = st(0.1), h1 = st(3600.1)
  const r = (k) => (h1[k] - h0[k]) / TAU
  ok(near(r('hand_seconds'), -60, 1e-6), `seconds hand −60 rev / h, as G-01 (${r('hand_seconds')})`)
  ok(near(r('hand_minute'), -1, 1e-9), `minute hand −1 rev / h, as G-01 (${r('hand_minute')})`)
  ok(near(r('hand_hour'), -1 / 12, 1e-9), `hour hand −1/12 rev / h, as G-01 (${r('hand_hour')})`)
  ok(near(r('center_wheel'), -1, 1e-9) && near(r('barrel'), 1 / 6.5, 1e-9), 'centre −1 / h, barrel +1 / 6.5 h, as G-01')
  // tooth-phase residuals in the WORLD frame from the output angles and the carried arbor position:
  //   zA(θA − α)/2π + zB(θB − α − π)/2π ≡ ½ (mod 1),  α = atan2(B − A)
  const resid = (zA, thA, zB, thB, al) => { const v = (zA * (thA - al) + zB * (thB - al - Math.PI)) / TAU - 0.5; return Math.abs(v - Math.round(v)) }
  const cxy = cj.cageXY, fxy = mv2.arbors.fourth.xy
  const alF = Math.atan2(fxy[1] - cxy[1], fxy[0] - cxy[0])
  let worstA = 0, worstB = 0
  for (let i = 0; i <= 60000; i++) {
    const s = st(i * 0.001)
    // fourth wheel <-> cage wheel (84 : 84); the cage wheel's teeth are clocked cageWheelPhaseDeg in the cage frame
    worstA = Math.max(worstA, resid(mv2.gears.cageWheel.z, s.cage + cj.cageWheelPhaseDeg * D, mv2.gears.fourthWheel.z, s.fourth_wheel, alF))
    // fixed wheel (static, teeth at φ) <-> escape pinion carried at cageXY + R(θc)·escapeXY, world angle θc + θe
    const ex = Math.cos(s.cage) * cj.escapeXY[0] - Math.sin(s.cage) * cj.escapeXY[1]
    const ey = Math.sin(s.cage) * cj.escapeXY[0] + Math.cos(s.cage) * cj.escapeXY[1]
    worstB = Math.max(worstB, resid(zf, cj.fixedWheelPhaseDeg * D, zp, s.cage + s.escape_wheel, Math.atan2(ey, ex)))
  }
  ok(worstA < 1e-6, `fourth ↔ cage wheel tooth-phase residual over a minute (worst ${worstA.toExponential(2)} tooth)`)
  ok(worstB < 1e-6, `fixed wheel ↔ escape pinion tooth-phase residual over a minute (worst ${worstB.toExponential(2)} tooth)`)
  // continuity: no jumps in the cage or the train through 2 s of beats
  let jump = { k: '', v: 0 }, pv = st(0)
  for (let i = 1; i <= 40000; i++) {
    const cu = st(i * 0.00005)
    for (const kk of ['cage', 'escape_wheel', 'fourth_wheel', 'pallet_fork', 'balance_wheel']) { const j = Math.abs(cu[kk] - pv[kk]); if (j > jump.v) jump = { k: kk, v: j } }
    pv = cu
  }
  ok(jump.v < 0.06, `G-02 no jumps over 2 s at 50 µs steps (largest ${jump.k} ${(jump.v / D).toFixed(3)}°)`)
  let backC = 0; pv = st(0)
  for (let i = 1; i <= 20000; i++) { const cu = st(i * 0.0001); if (cu.cage < pv.cage - 1e-12) backC++; pv = cu }
  ok(backC === 0, 'cage never runs backwards')
  // re-phasing on published meta keeps the hands on the wall clock
  g.setMeta({ ...meta2, cage: { ...meta2.cage, cageWheelPhaseDeg: 2.1, fixedWheelPhaseDeg: cj.fixedWheelPhaseDeg + 1.7 } })
  g.step(0, run, 0)
  ok(near(handTime(g.out.angle.hand_seconds, 60), 30, 1e-6), 'setMeta re-phases the seconds hand to the wall clock')
}

console.log(fails ? `${fails} FAILED` : 'all passed')
process.exit(fails ? 1 : 0)
