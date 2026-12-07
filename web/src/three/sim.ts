/**
 * The movement's kinematics: pure, one time variable (simTime). The ONLY place angles are
 * computed. Implements spec/SPEC.md "Kinematics" exactly; all angles are radians in the
 * movement frame (about movement +Z for arbors; about the stem axis for stem parts) and are
 * kept unwrapped through the meshing chain.
 *
 * G-02 (meta.cage set, spec/G02.md "Kinematics"): the escapement angles (balance, fork, escape) are
 * the G-01 functions in the CAGE frame; the cage angle θc is solved from the escape angle through
 * the fixed-wheel mesh, and the fourth wheel follows the cage wheel (84 : 84). `angle` holds each
 * part's angle in its own parent frame (cage-frame angles for in-cage parts); `cage` is θc.
 */
import type { Meta, Movement, XY } from './meta'

const TAU = Math.PI * 2
const DEG = Math.PI / 180

export interface SimInputs {
  timeScale: number
  crownOut: number
  /** rev/s, real time */
  crownTurn: number
  /** -1 = simulation owns it */
  wound: number
}

export interface SimState {
  t: number
  wound: number
  /** barrel arbor / ratchet wheel winding angle (accumulates while winding) */
  arbor: number
  stem: number
  windingPinion: number
  /** integrated hand-setting input, radians of the cannon pinion (negative = forwards) */
  setting: number
  /** wall-clock seconds since midnight at t = 0 */
  clock0: number
  /** set at init so the hands show clock0 */
  secOffset: number
  cannonOffset: number
  hourOffset: number
  lastBarrel: number
}

export interface SimOutput {
  /** angle per part id (rad) */
  angle: Record<string, number>
  balance: number
  fork: number
  escape: number
  /** G-02: cage angle θc about the cage axis, movement frame (0 for G-01) */
  cage: number
  beat: number
  barrel: number
  arbor: number
  wound: number
  /** seconds since midnight shown by the hands */
  displaySeconds: number
  /** 0..1 position of the click within one ratchet tooth (saw-tooth) */
  clickPhase: number
}

const smoothstep = (a: number, b: number, x: number) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)))
  return t * t * (3 - 2 * t)
}

export class Sim {
  readonly state: SimState
  readonly out: SimOutput
  private mv: Movement
  private meta: Meta
  private xy: Record<string, XY> = {}
  private z: Record<string, number> = {}
  private wSet = 0

  constructor(mv: Movement, meta: Meta, clockSeconds: number) {
    this.mv = mv
    this.meta = meta
    for (const [k, a] of Object.entries(mv.arbors)) if (a.xy) this.xy[k] = (meta.arbors[k] ?? a.xy) as XY
    if (meta.cage) this.xy.cage = meta.cage.cageXY
    for (const [k, g] of Object.entries(mv.gears)) this.z[k] = g.z
    this.state = {
      t: 0, wound: 0.8, arbor: 0, stem: 0, windingPinion: 0, setting: 0,
      clock0: clockSeconds, secOffset: 0, cannonOffset: 0, hourOffset: 0, lastBarrel: 0,
    }
    this.out = {
      angle: {}, balance: 0, fork: 0, escape: 0, cage: 0, beat: 0, barrel: 0, arbor: 0, wound: 0.8,
      displaySeconds: clockSeconds, clickPhase: 0,
    }
    this.phaseHands()
  }

  /** Phase the hands from the gear train at t = 0 so they show the wall clock. */
  private phaseHands() {
    const s = this.state
    const t = s.t, clockSeconds = s.clock0
    s.t = 0
    s.secOffset = 0; s.cannonOffset = 0; s.hourOffset = 0
    this.compute()
    const sec = ((clockSeconds % 60) + 60) % 60
    s.secOffset = -TAU * sec / 60 - this.out.angle.fourth_wheel
    s.cannonOffset = -TAU * (clockSeconds % 3600) / 3600 - this.out.angle.center_wheel
    this.compute()
    s.hourOffset = -TAU * (clockSeconds % 43200) / 43200 - this.out.angle.hour_wheel
    s.lastBarrel = this.out.barrel
    s.t = t
    this.compute()
  }

