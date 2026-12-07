/**
 * THE STORY of Calibre G-02, the tourbillon: copy and camera keyframes, in reading order. Same
 * builder and pose vocabulary as G-01 (src/content/poses.ts); a beat only states what changes.
 *
 * G-02 is a skeleton: the dial is an open chapter ring with an aperture over the cage at
 * movement (9.2, −8.6), between four and five o'clock, and the plate is opened under the cage.
 * The story starts from the face (flip 0) and turns the watch over (flip 1) only where the
 * cage has to be seen from behind, under its bridge. Parts in the cage move with it, and how far it has turned when a beat comes up depends
 * on how long the reader took, so close-ups frame the whole cage rather than one point on it.
 * `at` on a cage part is in cage-frame mm (origin on the cage axis) and follows the cage round.
 */
import type { Pose } from '@/state/stage'
import { byId } from '@/data/registry'
import { G02_PARTS } from '@/data/parts.g02'
import type { Block, Beat, Chapter, Spec } from '../types'
import {
  START, ANCHOR, edit, makeAim, all, set, nudge, fmtPeriod, type Anchors, type PoseEdit,
  WATCH_RIGHT, OUTSIDE, SHIFT_UP,
} from '../poses'
import M from '@spec/movement.g02.json'

const G = M.gears
const z = (k: keyof typeof G) => G[k].z
const CAGE_XY = M.keepOut.cageSwing.center as [number, number]
const C = M.cage
const [CX, CY] = CAGE_XY

// ---------------------------------------------------------------- aiming
const at = (z: number): [number, number, number] => [CX, CY, z]
const ANCHORS: Anchors = {
  ...ANCHOR,
  fourth_wheel: [...M.arbors.fourth.xy, -1.43] as [number, number, number],
  // in-cage parts turn round the cage axis: aim at the axis
  escape_wheel: at(-1.75), pallet_fork: at(-1.75), balance_wheel: at(-2.38), hairspring: at(-2.71),
  tourbillon_cage: at(-2.3), jewels_cage: at(-2.3), screws_cage: at(-3.2),
  fixed_wheel: at(-1.18), tourbillon_bridge: at(-3.75),
}
const { aim } = makeAim(byId(G02_PARTS), ANCHORS)

/** cage-frame points (for `at` on cage parts) */
const ESC: [number, number] = [C.escapeXY[0], C.escapeXY[1]]

/** Cage speed for a live label: "1 turn / min · here 6 s" */
const cageSub = (p: Pose) => {
  const real = 60, shown = real / p.timeScale
  return Math.abs(p.timeScale - 1) < 0.05 ? fmtPeriod(real) : `${fmtPeriod(real)} · here ${fmtPeriod(shown).replace(/^1 turn \/ /, '')}`
}

// ---------------------------------------------------------------- builder
let cur: Pose = START
const beat = (e: PoseEdit, blocks: Block[], extra: Partial<Omit<Beat, 'pose' | 'blocks'>> = {}): Beat => {
  cur = edit(cur, e)
  return { pose: cur, blocks, ...extra }
}
const p = (text: string): Block => ({ k: 'p', text })
const lede = (text: string): Block => ({ k: 'lede', text })
const specs = (...items: Spec[]): Block => ({ k: 'specs', items })

/** the bare movement, bridge side */
const NAKED = { ...all(1), ...set(OUTSIDE, 0) }
const MOVEMENT_ONLY = { ...NAKED, dial: 0, hands: 0 }
/** a watch standing upright with 12 o'clock up, its back towards a camera at az 90 */
const UPRIGHT = { flip: 0.5, spin: -90 }
/** the camera azimuth that faces the dial of an upright watch */
const DIAL_AZ = -84
/** the cage seen through the dial aperture */
const APERTURE = { az: -8, el: 70 }

