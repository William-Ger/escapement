/**
 * Pose application: damps a current pose towards stage.target (critically damped springs per
 * field), steps the simulation, and applies camera, flip/spin, explode (staggered), group
 * opacity, focus/dim, hover/selection looks, keyless state transforms and the springs.
 * Angles come from sim.ts; material parameters go through materials.setLook.
 */
import * as THREE from 'three'
import { GROUPS, type GroupId } from '@/data/parts'
import { defaultPose, stage, telemetry, useUI, type Pose } from '@/state/stage'
import { setLook } from './materials'
import { m2t, type LoadResult } from './loader'
import type { Meta } from './meta'
import type { Sim } from './sim'
import { engine } from './engine'

const DEG = Math.PI / 180
const wrap180 = (a: number) => ((((a + 180) % 360) + 360) % 360) - 180

/** flat list of the continuous pose fields */
const F = {
  tx: 0, ty: 1, tz: 2, az: 3, el: 4, ldist: 5, fov: 6, sx: 7, sy: 8, flip: 9, spin: 10,
  dim: 11, lts: 12, crownOut: 13, crownTurn: 14, wound: 15, dof: 16, explode: 17, opacity: 17 + GROUPS.length,
} as const
const NF = 17 + GROUPS.length * 2

function flatten(p: Pose, out: Float64Array) {
  out[F.tx] = p.cam.target[0]; out[F.ty] = p.cam.target[1]; out[F.tz] = p.cam.target[2]
  out[F.az] = p.cam.az; out[F.el] = p.cam.el; out[F.ldist] = Math.log(Math.max(1, p.cam.dist)); out[F.fov] = p.cam.fov
  out[F.sx] = p.cam.shift[0]; out[F.sy] = p.cam.shift[1]; out[F.flip] = p.flip; out[F.spin] = p.spin
  out[F.dim] = p.dim; out[F.lts] = Math.log(Math.max(1e-4, p.timeScale)); out[F.crownOut] = p.crownOut
  out[F.crownTurn] = p.crownTurn; out[F.wound] = p.wound; out[F.dof] = p.dof
  GROUPS.forEach((g, i) => { out[F.explode + i] = p.explode[g] ?? 0; out[F.opacity + i] = p.opacity[g] ?? 1 })
}

export interface CamState { target: THREE.Vector3; az: number; el: number; dist: number; fov: number; shift: [number, number] }

const smooth = (a: number, b: number, x: number) => {
  const t = Math.min(1, Math.max(0, (x - a) / (b - a)))
  return t * t * (3 - 2 * t)
}

export class Rig {
  readonly cur = new Float64Array(NF)
  private vel = new Float64Array(NF)
  private tgt = new Float64Array(NF)
  private first = true
  /** angular frequency of the critically damped springs (rad/s) */
  omega = 7.5
  settled = false
  errField = -1
  labels: Pose['labels'] = []
  focus: Set<string> = new Set()
  /** Pose.hide: parts (or groups) faded out of the shot, with a damped 0..1 fade per part */
  hidden: Set<string> = new Set()
  private hideFade = new Map<string, number>()
  private snapHide = true
  /** world-space look-at point (for DOF, labels, explore) */
  readonly targetWorld = new THREE.Vector3()
  /** lowest point of the visible watch in world Y (for the floor) */
  minY = -6.5
  private fpsAcc = 0
  private fpsN = 0
  private v = new THREE.Vector3()
  private e = new THREE.Euler(0, 0, 0, 'YXZ')
  private corner = new THREE.Vector3()
  private mat = new THREE.Matrix4()
  private res: LoadResult | null = null
  private meta: Meta
  readonly sim: Sim
  readonly watch: THREE.Group
  readonly flipG: THREE.Group
  readonly spinG: THREE.Group
  driveCamera = true
  pinned: number | null = null

  constructor(sim: Sim, meta: Meta, flipG: THREE.Group, spinG: THREE.Group, watch: THREE.Group) {
    this.sim = sim
    this.meta = meta
    this.flipG = flipG
    this.spinG = spinG
    this.watch = watch
    flatten(defaultPose(), this.cur)
  }

