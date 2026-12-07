/**
 * Calibre G-02's editorial copy, keyed by PartId: shown in explore mode. Parts unchanged from G-01
 * keep G-01's copy (without a "replay chapter" link unless the G-02 story covers them); the
 * tourbillon parts and the parts whose job changed are written here.
 * `chapter` indexes G02_CHAPTERS (src/content/g02/chapters.ts).
 */
import type { PartCopy, System } from '../types'
import { G01_COPY } from '../g01/parts'
import M from '@spec/movement.g02.json'

const G = M.gears

/** G-02 chapter indices */
export const CH = { hero: 0, gravity: 1, idea: 2, skeleton: 3, cage: 4, fixed: 5, minute: 6, close: 7 } as const

export const G02_SYSTEMS: System[] = [
  { id: 'power', title: 'Power', groups: ['power'] },
  { id: 'keyless', title: 'Winding and setting', groups: ['keyless'] },
  { id: 'train', title: 'Going train', groups: ['train'] },
  { id: 'tourbillon', title: 'Tourbillon', groups: ['tourbillon'] },
  { id: 'escapement', title: 'Escapement, in the cage', groups: ['escapement'] },
  { id: 'balance', title: 'Balance, in the cage', groups: ['balance'] },
  { id: 'display', title: 'Motion works and hands', groups: ['motion', 'hands', 'dial'] },
  { id: 'frame', title: 'Plate and bridges', groups: ['plate', 'bridges'] },
  { id: 'case', title: 'Case', groups: ['case', 'crystal', 'caseback'] },
]

/** G-01 copy without its chapter link (G-01's chapter numbers mean nothing here). */
const base = Object.fromEntries(
  Object.entries(G01_COPY).map(([id, c]) => [id, { ...c, chapter: undefined }]),
) as Record<string, PartCopy>