// ================================================================= 00 HERO
const hero: Chapter = {
  id: 'hero', title: 'Tourbillon', rail: 'Tourbillon', side: 'left',
  beats: [
    beat({
      cam: { target: [0, -1, 0], az: -8, el: 64, dist: 128, fov: 28, shift: [0.245, 0.01] },
      flip: 0, spin: 0, explode: 0, opacity: all(1), timeScale: 1, wound: -1, dof: 0.15,
    }, [{ k: 'hero' }], { head: true, size: 1.15 }),
  ],
}

// ================================================================= 01 GRAVITY
const gravity: Chapter = {
  id: 'gravity', title: 'The problem with gravity', rail: 'Gravity', side: 'left',
  beats: [
    beat({
      cam: { target: [0, 0, 0], az: DIAL_AZ, el: 8, dist: 150, shift: WATCH_RIGHT },
      ...UPRIGHT, explode: 0, opacity: all(1), timeScale: 1, dof: 0.08,
    }, [
      lede('A balance keeps its best time lying flat. Stood on edge, it is pulled by gravity in a way that depends on how the watch sits.'),
      p('A pocket watch spent most of its day like this, upright in a waistcoat pocket, and it was in this position that its rate went wrong.'),
    ], { head: true }),
    beat({
      cam: { target: aim('balance_wheel'), az: DIAL_AZ, el: 8, dist: 52 },
      opacity: { crystal: 0, hands: 0 },
      focus: ['balance_wheel', 'hairspring'], dim: 0.6,
      labels: [{ part: 'balance_wheel', title: 'Balance', sub: '2.5 Hz' }],
    }, [
      p('No balance is perfectly poised. If its centre of mass sits a few thousandths of a millimetre off the staff, gravity helps the swing on one side of each oscillation and holds it back on the other. Which way that tips the rate depends on where the heavy spot is when the watch stands up, and a hairspring that does not breathe evenly about its centre adds an error of its own.'),
      p('Lying flat, gravity pulls along the staff and both errors all but disappear.'),
    ]),
    beat({
      cam: { target: [0, 0, 0], az: DIAL_AZ, el: 10, dist: 132, shift: WATCH_RIGHT },
      flip: 0.5, spin: 0, opacity: all(1),
    }, [
      p('Watchmakers check a movement in several positions: dial up, dial down, and upright with the crown up, down, left or right. Each upright position puts the heavy spot somewhere else and gives a different rate. A watch adjusted well lying flat could gain or lose many seconds a day standing up.'),
      specs(
        { label: 'Positions tested', value: 6 },
        { label: 'Balance', value: 2.5, unit: 'Hz', decimals: 1 },
        { label: 'Amplitude', value: M.balanceAmplitudeDeg, unit: '°' },
      ),
    ]),
  ],
}

// ================================================================= 02 THE IDEA
const idea: Chapter = {
  id: 'idea', title: 'Breguet’s idea', rail: 'The idea', side: 'left',
  beats: [
    beat({
      cam: { target: at(0), ...APERTURE, dist: 64, shift: WATCH_RIGHT },
      flip: 0, spin: 0, opacity: all(1), explode: 0, timeScale: 10, dof: 0.1,
    }, [
      lede('In 1801 Abraham-Louis Breguet patented a way round it: keep the regulator turning, so that no position lasts.'),
      p('Carry the balance, its spring and the escapement round in a frame that turns steadily, and the heavy spot points down, then sideways, then up, then sideways again. The errors of the upright positions follow one another round each turn and largely cancel. Breguet called the frame a tourbillon, a whirlwind. Here it turns ten times faster than life.'),
    ], { head: true, live: (pp) => [{ part: 'tourbillon_cage', title: 'Tourbillon cage', sub: cageSub(pp) }] }),
    beat({
      cam: { target: at(-1), ...APERTURE, dist: 40, shift: WATCH_RIGHT },
      opacity: { ...all(1), crystal: 0, hands: 0 }, timeScale: 1,
    }, [
      p('In this movement the cage turns once a minute, the usual choice. Nothing in the regulator is new. The balance, hairspring, pallet fork and escape wheel are G-01’s, built at 0.6 times the size, so that the whole cage fits in a circle about 11 millimetres across.'),
      specs(
        { label: 'Patented', value: '1801' },
        { label: 'Cage', value: '1 turn / min' },
        { label: 'Diameter', value: '≈ 11 mm' },
        { label: 'Scale', value: 0.6, unit: '× G-01', decimals: 1 },
      ),
    ], { live: (pp) => [{ part: 'tourbillon_cage', title: 'Tourbillon cage', sub: cageSub(pp) }] }),
  ],
}