  setParts(res: LoadResult) { this.res = res }
  setMeta(meta: Meta) { this.meta = meta }

  get groupOpacity() { return (g: GroupId) => this.cur[F.opacity + GROUPS.indexOf(g)] }

  /** Re-seed the camera fields from where the camera actually is (leaving explore mode). */
  syncFromCamera(camera: THREE.PerspectiveCamera, targetWorld: THREE.Vector3) {
    const off = this.v.copy(camera.position).sub(targetWorld)
    const dist = off.length()
    this.cur[F.ldist] = Math.log(Math.max(1, dist))
    this.cur[F.el] = Math.asin(THREE.MathUtils.clamp(off.y / dist, -1, 1)) / DEG
    this.cur[F.az] = Math.atan2(off.x, off.z) / DEG
    const local = this.spinG.worldToLocal(targetWorld.clone())
    this.cur[F.tx] = local.x; this.cur[F.ty] = -local.z; this.cur[F.tz] = local.y
    for (const i of [F.tx, F.ty, F.tz, F.az, F.el, F.ldist]) this.vel[i] = 0
  }

  update(dt: number, camera: THREE.PerspectiveCamera, size: { width: number; height: number }) {
    const target = engine.override ?? stage.target
    flatten(target, this.tgt)
    const cur = this.cur, vel = this.vel, tgt = this.tgt
    // shortest arcs for the two angles
    tgt[F.az] = cur[F.az] + wrap180(tgt[F.az] - cur[F.az])
    tgt[F.spin] = cur[F.spin] + wrap180(tgt[F.spin] - cur[F.spin])
    // wound: -1 hands it to the simulation; otherwise damp from the sim's own value
    const simOwnsWound = target.wound < 0
    if (simOwnsWound) { cur[F.wound] = -1; vel[F.wound] = 0 }
    else if (cur[F.wound] < 0) { cur[F.wound] = this.sim.state.wound; vel[F.wound] = 0 }
    if (simOwnsWound) tgt[F.wound] = -1

    const h = Math.min(dt, 1 / 20)
    if (this.first) { cur.set(tgt); vel.fill(0); this.first = false }
    else {
      const w = this.omega
      // two half steps keep the spring stable at low frame rates
      for (let k = 0; k < 2; k++) {
        const s = h / 2
        for (let i = 0; i < NF; i++) {
          const a = w * w * (tgt[i] - cur[i]) - 2 * w * vel[i]
          vel[i] += a * s
          cur[i] += vel[i] * s
        }
      }
    }
    let err = 0
    for (let i = 0; i < NF; i++) {
      const e = Math.abs(tgt[i] - cur[i]) + Math.abs(vel[i]) * 0.1
      if (e > err) { err = e; this.errField = i }
    }
    this.settled = err < 2e-3
    this.labels = target.labels
    this.focus = new Set(target.focus)
    this.hidden = new Set(target.hide ?? [])

    // ---- simulation
    this.sim.step(dt, {
      timeScale: Math.exp(cur[F.lts]), crownOut: cur[F.crownOut], crownTurn: cur[F.crownTurn],
      wound: simOwnsWound ? -1 : cur[F.wound],
    }, this.pinned)

    // ---- watch orientation: spin about its own Z, then flip over the 12–6 axis
    this.spinG.rotation.set(0, cur[F.spin] * DEG, 0)
    this.flipG.rotation.set(0, 0, cur[F.flip] * Math.PI)

    // ---- parts
    if (this.res) this.applyParts(dt)
    this.watch.updateMatrixWorld(true)

    // ---- camera
    m2t(cur[F.tx], cur[F.ty], cur[F.tz], this.targetWorld)
    this.spinG.localToWorld(this.targetWorld)
    if (this.driveCamera) this.applyCamera(camera, size)

    // ---- telemetry
    const o = this.sim.out
    telemetry.simTime = this.sim.state.t
    telemetry.beats = o.beat
    telemetry.balanceDeg = o.balance / DEG
    telemetry.wound = o.wound
    telemetry.displaySeconds = o.displaySeconds
    if (dt > 0) {
      this.fpsAcc += dt; this.fpsN++
      if (this.fpsAcc > 0.5) { telemetry.fps = Math.round(this.fpsN / this.fpsAcc); this.fpsAcc = 0; this.fpsN = 0 }
    }
  }

