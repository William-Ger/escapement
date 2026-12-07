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

console.log(fails ? `${fails} FAILED` : 'all passed')
process.exit(fails ? 1 : 0)