// ================================================================= 03 THE SKELETON
const skeleton: Chapter = {
  id: 'skeleton', title: 'The skeleton', rail: 'Skeleton', side: 'left',
  beats: [
    beat({
      cam: { target: [1, -2, 0], az: -10, el: 58, dist: 92, shift: WATCH_RIGHT },
      flip: 0, opacity: { ...all(1), ...set(OUTSIDE, 0), hands: 0 }, timeScale: 1, dof: 0.1,
      focus: ['dial', 'mainplate'], dim: 0.3,
      labels: [
        { part: 'dial', title: 'Chapter ring', at: [-13.5, 7.8, 1.5] },
        { part: 'mainplate', title: 'Mainplate', sub: 'Open-worked', at: [-4.13, -4.51, 0] },
      ],
    }, [
      lede('To show the cage from the front, most of the dial and the plate have been cut away.'),
      p('The dial is only a chapter ring, with a small-seconds ring at six held on slim arms and a round opening between four and five o’clock for the cage. Inside the ring there is no dial at all. The mainplate is opened the same way: a rim, a boss round every jewel, pivot, screw and pillar, and curved arms joining them. Under the cage almost all of it is gone, except one polished bar that carries the cage’s lower jewel and the fixed wheel.'),
    ], { head: true }),
    beat({
      cam: { target: [1, -2, -2], az: -16, el: 56, dist: 92, shift: WATCH_RIGHT },
      flip: 1, opacity: { ...all(1), ...set(OUTSIDE, 0) },
      focus: ['barrel_bridge', 'train_bridge', 'tourbillon_bridge', 'mainplate'], dim: 0.3,
      labels: [
        { part: 'barrel_bridge', title: 'Barrel bridge', at: [-12.8, 11.4, -3.95] },
        { part: 'train_bridge', title: 'Train bridge' },
        { part: 'tourbillon_bridge', title: 'Tourbillon bridge' },
      ],
    }, [
      p('Every part still needs a seat, so the cutting stops at the metal that holds something: nothing is taken from round a jewel, a screw or a pivot, and no arm is narrower than 0.8 millimetres, so the plate stays stiff. The bridges on the back are open-worked in the same way. Their flat faces are plated in dark ruthenium and their edges are bevelled and polished, so each part stands out against the one behind it.'),
    ]),
  ],
}