  applyCamera(camera: THREE.PerspectiveCamera, size: { width: number; height: number }) {
    const cur = this.cur
    const az = cur[F.az] * DEG, el = THREE.MathUtils.clamp(cur[F.el], -89.9, 90) * DEG
    const dist = Math.exp(cur[F.ldist])
    this.v.set(Math.cos(el) * Math.sin(az), Math.sin(el), Math.cos(el) * Math.cos(az)).multiplyScalar(dist)
    camera.position.copy(this.targetWorld).add(this.v)
    this.e.set(-el, az, 0, 'YXZ')
    camera.quaternion.setFromEuler(this.e)
    camera.fov = cur[F.fov]
    camera.near = Math.max(0.5, dist * 0.2)
    camera.far = dist * 2 + 300
    this.setShift(camera, size, cur[F.sx], cur[F.sy])
  }

  setShift(camera: THREE.PerspectiveCamera, size: { width: number; height: number }, sx: number, sy: number) {
    const W = Math.max(1, size.width), H = Math.max(1, size.height)
    camera.aspect = W / H
    if (Math.abs(sx) < 1e-5 && Math.abs(sy) < 1e-5) camera.clearViewOffset()
    else camera.setViewOffset(W, H, -sx * W, sy * H, W, H)
    camera.updateProjectionMatrix()
  }

  get shift(): [number, number] { return [this.cur[F.sx], this.cur[F.sy]] }
  get dof() { return this.cur[F.dof] }
  get dist() { return Math.exp(this.cur[F.ldist]) }