const own: Record<string, PartCopy> = {
  // ---- the tourbillon
  tourbillon_cage: {
    chapter: CH.cage,
    what: 'The frame that carries the regulating organ round once a minute. Its lower plate is a wheel of 84 teeth, driven by the fourth wheel. Pillars join it to an upper bar that holds the balance’s upper jewel; small cocks inside it carry the escape wheel and pallet fork, and the hairspring’s stud is fixed to it.',
    numbers: [['Teeth', String(G.cageWheel.z)], ['Turns', '1 / min'], ['Diameter', '≈ 11 mm'], ['Sense', 'Anticlockwise from the dial']],
  },
  fixed_wheel: {
    chapter: CH.fixed,
    what: 'A wheel of 70 teeth screwed to the polished bar across the plate’s opening, on the cage’s axis. It never turns. The escape pinion, carried round by the cage, rolls on it, and that rolling is what turns the escape wheel. It is a thin toothed ring on slim spokes, so the cage can be seen through it from the dial.',
    numbers: [['Teeth', String(G.fixedWheel.z)], ['Turns', 'None'], ['Meshes with', `Escape pinion, ${G.escapePinion.z}`]],
  },
  tourbillon_bridge: {
    chapter: CH.cage,
    what: 'The fixed bridge over the cage, screwed to the mainplate. It carries the jewel for the cage’s upper pivot; the lower pivot passes through the centre of the fixed wheel into a jewel in the bar across the plate. Open-worked and waisted, with bevelled, polished edges.',
    numbers: [['Height', 'z −4.0 to −3.5 mm']],
  },
  jewels_cage: {
    name: 'Cage jewels',
    chapter: CH.cage,
    what: 'The bearings that ride in the cage: the hole and cap jewels of the balance staff and the jewels of the escape wheel and pallet fork arbors. In G-01 these sat in the plate, the bridges and the balance cock.',
    numbers: [['Material', 'Synthetic ruby']],
  },
  screws_cage: {
    name: 'Cage screws',
    chapter: CH.cage,
    what: 'The screws that hold the cage together. Everything in the cage is kept as light as possible, because the fourth wheel has to carry all of it round once a minute.',
    numbers: [],
  },
  // ---- parts whose job changed
  fourth_wheel: {
    chapter: CH.fixed,
    what: 'Still turns exactly once a minute and still carries the small seconds hand at six. In G-02 it has 84 teeth and drives the cage’s lower plate 1 : 1, so the cage also turns once a minute, in the opposite direction.',
    numbers: [['Wheel', String(G.fourthWheel.z)], ['Pinion', String(G.fourthPinion.z)], ['Turns', '1 / min'], ['Drives', `Cage wheel, ${G.cageWheel.z}`]],
  },
  escape_wheel: {
    chapter: CH.fixed,
    what: 'Rides in the cage, built at 0.6 times the size of G-01’s. Its 7-leaf pinion meshes with the fixed wheel, so as the cage carries it round the pinion is made to turn. The pallet fork still lets it advance 12 degrees per beat; relative to the cage it turns ten times a minute.',
    numbers: [['Teeth', String(G.escapeWheel.z)], ['Pinion', String(G.escapePinion.z)], ['Per beat', '12°'], ['In the cage', '10 turns / min']],
  },
  pallet_fork: {
    chapter: CH.cage,
    what: 'Rides in the cage on its own arbor, between the escape wheel and the balance. It works exactly as in G-01: it locks and releases the escape wheel in step with the balance and passes impulse to the impulse jewel, five times a second.',
    numbers: [['Pallet stones', '2 ruby'], ['Beats', '5 / s']],
  },
  balance_wheel: {
    chapter: CH.gravity,
    what: 'The oscillator, 0.6 times the size of G-01’s and mounted on the cage’s axis. It swings 270 degrees either way, 2.5 times a second, while the cage carries it round once a minute.',
    numbers: [['Frequency', '2.5 Hz'], ['Amplitude', '270°'], ['Impulse jewel', 'r 0.54 mm']],
  },
  hairspring: {
    chapter: CH.cage,
    what: 'The spiral spring that returns the balance. Its outer end is pinned to a stud on the cage rather than on a balance cock, so the whole spring turns with the cage.',
    numbers: [['Period', '0.4 s'], ['Turns', '13'], ['Beats / h', '18,000']],
  },
  hand_seconds: {
    ...G01_COPY.hand_seconds,
    chapter: CH.minute,
    what: 'The small seconds hand, at six o’clock, on the fourth wheel’s arbor. The cage turns at the same rate in the opposite direction, so the hand and the cage both complete a turn each minute.',
  },
  // ---- re-made frame parts
  train_bridge: { ...G01_COPY.train_bridge, chapter: CH.skeleton, what: 'Covers the third and fourth wheels and carries their upper jewels; the escape wheel’s jewels have moved into the cage. Open-worked like the barrel bridge, and cut round the cage so it can turn.' },
  caseback_crystal: { ...G01_COPY.caseback_crystal, chapter: undefined, what: 'A sapphire window in the caseback. The tourbillon is mounted on this side of the movement, so from here you see the cage from behind, under its bridge.' },
  mainplate: {
    ...G01_COPY.mainplate, chapter: CH.skeleton,
    what: 'The foundation of the movement, cut away to a skeleton: a rim, a boss round every jewel, pivot, screw and pillar, and curved arms joining them. Under the cage it is opened almost completely, leaving one polished bar that carries the cage’s lower jewel and the fixed wheel. The flats are plated in dark ruthenium, the edges bevelled and polished.',
  },
  barrel_bridge: { ...G01_COPY.barrel_bridge, chapter: CH.skeleton, what: 'Covers the barrel and centre wheel and carries their upper bearings; the crown wheel and ratchet wheel sit on top of it. Open-worked to arms and bosses, with Côtes de Genève on ruthenium-plated flats and polished bevels. One arm carries the engraving.' },
  dial: {
    chapter: CH.skeleton,
    what: 'Not a full dial but a chapter ring, with polished baton markers, a printed minute track and a small-seconds ring at six held on slim arms. A round opening between four and five o’clock, framed by a polished bevel, shows the tourbillon. Inside the ring there is no dial at all.',
    numbers: [['Aperture', '≈ 10 mm across'], ['Seconds', 'Ring at 6']],
  },
  hand_minute: { ...G01_COPY.hand_minute, chapter: undefined, what: 'An open-worked sword hand in polished steel with a lume tip, so the movement shows through it. Pressed onto the cannon pinion’s tube, it turns once an hour with the centre wheel and slips with the cannon pinion when you set the time.' },
  hand_hour: { ...G01_COPY.hand_hour, chapter: undefined, what: 'An open-worked sword hand like the minute hand, pressed onto the hour wheel’s tube. The motion works turn it once for every twelve turns of the minute hand.' },
}

export const G02_COPY: Record<string, PartCopy> = { ...base, ...own }