// ================================================================= 04 THE CAGE
const IN_CAGE = ['balance_wheel', 'hairspring', 'pallet_fork', 'escape_wheel']
const CAGE_AZ = 16
/** the cage a little left of the usual watch-right, so its callouts have room before the rail */
const CAGE_R: [number, number] = [0.13, 0]
const cage: Chapter = {
  id: 'cage', title: 'The cage', rail: 'The cage', side: 'left',
  beats: [
    beat({
      cam: { target: nudge(at(-2.2), CAGE_AZ, 1, -1.2), az: CAGE_AZ, el: 64, dist: 34, shift: CAGE_R },
      flip: 1, opacity: MOVEMENT_ONLY, explode: 0, hide: ['tourbillon_bridge'], timeScale: 0.5, dof: 0.1,
      focus: IN_CAGE, dim: 0.9,
      labels: [
        { part: 'balance_wheel', title: 'Balance' },
        { part: 'hairspring', title: 'Hairspring' },
        { part: 'pallet_fork', title: 'Pallet fork' },
        { part: 'escape_wheel', title: 'Escape wheel', sub: `${z('escapeWheel')} teeth` },
      ],
    }, [
      lede('Four working parts ride in the cage: the balance, the hairspring, the pallet fork and the escape wheel.'),
      p('Seen from the back, with the tourbillon bridge lifted off. Together they are the whole regulating organ of G-01, the escapement and its oscillator, and they work here exactly as they did there. Shown at half speed.'),
    ], { head: true }),
    beat({
      cam: { target: nudge(at(-2.2), CAGE_AZ + 14, 1, -1.2), az: CAGE_AZ + 14, el: 40, dist: 32 },
      hide: ['tourbillon_bridge'], timeScale: 0.5,
      focus: ['tourbillon_cage', 'jewels_cage', 'screws_cage'], dim: 0.45,
      labels: [
        { part: 'tourbillon_cage', title: 'Lower plate', sub: `${z('cageWheel')} teeth`, at: [4.55, 0, -1.43] },
        { part: 'tourbillon_cage', title: 'Pillar', at: [0, 4.12, -2.3] },
        { part: 'tourbillon_cage', title: 'Upper bar', sub: 'Holds the balance jewel', at: [0, 1.9, -3.18] },
      ],
    }, [
      p('The frame that carries them is one rigid part. Its lower plate is a wheel with 84 teeth. Pillars rise from it to an upper bar, which holds the top jewel of the balance staff. Small cocks inside the frame carry the arbors of the escape wheel and the fork, and the hairspring’s outer end is pinned to a stud on the frame, so the spring turns with everything else.'),
    ]),
    beat({
      cam: { target: [CX, CY, -10], az: CAGE_AZ + 30, el: 11, dist: 104, shift: WATCH_RIGHT },
      explode: { ...all(0), tourbillon: 1, escapement: 1, balance: 1 }, hide: [], timeScale: 0.5,
      opacity: { ...all(0), tourbillon: 1, escapement: 1, balance: 1, plate: 0.35, train: 0.1 },
      labels: [
        { part: 'tourbillon_bridge', title: 'Tourbillon bridge' },
        { part: 'tourbillon_cage', title: 'Cage' },
        { part: 'hairspring', title: 'Balance and hairspring' },
        { part: 'escape_wheel', title: 'Escape wheel and fork' },
        { part: 'fixed_wheel', title: 'Fixed wheel' },
      ],
    }, [
      p('Lifted apart along its axis, the tourbillon is five layers: the bridge, the cage, the balance with its spring, the escape wheel and fork, and at the bottom the fixed wheel, screwed to the plate.'),
    ]),
    beat({
      cam: { target: nudge(at(-3.2), CAGE_AZ, 1, -1.5), az: CAGE_AZ, el: 52, dist: 40 },
      explode: 0, opacity: MOVEMENT_ONLY, timeScale: 1,
      focus: ['tourbillon_bridge', 'tourbillon_cage', 'jewels_cage', 'jewels_bridges'], dim: 0.4,
      labels: [{ part: 'tourbillon_bridge', title: 'Tourbillon bridge', sub: 'Upper jewel of the cage' }],
    }, [
      p('Over the cage is the tourbillon bridge, screwed to the plate. It holds the jewel for the cage’s upper pivot; the lower pivot passes through the centre of the fixed wheel into a jewel in the polished bar across the plate. Those two jewels bring the count from G-01’s seventeen to nineteen.'),
      specs(
        { label: 'Jewels', value: M.jewels },
        { label: 'Cage teeth', value: z('cageWheel') },
        { label: 'Diameter', value: '≈ 11 mm' },
        { label: 'Height', value: 'z −3.3 to −1.4' },
      ),
    ]),
  ],
}

