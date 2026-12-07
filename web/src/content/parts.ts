/**
 * Editorial copy for every part, keyed by PartId (src/data/parts.ts): shown in explore mode.
 * `chapter` is the CHAPTERS index whose story covers the part (for "replay chapter").
 */
import type { GroupId } from '@/data/parts'
import { PARTS } from '@/data/parts'
import M from '@spec/movement.json'

const G = M.gears

export interface PartCopy {
  /** list name when the registry label is ambiguous (two "Strap", two "Bridge screws") */
  name?: string
  what: string
  numbers: [string, string][]
  chapter: number
}

/** Systems for the explore part list, in the order energy flows. */
export const SYSTEMS: { id: string; title: string; groups: GroupId[] }[] = [
  { id: 'power', title: 'Power', groups: ['power'] },
  { id: 'keyless', title: 'Winding and setting', groups: ['keyless'] },
  { id: 'train', title: 'Going train', groups: ['train'] },
  { id: 'escapement', title: 'Escapement', groups: ['escapement'] },
  { id: 'balance', title: 'Balance', groups: ['balance'] },
  { id: 'display', title: 'Motion works and hands', groups: ['motion', 'hands', 'dial'] },
  { id: 'frame', title: 'Plate and bridges', groups: ['plate', 'bridges'] },
  { id: 'case', title: 'Case', groups: ['case', 'crystal', 'caseback'] },
]