  private applyParts(dt: number) {
    const res = this.res!
    const cur = this.cur
    const sim = this.sim.out
    const ui = useUI.getState()
    const crownOut = THREE.MathUtils.clamp(cur[F.crownOut], 0, 1)
    const focusOn = this.focus.size > 0
    const kU = 1 - Math.exp(-dt * 6)
    const kH = 1 - Math.exp(-dt * 7)
    const dim = THREE.MathUtils.clamp(cur[F.dim], 0, 1)
    let minY = Infinity

    for (const n of res.parts) {
      const d = n.def
      const gi = GROUPS.indexOf(d.group)
      // focus fades per part so a focus change cross-fades
      const inFocus = !focusOn || this.focus.has(d.id) || this.focus.has(d.group)
      n.unfocus += ((inFocus ? 0 : 1) - n.unfocus) * kU
      // Pose.hide: a quick fade to nothing
      const hid = this.hidden.has(d.id) || this.hidden.has(d.group) ? 1 : 0
      let hf = this.hideFade.get(d.id) ?? hid
      hf = this.snapHide ? hid : hf + (hid - hf) * kH
      this.hideFade.set(d.id, hf)
      // dim up to ~0.75 darkens; beyond that, unfocused parts recede towards invisible
      const recede = smooth(0.75, 1, dim * n.unfocus)
      const op = THREE.MathUtils.clamp(cur[F.opacity + gi], 0, 1) * (1 - hf) * (1 - 0.96 * recede)
      const visible = op > (hf > 0 || recede > 0 ? 0.03 : 0.003) && !engine.hide.has(d.id)
      n.root.visible = visible
      if (!visible) continue

      // explode, staggered: furthest-travelling parts peel off first
      const ex = THREE.MathUtils.clamp(cur[F.explode + gi], 0, 1)
      const delay = 0.35 * n.stagger
      const e = smooth(0, 1, (ex - delay) / (1 - delay))
      let ox = (d.slideX ?? 0) * e, oy = 0, oz = d.lift * e // movement frame
      let rot = 0, px = 0, py = 0

      // keyless state transforms, blended by crownOut
      const ks = this.meta.keyless.states[d.id]
      if (ks) {
        const a = ks.wind, b = ks.set
        ox += a.offset[0] + (b.offset[0] - a.offset[0]) * crownOut
        oy += a.offset[1] + (b.offset[1] - a.offset[1]) * crownOut
        oz += a.offset[2] + (b.offset[2] - a.offset[2]) * crownOut
        rot = (a.rotZDeg + (b.rotZDeg - a.rotZDeg) * crownOut) * DEG
        px = b.pivot[0]; py = b.pivot[1]
      }
      // click flicks over each ratchet tooth: rides up the tooth, drops off its steep face
      if (d.id === 'click' && this.meta.click.pivot) {
        const ph = sim.clickPhase
        const lift = ph < 0.85 ? ph / 0.85 : 1 - (ph - 0.85) / 0.15
        rot += lift * this.meta.click.liftDeg * DEG
        px = this.meta.click.pivot[0]; py = this.meta.click.pivot[1]
      }
      // rotation about a movement-Z pivot: p' = R(p − c) + c + offset
      const c = Math.cos(rot), s = Math.sin(rot)
      const rx = px - (c * px - s * py), ry = py - (s * px + c * py)
      m2t(ox + rx, oy + ry, oz, n.root.position)
      n.root.rotation.set(0, rot, 0)

      // G-02: carried round the cage axis
      if (n.carrier) n.carrier.rotation.set(0, sim.cage, 0)

      // sim angle (for carried parts: about their own arbor, in the cage frame)
      const ang = sim.angle[d.id]
      if (ang !== undefined && d.motion.type !== 'procedural' && d.motion.type !== 'static') {
        if (d.motion.type === 'stem') n.pivot.rotation.set(-ang, 0, 0)
        else n.pivot.rotation.set(0, ang, 0)
      }

      // looks
      const look = {
        opacity: op,
        dim: dim * n.unfocus,
        hover: ui.mode === 'explore' && ui.hovered === d.id,
        selected: ui.mode === 'explore' && ui.selected === d.id,
      }
      for (const m of n.materials) setLook(m, look)

      // floor clearance
      n.root.updateMatrixWorld(true)
      if (d.group !== 'crystal') {
        const b = n.box
        for (let k = 0; k < 8; k++) {
          this.corner.set(k & 1 ? b.max.x : b.min.x, k & 2 ? b.max.y : b.min.y, k & 4 ? b.max.z : b.min.z)
          this.corner.applyMatrix4(n.space.matrixWorld)
          if (this.corner.y < minY) minY = this.corner.y
        }
      }
    }
    if (Number.isFinite(minY)) this.minY = minY
    this.snapHide = false

    // springs
    res.hairspring.update(sim.balance)
    res.mainspring.update(sim.wound, sim.arbor, sim.barrel)
  }

  /** world-space centre of a part (for labels and explore focus). Measured in the part's `space`
   *  (its root, or for G-02 cage parts the carrier), so carried parts are followed as they turn. */
  partCenter(id: string, out: THREE.Vector3, pin?: [number, number, number]): THREE.Vector3 | null {
    const n = this.res?.byId.get(id)
    if (!n) return null
    // a story callout may pin its leader to a detail of the part: movement mm in the part's own
    // frame (it follows the explode); for cage parts, cage-frame mm (origin on the cage axis), so
    // the leader also follows the cage round
    const at = pin ?? this.labels.find((l) => l.part === id && l.at)?.at
    if (at) return n.space.localToWorld(m2t(at[0], at[1], at[2], out))
    n.box.getCenter(out)
    // rotating parts: anchor on the axis rather than a wobbling bbox centre
    if (n.def.motion.type === 'arbor' || n.def.motion.type === 'hand' || n.def.motion.type === 'procedural') {
      out.x = n.axis.x; out.z = n.axis.z
      if (n.def.motion.type === 'hand') {
        // a hand's centre is along its blade
        const pv = this.mat.makeRotationY(n.pivot.rotation.y)
        const blade = this.corner.set(0, 0, -(n.box.max.z - n.box.min.z) * 0.35).applyMatrix4(pv)
        out.add(blade)
      }
    }
    return n.space.localToWorld(out)
  }

}