// ================================================================= 05 THE FIXED WHEEL
// Seen from the dial through the aperture and the opened plate: the spoked fixed wheel is the
// nearest part of the tourbillon, the escape pinion meshes on its rim, the cage's lower plate and
// the fourth wheel sit just behind.
const fixedOpacity = { ...all(1), ...set(OUTSIDE, 0), hands: 0 }
const FIX_AZ = -8
const fixed: Chapter = {
  id: 'fixed', title: 'The fixed wheel', rail: 'Fixed wheel', side: 'right', accent: 'ruby',
  beats: [
    beat({
      cam: { target: at(-1.3), az: FIX_AZ, el: 60, dist: 40, shift: [-0.2, 0] },
      flip: 0, spin: 0, explode: 0, opacity: fixedOpacity, hide: [], timeScale: 0.25, dof: 0.08,
      focus: ['fixed_wheel'], dim: 0.5,
      labels: [
        { part: 'fixed_wheel', title: 'Fixed wheel', sub: `${z('fixedWheel')} teeth` },
        { part: 'mainplate', title: 'Cage bar', sub: 'Carries the lower jewel', at: [CX - 3 * Math.cos(Math.PI / 9), CY - 3 * Math.sin(Math.PI / 9), -0.2] },
      ],
    }, [
      lede('Under the cage is a wheel that never turns.'),
      p('The fixed wheel has seventy teeth and is screwed to the polished bar across the plate, on the same axis as the cage. From the dial it is the nearest part of the tourbillon: a thin toothed ring on slim spokes, with the cage turning behind it.'),
    ], { head: true }),
    beat({
      cam: { target: at(-1.3), az: FIX_AZ, el: 72, dist: 30, shift: [-0.2, 0] }, timeScale: 0.2,
      focus: ['fixed_wheel', 'escape_wheel'], dim: 0.55,
      labels: [
        { part: 'escape_wheel', title: 'Escape pinion', sub: `${z('escapePinion')} leaves`, at: [ESC[0], ESC[1], -1.19] },
        { part: 'fixed_wheel', title: 'Fixed wheel', sub: `${z('fixedWheel')} teeth` },
      ],
    }, [{ k: 'step', n: `${z('fixedWheel')} : ${z('escapePinion')}`, name: 'Escape pinion on the fixed wheel', sub: '10 : 1',
      text: 'The escape pinion, seven leaves on the plate end of the escape wheel’s arbor, meshes with the fixed wheel. As the cage turns it carries the pinion round the fixed wheel like a planet round the sun, and the pinion has to roll: ten turns for one trip round the seventy teeth. Slowed five times here, so you can see it walk from tooth to tooth.' }]),
    beat({
      cam: { target: at(-1.6), az: FIX_AZ, el: 64, dist: 34, shift: [-0.2, 0] }, timeScale: 0.2,
      focus: ['escape_wheel', 'pallet_fork', 'balance_wheel', 'hairspring', 'fixed_wheel'], dim: 0.5,
      labels: [
        { part: 'pallet_fork', title: 'Pallet fork', sub: 'Releases half a tooth per beat' },
        { part: 'balance_wheel', title: 'Balance', sub: 'Still 2.5 Hz' },
      ],
    }, [
      p('That rolling is what drives the escape wheel. The pallet fork still holds it and releases half a tooth at each beat, so the cage can only move when the escape wheel steps: 1.2 degrees of cage for every beat. Meanwhile the balance swings on, two and a half times a second, as if nothing had changed.'),
    ]),
    beat({
      cam: { target: [(CX + M.arbors.fourth.xy[0]) / 2, (CY + M.arbors.fourth.xy[1]) / 2, -1.4], az: 96, el: 62, dist: 52 },
      timeScale: 1, opacity: { ...fixedOpacity, dial: 0 },
      focus: ['fourth_wheel', 'tourbillon_cage', 'fixed_wheel', 'escape_wheel'], dim: 0.9,
      labels: [
        { part: 'fourth_wheel', title: 'Fourth wheel', sub: `${z('fourthWheel')} teeth · 1 turn / min` },
        { part: 'tourbillon_cage', title: 'Cage wheel', sub: `${z('cageWheel')} teeth · 1 turn / min`, at: [-4.55, 0.4, -1.43] },
      ],
    }, [
      p('The drive comes from the fourth wheel. In G-01 it turned the escape pinion directly; here it has 84 teeth and meshes with the cage’s lower plate, 84 to 84, so the cage turns once a minute, the other way. The cage has become the last wheel of the train: the fourth wheel pushes it round, the cage presses the escape pinion against the fixed wheel, and the escapement decides when either may move.'),
      { k: 'chain', items: [
        { name: 'Fourth wheel', value: String(z('fourthWheel')) }, { name: 'Cage wheel', value: String(z('cageWheel')) },
        { name: 'Escape pinion', value: String(z('escapePinion')) }, { name: 'Fixed wheel', value: String(z('fixedWheel')) },
      ] },
    ]),
  ],
}