export const PART_COPY: Record<string, PartCopy> = {
  // ---- outside
  crystal: { chapter: 1, what: 'A disc of synthetic sapphire over the dial. Sapphire is second only to diamond in hardness, so it shrugs off the scratches that cloud glass and acrylic.', numbers: [['Material', 'Sapphire'], ['Hardness', '9 Mohs']] },
  bezel: { chapter: 1, what: 'The ring that holds the crystal to the case. It seals the front of the watch and frames the dial.', numbers: [['Outer radius', `${M.case.outerRadius} mm`]] },
  case_middle: { chapter: 1, what: 'The body of the case, with the lugs that hold the strap. The movement sits inside it on a casing ring, clamped by the caseback.', numbers: [['Diameter', `${M.case.outerRadius * 2} mm`], ['Lug width', `${M.case.lugWidth} mm`]] },
  strap_top: { name: 'Strap, 12 o’clock', chapter: 1, what: 'Leather strap, fixed between the lugs on a spring bar.', numbers: [['Width', `${M.case.lugWidth} mm`]] },
  strap_bottom: { name: 'Strap, 6 o’clock', chapter: 1, what: 'Leather strap, fixed between the lugs on a spring bar.', numbers: [['Width', `${M.case.lugWidth} mm`]] },
  caseback: { chapter: 1, what: 'The back ring of the case. It screws down against a gasket and holds the display crystal, so the movement can be seen without opening the watch.', numbers: [['Outer face', 'z −6.2 mm']] },
  caseback_crystal: { chapter: 1, what: 'A sapphire window in the caseback. It is the reason you can watch the balance swing.', numbers: [['Material', 'Sapphire']] },
  // ---- dial side
  hand_minute: { chapter: 9, what: 'Pressed onto the cannon pinion’s tube, so it turns once an hour with the centre wheel, and slips with the cannon pinion when you set the time.', numbers: [['Turns', '1 / h'], ['Height', 'z +2.0 mm']] },
  hand_hour: { chapter: 9, what: 'Pressed onto the hour wheel’s tube. The motion works turn it once for every twelve turns of the minute hand.', numbers: [['Turns', '1 / 12 h'], ['Height', 'z +1.7 mm']] },
  hand_seconds: { chapter: 5, what: 'The small seconds hand, at six o’clock. It sits on the fourth wheel’s arbor, which turns once a minute, and steps forward five times a second with every beat.', numbers: [['Turns', '1 / min'], ['Steps', '5 / s']] },
  dial: { chapter: 9, what: 'The face of the watch, with its indices and the small-seconds subdial at six. It rests on feet pinned into the mainplate and hides the motion works beneath it.', numbers: [['Radius', `${M.dial.radius} mm`], ['Subdial radius', `${M.dial.subSeconds.r} mm`]] },
  hour_wheel: { chapter: 9, what: 'Rides loose on the cannon pinion’s tube and carries the hour hand. Driven by the minute pinion, it turns once every twelve hours.', numbers: [['Teeth', String(G.hourWheel.z)], ['Turns', '1 / 12 h']] },
  minute_wheel: { chapter: 9, what: 'The middle of the motion works. Its wheel is driven by the cannon pinion at 3 : 1, and its pinion drives the hour wheel at 4 : 1. When you set the time, the setting wheels drive it.', numbers: [['Teeth', String(G.minuteWheel.z)], ['Pinion', String(G.minutePinion.z)], ['Turns', '1 / 3 h']] },
  cannon_pinion: { chapter: 9, what: 'A pinion on a tube, friction-fitted on the centre arbor. It turns with the arbor, once an hour, carrying the minute hand, but can slip round it so you can set the hands without dragging the train.', numbers: [['Leaves', String(G.cannonPinion.z)], ['Turns', '1 / h']] },
  intermediate_setting_wheel: { name: 'Intermediate setting wheel', chapter: 10, what: 'Links the setting wheel to the minute wheel. It idles while the watch runs and only works when the crown is pulled out.', numbers: [['Teeth', String(G.intermediateSettingWheel.z)]] },
  setting_wheel: { chapter: 10, what: 'Engaged by the sliding pinion when the crown is pulled. It passes the crown’s turning to the intermediate setting wheel and on to the hands.', numbers: [['Teeth', String(G.settingWheel.z)]] },
  // ---- plate
  mainplate: { chapter: 8, what: 'The foundation of the movement. Every other part is mounted on it: jewels pressed into it, the bridges screwed to it, the dial pinned to its other face. Finished with perlage.', numbers: [['Diameter', `${M.plateRadius * 2} mm`], ['Thickness', '1.0 mm']] },
  jewels_plate: { name: 'Plate jewels', chapter: 8, what: 'The lower bearings of the train and escapement, synthetic rubies pressed into the mainplate. Each has an oil cup on its outer side.', numbers: [['Material', 'Synthetic ruby']] },
  banking_pins: { chapter: 6, what: 'Two pins that limit how far the pallet fork can swing, so after each impulse it rests in exactly the right place for the next unlocking.', numbers: [['Count', '2']] },
  // ---- keyless works
  stem: { name: 'Winding stem', chapter: 4, what: 'The steel rod from the crown into the movement. Its square section turns the sliding pinion; a groove carries the setting lever when you pull it.', numbers: [['Axis', 'y 0, z −2.6 mm'], ['Pull', `${M.stem.crownPull} mm`]] },
  crown: { chapter: 4, what: 'The knurled knob at three o’clock. Pushed in, turning it winds the mainspring; pulled out one step, it sets the hands.', numbers: [['Positions', '2'], ['Travel', `${M.stem.crownPull} mm`]] },
  winding_pinion: { chapter: 4, what: 'Turns freely on the stem. Its rim teeth mesh at right angles with the crown wheel; its inner face carries ratchet teeth that the sliding pinion engages when the crown is pushed in.', numbers: [['Position', `x ${M.stem.windingPinionX} mm`]] },
  sliding_pinion: { chapter: 10, what: 'The clutch of the keyless works. Square-holed so it always turns with the stem, it slides outward to drive the winding pinion, or inward to drive the setting wheel.', numbers: [['Shift', '0.8 mm']] },
  setting_lever: { chapter: 10, what: 'Pivots when you pull the crown, its pin riding in the stem’s groove. It moves the yoke and holds the stem in either position.', numbers: [['Positions', '2']] },
  yoke: { chapter: 10, what: 'A forked arm that holds the sliding pinion. The setting lever pushes it to shift the pinion between winding and setting.', numbers: [] },
  yoke_spring: { chapter: 10, what: 'Keeps the yoke, and so the sliding pinion, pressed towards the winding pinion whenever the crown is pushed home.', numbers: [] },
  // ---- power
  barrel: { name: 'Mainspring barrel', chapter: 3, what: 'The toothed drum that holds the mainspring. As the spring unwinds it turns the barrel, whose 78 teeth drive the centre pinion and the whole going train.', numbers: [['Teeth', String(G.barrelTeeth.z)], ['Turns', '1 / 6 h 30 min'], ['Bore', '14.0 mm']] },
  mainspring: { chapter: 3, what: 'The watch’s only source of energy: a long ribbon of hardened alloy coiled inside the barrel. Wound tight around the arbor it stores enough energy for about 45 hours.', numbers: [['Reserve', '≈ 45 h'], ['Barrel turns', '≈ 7']] },
  barrel_arbor: { chapter: 3, what: 'The axle at the centre of the barrel. The spring’s inner end hooks onto it; winding turns it through the ratchet wheel, which sits on its square.', numbers: [['Core radius', '1.3 mm']] },
  barrel_lid: { chapter: 3, what: 'Snaps into the open end of the barrel to close the spring in.', numbers: [] },
  ratchet_wheel: { chapter: 4, what: 'Sits on the square of the barrel arbor, on top of the barrel bridge. Driven by the crown wheel, it winds the spring; the click stops it turning back.', numbers: [['Teeth', String(G.ratchetWheel.z)]] },
  crown_wheel: { chapter: 4, what: 'Driven by the winding pinion on the stem, it turns the ratchet wheel. It sits on the barrel bridge, in view through the caseback.', numbers: [['Teeth', String(G.crownWheel.z)]] },
  click: { chapter: 4, what: 'A small pawl that rides over the ratchet teeth while you wind and catches them the other way, so the spring cannot unwind back through the crown.', numbers: [] },
  click_spring: { chapter: 4, what: 'Holds the click against the ratchet wheel.', numbers: [] },
  // ---- going train
  center_wheel: { name: 'Centre wheel', chapter: 5, what: 'The first wheel of the train. Its pinion is driven by the barrel; it turns once an hour, and its arbor passes through to the dial side to carry the cannon pinion and minute hand.', numbers: [['Wheel', String(G.centerWheel.z)], ['Pinion', String(G.centerPinion.z)], ['Turns', '1 / h']] },
  third_wheel: { chapter: 5, what: 'The link between the centre wheel and the fourth wheel. It turns every seven and a half minutes.', numbers: [['Wheel', String(G.thirdWheel.z)], ['Pinion', String(G.thirdPinion.z)], ['Turns', '1 / 7.5 min']] },
  fourth_wheel: { chapter: 5, what: 'Turns exactly once a minute, so its arbor, at six o’clock, carries the small seconds hand. It drives the escape pinion at 10 : 1.', numbers: [['Wheel', String(G.fourthWheel.z)], ['Pinion', String(G.fourthPinion.z)], ['Turns', '1 / min']] },
  // ---- escapement
  escape_wheel: { chapter: 6, what: 'The last wheel of the train, with 15 club-shaped teeth. The pallet fork lets it advance half a tooth, 12 degrees, per beat, and each tooth gives the fork a push on its way past.', numbers: [['Teeth', String(G.escapeWheel.z)], ['Pinion', String(G.escapePinion.z)], ['Turns', '10 / min'], ['Per beat', '12°']] },
  pallet_fork: { chapter: 6, what: 'A lever carrying two ruby pallet stones. It locks and releases the escape wheel in step with the balance, and passes impulse from the wheel to the balance’s impulse jewel.', numbers: [['Pallet stones', '2 ruby'], ['Beats', '5 / s']] },
  pallet_bridge: { chapter: 6, what: 'A small bridge carrying the upper jewel of the pallet fork’s arbor.', numbers: [] },
  // ---- balance
  balance_wheel: { chapter: 7, what: 'The oscillator: a wheel that swings 270 degrees either way, 2.5 times a second, timed by the hairspring. On its staff, the roller carries the ruby impulse jewel that works the fork.', numbers: [['Frequency', '2.5 Hz'], ['Amplitude', '270°'], ['Impulse jewel', 'r 0.9 mm']] },
  hairspring: { chapter: 7, what: 'The spiral spring that makes the balance return. Its stiffness and the balance’s inertia set the period, 0.4 seconds, nearly independent of how far the balance swings.', numbers: [['Period', '0.4 s'], ['Beats / h', '18,000']] },
  balance_cock: { chapter: 7, what: 'The bridge over the balance, fixed at one end. It carries the upper balance jewels in a shock-protection setting, the regulator that adjusts the rate, and the stud that holds the hairspring.', numbers: [['Height', 'z −4.0 to −3.5 mm']] },
  // ---- bridges
  barrel_bridge: { chapter: 8, what: 'Covers the barrel and centre wheel and carries their upper bearings. The crown wheel and ratchet wheel sit on top of it. Finished with Côtes de Genève and polished bevels.', numbers: [['Plate', 'z −4.0 to −3.3 mm'], ['Anglage', '0.12 mm']] },
  train_bridge: { chapter: 8, what: 'Covers the third, fourth and escape wheels and carries their upper jewels.', numbers: [['Plate', 'z −4.0 to −3.3 mm'], ['Anglage', '0.12 mm']] },
  jewels_bridges: { name: 'Bridge jewels', chapter: 8, what: 'The upper bearings of the train, synthetic rubies set in the bridges.', numbers: [['Material', 'Synthetic ruby']] },
  screws_barrel_bridge: { name: 'Barrel bridge screws', chapter: 8, what: 'Hold the barrel bridge to the mainplate.', numbers: [] },
  screws_train_bridge: { name: 'Train bridge screws', chapter: 8, what: 'Hold the train bridge to the mainplate.', numbers: [] },
}

/** Display name for a part. */
export const partName = (id: string) => PART_COPY[id]?.name ?? PARTS.find((p) => p.id === id)?.label ?? id

if (import.meta.env.DEV) {
  const missing = PARTS.filter((p) => !PART_COPY[p.id]).map((p) => p.id)
  if (missing.length) console.warn('[content] parts without copy:', missing)
}