  setMeta(meta: Meta) {
    this.meta = meta
    for (const [k, a] of Object.entries(this.mv.arbors)) if (a.xy) this.xy[k] = (meta.arbors[k] ?? a.xy) as XY
    if (meta.cage) {
      // published cage phases move the train by up to a tooth: re-phase the hands
      this.xy.cage = meta.cage.cageXY
      this.phaseHands()
      this.state.lastBarrel = this.out.barrel // no let-down spike from the phase change
    }
  }

  /** θ_B = α + π + π/z_B − (θ_A − α)·z_A/z_B, α = atan2(B − A) */
  mesh(gearA: string, gearB: string, thetaA: number): number {
    const ga = this.mv.gears[gearA], gb = this.mv.gears[gearB]
    const A = this.xy[ga.arbor], B = this.xy[gb.arbor]
    const alpha = Math.atan2(B[1] - A[1], B[0] - A[0])
    const za = this.z[gearA], zb = this.z[gearB]
    return alpha + Math.PI + Math.PI / zb - (thetaA - alpha) * za / zb
  }

  /** Advance by a real-time dt (s). `pinned` overrides simTime (harness). */
  step(dt: number, inp: SimInputs, pinned: number | null = null) {
    const s = this.state
    if (pinned !== null) s.t = pinned
    else s.t += dt * Math.max(0, inp.timeScale)

    const k = this.meta.keyless
    const dCrown = TAU * inp.crownTurn * dt
    const wSet = smoothstep(0.25, 0.75, inp.crownOut)
    this.wSet = wSet
    const wWind = 1 - wSet
    s.stem += dCrown
    // winding: the sliding pinion's ratchet teeth slip when the crown is turned backwards
    const dWind = Math.max(0, dCrown) * wWind
    if (dWind > 0) {
      const dRatchet = dWind * k.windingPinionTeeth / this.z.ratchetWheel
      const room = Math.max(0, 1 - s.wound) * 7 * TAU
      const take = Math.min(dRatchet, room)
      s.arbor += take
      s.wound += take / (7 * TAU)
    }
    // setting: crown → sliding pinion → setting wheel → intermediate → minute wheel → cannon
    s.setting -= dCrown * wSet * k.slidingPinionTeeth / this.z.cannonPinion

    this.compute()

    // mainspring lets down as the barrel turns (7 turns full to empty)
    const dBarrel = this.out.barrel - s.lastBarrel
    s.lastBarrel = this.out.barrel
    s.wound = Math.min(1, Math.max(0, s.wound - dBarrel / (7 * TAU)))
    if (inp.wound >= 0) s.wound = Math.min(1, inp.wound)
    this.out.wound = s.wound
  }