// ================================================================= 06 ONE MINUTE
const minute: Chapter = {
  id: 'minute', title: 'One minute', rail: 'One minute', side: 'left',
  beats: [
    beat({
      cam: { target: [4.6, -8, 0], az: -8, el: 66, dist: 125, shift: [0.22, 0] },
      flip: 0, spin: 0, explode: 0, opacity: { ...all(1), crystal: 0 }, hide: [], timeScale: 10, dof: 0.1,
    }, [
      lede('Three hundred beats make one turn of the cage.'),
      p('Each beat lets the escape wheel advance 12 degrees relative to the cage, and the cage 1.2 degrees. At 300 beats a minute, 18,000 an hour, the cage turns once a minute, exactly as the fourth wheel does, so the seconds hand stays where it was in G-01, on the fourth wheel’s arbor at six. For every turn of the cage the escape wheel makes ten turns inside it. Ten times faster than life here.'),
    ], { head: true, live: (pp) => [
      { part: 'tourbillon_cage', title: 'Cage', sub: cageSub(pp) },
      { part: 'hand_seconds', title: 'Seconds hand', sub: cageSub(pp) },
    ] }),
    beat({
      cam: { target: [0, -1, 0], az: -10, el: 58, dist: 112, shift: WATCH_RIGHT },
      opacity: all(1), timeScale: 1,
    }, [
      p('On a wrist the watch changes position all day, so the upright errors a tourbillon was made to average are already mixed, and a well-poised modern balance has smaller errors to begin with. The tourbillon adds parts, weight and friction at the most delicate point of the movement, and it is difficult to make and adjust. In a wristwatch it is mostly a display of the maker’s skill, and a good thing to watch.'),
      specs(
        { label: 'Beats / min', value: 300 },
        { label: 'Cage per beat', value: 1.2, unit: '°', decimals: 1 },
        { label: 'Escape : cage', value: '10 : 1' },
        { label: 'Beats / h', value: M.beatsPerHour, group: true },
        { label: 'Jewels', value: M.jewels },
      ),
    ]),
  ],
}

// ================================================================= 07 REASSEMBLY
const finale: Chapter = {
  id: 'reassembly', title: 'Reassembly', rail: 'Reassembly', side: 'left',
  beats: [
    beat({
      cam: { target: [0, -1, 0], az: -14, el: 54, dist: 130, shift: WATCH_RIGHT },
      flip: 0, explode: 0, opacity: all(1), hide: [], timeScale: 1, wound: -1, dof: 0.12,
    }, [
      lede('Put it back together.'),
      p('The cage under its bridge, the bridges on the plate, the chapter ring and hands on the other side, the case around it all. From the front the cage turns in its opening between four and five, once a minute, in step with the seconds hand at six; through the display back you can watch it from behind.'),
    ], { head: true }),
    beat({
      cam: { target: [0, -1, -1], az: 0, el: 70, dist: 180, shift: [0, 0.23 * SHIFT_UP] },
    }, [{ k: 'cta' }], { size: 1.1 }),
  ],
}

export const G02_CHAPTERS: Chapter[] = [hero, gravity, idea, skeleton, cage, fixed, minute, finale]