  private compute() {
    const s = this.state, o = this.out, a = o.angle, e = this.meta.escapement
    const t = s.t
    // balance and escapement
    const A = this.mv.balanceAmplitudeDeg * DEG
    const freq = this.mv.beatsPerHour / 3600 / 2 // 2.5 Hz
    const balance = A * Math.sin(TAU * freq * t)
    const beta = e.engageHalfAngleDeg * DEG
    const S = Math.sin(Math.min(1, Math.max(-1, balance / beta)) * Math.PI / 2)
    const fork = -e.forkHalfAngleDeg * DEG * S
    const beatsPerSec = this.mv.beatsPerHour / 3600
    const j = Math.round(beatsPerSec * t)
    const d = j % 2 === 0 ? 1 : -1
    const p = (1 + d * S) / 2
    const escapeTeeth = this.z.escapeWheel
    const stepRad = TAU / escapeTeeth / 2 // 12° for 15 teeth
    const escape = e.escapePhaseDeg * DEG + stepRad * (j + smoothstep(0.25, 1, p))

    // going train, phased backwards from the escape wheel
    const cg = this.meta.cage
    let fourth: number, cage = 0
    if (cg) {
      // tourbillon: the escape pinion (cage frame) rolls on the fixed wheel, whose apparent angle in
      // the cage frame is φ − θc. SPEC meshing, fixed wheel → escape pinion, α = atan2(escapeXY):
      //   θe = α + π + π/zp − ((φ − θc) − α)·zf/zp   ⇒   θc = φ − α − (α + π + π/zp − θe)·zp/zf
      const al = Math.atan2(cg.escapeXY[1], cg.escapeXY[0])
      const zf = this.z.fixedWheel, zp = this.z.escapePinion
      cage = cg.fixedWheelPhaseDeg * DEG - al - (al + Math.PI + Math.PI / zp - escape) * zp / zf
      // the cage wheel (lower plate of the cage) drives the fourth wheel 1 : 1
      fourth = this.mesh('cageWheel', 'fourthWheel', cage + cg.cageWheelPhaseDeg * DEG)
    } else {
      fourth = this.mesh('escapePinion', 'fourthWheel', escape)
    }
    const third = this.mesh('fourthPinion', 'thirdWheel', fourth)
    const center = this.mesh('thirdPinion', 'centerWheel', third)
    const barrel = this.mesh('centerPinion', 'barrelTeeth', center)

    // motion works: the cannon pinion is friction-fit on the centre arbor
    const cannon = center + s.cannonOffset + s.setting
    const minute = this.mesh('cannonPinion', 'minuteWheel', cannon)
    const hour = this.mesh('minutePinion', 'hourWheel', minute)
    const inter = this.mesh('minuteWheel', 'intermediateSettingWheel', minute)
    const setting = this.mesh('intermediateSettingWheel', 'settingWheel', inter)

    // winding works. Stem-axis angles here are "stem angles" a = −ψ (keyless.json: ψ about +X,
    // winding = ψ decreasing). The winding pinion is phased from the crown wheel it meshes with:
    // θ_crownWheel = (z_wp / 52)·ψ_wp.
    const crownWheel = this.mesh('ratchetWheel', 'crownWheel', s.arbor)
    const zwp = this.meta.keyless.windingPinionTeeth
    s.windingPinion = -(this.z.crownWheel / zwp) * crownWheel
    // in the set state the sliding pinion's crown teeth mesh with the setting wheel
    // (θ_sw = −(z_sp/20)·ψ): ease the stem into that phase as the crown is pulled
    const zsp = this.meta.keyless.slidingPinionTeeth
    const psiRaw = -s.stem
    const pitch = TAU / zsp
    const want = -(this.z.settingWheel / zsp) * setting
    const corr = (((want - psiRaw) % pitch) + pitch * 1.5) % pitch - pitch / 2
    const stemShown = -(psiRaw + corr * this.wSet)

    a.balance_wheel = balance
    a.hairspring = balance
    a.pallet_fork = fork
    a.escape_wheel = escape
    a.fourth_wheel = fourth
    a.third_wheel = third
    a.center_wheel = center
    a.barrel = barrel
    a.barrel_lid = barrel
    a.barrel_arbor = s.arbor
    a.ratchet_wheel = s.arbor
    a.mainspring = s.arbor
    a.crown_wheel = crownWheel
    a.cannon_pinion = cannon
    a.minute_wheel = minute
    a.hour_wheel = hour
    a.intermediate_setting_wheel = inter
    a.setting_wheel = setting
    a.hand_minute = cannon
    a.hand_hour = hour + s.hourOffset
    a.hand_seconds = fourth + s.secOffset
    a.stem = stemShown
    a.crown = stemShown
    a.sliding_pinion = stemShown
    a.winding_pinion = s.windingPinion

    o.balance = balance
    o.fork = fork
    o.escape = escape
    o.cage = cage
    o.beat = j
    o.barrel = barrel
    o.arbor = s.arbor
    o.clickPhase = ((s.arbor / (TAU / this.z.ratchetWheel)) % 1 + 1) % 1
    const shown = s.clock0 + t - s.setting / TAU * 3600
    o.displaySeconds = ((shown % 86400) + 86400) % 86400
  }
}
