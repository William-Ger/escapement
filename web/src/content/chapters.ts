/**
 * THE STORY: every chapter's copy and every camera/scene keyframe, in reading order.
 *
 * Each chapter is a list of beats. A beat is one block of copy plus the Pose the watch holds
 * while that copy sits at the reading line; between beats the driver eases from one pose to
 * the next (src/story/timeline.ts). Poses are built by chaining `edit()` from the previous
 * beat, so a beat only states what changes. Tune poses here and nowhere else.
 *
 * Layout: `side` says where the copy sits on wide screens; the watch is parked on the other
 * side with cam.shift. Narrow screens are adapted in one place (src/story/adapt.ts).
 */
import type { Pose } from '@/state/stage'
import {
  START, edit, aim, aimBetween, all, naked, set, nudge, trainLabels, type PoseEdit,
  WATCH_RIGHT, WATCH_LEFT, OUTSIDE, SHIFT_UP, G, M,
} from './poses'

// ---------------------------------------------------------------- types
export interface Spec { label: string; value: number | string; unit?: string; decimals?: number; group?: boolean }
export type Block =
  | { k: 'lede'; text: string }
  | { k: 'p'; text: string }
  | { k: 'step'; n: string; name: string; sub?: string; text: string }
  | { k: 'chain'; items: { name: string; value?: string }[]; result?: string }
  | { k: 'specs'; items: Spec[] }
  | { k: 'hero' }
  | { k: 'cta' }

export interface Beat {
  pose: Pose
  blocks: Block[]
  /** first beat of a chapter carries the plate number and title */
  head?: boolean
  /** labels computed from the live interpolated pose (e.g. wheel speeds at the current timeScale) */
  live?: (p: Pose) => Pose['labels']
  /** relative height of the beat's scroll block (1 = default) */
  size?: number
}

export interface Chapter {
  id: string
  title: string
  /** short name for the progress rail */
  rail: string
  side: 'left' | 'right' | 'center'
  accent?: 'brass' | 'ruby'
  beats: Beat[]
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

const z = (k: keyof typeof G) => G[k].z

// ================================================================= 00 HERO
const hero: Chapter = {
  id: 'hero', title: 'Escapement', rail: 'Escapement', side: 'left',
  beats: [
    beat({
      cam: { target: [0, -1, 0], az: -8, el: 64, dist: 126, fov: 28, shift: [0.21, 0.01] },
      flip: 0, explode: 0, opacity: all(1), timeScale: 1, wound: -1, dof: 0.15,
    }, [{ k: 'hero' }], { head: true, size: 1.15 }),
  ],
}

// ================================================================= 01 OPENING THE CASE
const opening: Chapter = {
  id: 'case', title: 'Opening the case', rail: 'The case', side: 'left',
  beats: [
    beat({ cam: { target: [0, 0, -1], az: -28, el: 34, dist: 140, shift: WATCH_RIGHT }, flip: 0.18, dof: 0.1 }, [
      lede('Turn the watch over. Under a sapphire display back sits the part that does the work: the movement.'),
    ], { head: true }),
    beat({ cam: { target: [0, 0, -2], az: -10, el: 58, dist: 130 }, flip: 1 }, [
      p('Watchmakers call the mechanism a movement, and a particular design of movement a calibre. The case, dial and hands are its clothes. The case keeps out dust and water; the dial and hands report what the movement already knows. Take them away and the watch still runs. Take the movement away and what remains is jewellery.'),
    ]),
    beat({
      cam: { target: [0, 0, -10], az: -18, el: 42, dist: 150 },
      explode: { caseback: 1 }, opacity: { caseback: 0.55 },
      labels: [{ part: 'caseback', title: 'Caseback', sub: 'Display back, sapphire' }],
    }, [
      p('This one is Calibre G-01, drawn for this page. It is hand-wound: there is no rotor and no battery, only a spring you tighten with your fingers through the crown. Seventeen synthetic rubies serve as its bearings, and its balance beats 18,000 times an hour, five ticks every second, each one a measured release of the energy you put in.'),
    ]),
    beat({
      cam: { target: [0, 0, -2.5], az: 0, el: 66, dist: 108 },
      explode: { caseback: 1 }, opacity: { caseback: 0 },
      labels: [
        { part: 'balance_wheel', title: 'Balance', sub: '2.5 Hz' },
        { part: 'crown_wheel', title: 'Crown wheel', sub: `${z('crownWheel')} teeth` },
        { part: 'ratchet_wheel', title: 'Ratchet wheel', sub: `${z('ratchetWheel')} teeth` },
      ],
    }, [
      p('Everything that follows happens inside a disc 36.6 millimetres across and under six millimetres thick, dial included.'),
      specs(
        { label: 'Calibre', value: 'G-01' },
        { label: 'Winding', value: 'Manual' },
        { label: 'Jewels', value: 17 },
        { label: 'Beats', value: M.beatsPerHour, unit: '/ h', group: true },
        { label: 'Reserve', value: 45, unit: 'h' },
        { label: 'Diameter', value: M.plateRadius * 2, unit: 'mm', decimals: 1 },
      ),
    ]),
  ],
}

// ================================================================= 02 FIVE JOBS
const LIGHT = { ...all(0.28), ...set(OUTSIDE, 0), dial: 0, hands: 0 }
const fiveOpacity = { ...naked(), dial: 0, hands: 0 }
/** the winding wheels ride on the barrel bridge; with the bridges gone they would float over the train */
const FIVE_HIDE = ['ratchet_wheel', 'crown_wheel', 'click', 'click_spring', 'barrel_lid']
const jobs: Chapter = {
  id: 'jobs', title: 'Five jobs', rail: 'Five jobs', side: 'left',
  beats: [
    beat({
      cam: { target: [1, -1, -3], az: -14, el: 52, dist: 118, shift: WATCH_RIGHT },
      flip: 1, explode: LIGHT, opacity: fiveOpacity, hide: [], dof: 0,
    }, [
      lede('Every mechanical watch, from a railway pocket watch to a tourbillon, does the same five things.'),
      p('Seen from the back with its parts eased apart, the movement sorts itself into five systems, each handing work to the next. Energy flows one way through all of them, from the spring you wound to the hands you read.'),
    ], { head: true }),
    beat({
      cam: { target: aim('barrel', LIGHT), az: -8, el: 62, dist: 76 },
      opacity: { bridges: 0 }, hide: FIVE_HIDE,
      focus: ['barrel', 'mainspring', 'barrel_arbor'], dim: 0.8,
      labels: [{ part: 'barrel', title: 'Power', sub: 'Mainspring in its barrel' }],
    }, [{ k: 'step', n: '01', name: 'Power', sub: 'The mainspring', text: 'A coiled ribbon of steel inside a toothed drum, the barrel. Winding it stores energy; it gives that energy back slowly, over about 45 hours.' }]),
    beat({
      cam: { target: aimBetween(['center_wheel', 'third_wheel', 'fourth_wheel'], LIGHT), az: 6, el: 62, dist: 86 },
      focus: ['center_wheel', 'third_wheel', 'fourth_wheel'], dim: 0.8,
      labels: [{ part: 'third_wheel', title: 'Transmission', sub: 'The going train' }],
    }, [{ k: 'step', n: '02', name: 'Transmission', sub: 'The going train', text: 'Wheels and pinions step the barrel’s slow, strong turning up into fast, light turning: one turn every six and a half hours at the barrel becomes ten turns a minute at the escape wheel.' }]),
    beat({
      cam: { target: aimBetween(['escape_wheel', 'pallet_fork'], LIGHT), az: 14, el: 70, dist: 42 },
      hide: [...FIVE_HIDE, 'balance_cock', 'pallet_bridge'],
      focus: ['escape_wheel', 'pallet_fork', 'mainplate', 'jewels_plate'], dim: 1,
      labels: [{ part: 'pallet_fork', title: 'Distribution', sub: 'The escapement' }],
    }, [{ k: 'step', n: '03', name: 'Distribution', sub: 'The escapement', text: 'The escape wheel and pallet fork let the train advance in small, equal steps, half a tooth at a time, and pass a little push to the balance with every step.' }]),
    beat({
      cam: { target: aim('balance_wheel', LIGHT), az: 20, el: 62, dist: 62 },
      hide: FIVE_HIDE,
      focus: ['balance_wheel', 'hairspring', 'balance_cock'], dim: 0.8,
      labels: [{ part: 'balance_wheel', title: 'Regulation', sub: 'Balance and hairspring' }],
    }, [{ k: 'step', n: '04', name: 'Regulation', sub: 'The balance', text: 'A weighted wheel on a hair-thin spring swings to and fro two and a half times a second. It is the watch’s clock. Everything else counts its swings.' }]),
    beat({
      cam: { target: [1.8, 0, 2], az: -6, el: 58, dist: 92 },
      flip: 0, opacity: { ...fiveOpacity, dial: 0, hands: 1 }, explode: { ...LIGHT, hands: 0.28 }, hide: [],
      focus: ['cannon_pinion', 'minute_wheel', 'hour_wheel', 'hand_hour', 'hand_minute', 'hand_seconds'], dim: 0.6,
      labels: [{ part: 'minute_wheel', title: 'Display', sub: 'Motion works and hands' }],
    }, [{ k: 'step', n: '05', name: 'Display', sub: 'Motion works and hands', text: 'On the dial side a small 12-to-1 gear set drives the hour hand from the minute hand’s arbor, and the hands report the count.' }]),
  ],
}

// ================================================================= 03 THE MAINSPRING
// The barrel alone, seen from its open (bridge) side: everything that sits on or around it is
// hidden, the lid floats off on the explode, and `wound` scrubs the coils tight and loose.
const BARREL_X = { ...all(0), power: 1 }
const barrelOnly = { ...all(0), power: 1 }
const BARREL_HIDE = ['ratchet_wheel', 'crown_wheel', 'click', 'click_spring']
const BARREL_C = aim('barrel', BARREL_X)
const spring: Chapter = {
  id: 'mainspring', title: 'The mainspring', rail: 'Mainspring', side: 'right',
  beats: [
    beat({
      cam: { target: nudge(aim('barrel', BARREL_X, -3.5), 30, 1, 3), az: 30, el: 38, dist: 66, shift: [-0.2, 0] },
      flip: 1, explode: BARREL_X, opacity: barrelOnly, hide: BARREL_HIDE, timeScale: 1, wound: 0.55, dof: 0.12,
      labels: [
        { part: 'barrel_lid', title: 'Barrel lid' },
        { part: 'mainspring', title: 'Mainspring' },
        { part: 'barrel', title: 'Barrel', sub: `${z('barrelTeeth')} teeth` },
      ],
    }, [
      lede('All of the watch’s energy lives in one strip of steel, coiled inside a drum.'),
    ], { head: true }),
    beat({
      cam: { target: nudge(BARREL_C, 24, 1, 3), az: 24, el: 60, dist: 60, shift: [-0.2, 0] },
      hide: [...BARREL_HIDE, 'barrel_lid'], wound: 1, dof: 0.1,
      labels: [
        { part: 'mainspring', title: 'Mainspring', sub: 'Fully wound' },
      ],
    }, [
      p('The mainspring is a long, thin ribbon of hardened alloy wound into a spiral inside the barrel. Its inner end hooks onto the barrel arbor; its outer end hooks onto the barrel wall. Winding turns the arbor and wraps the spring tight around it. Left alone, the spring tries to uncoil, and drags the barrel round with it.'),
    ]),
    beat({
      cam: { target: nudge(BARREL_C, 34, 1, 3), az: 34, el: 62, dist: 60 },
      wound: 0.04,
      labels: [{ part: 'mainspring', title: 'Mainspring', sub: 'Run down' }],
    }, [
      p('That pull is torque, and the whole watch runs on it. Fully wound, the spring pushes hardest; as it lets down, the coils loosen outward against the wall and the force falls away. A well-made movement works on the flatter middle of that curve, so the balance gets nearly the same push in hour two as in hour forty.'),
    ]),
    beat({
      cam: { target: nudge(BARREL_C, 28, 1, 3.5, -0.5), az: 28, el: 38, dist: 68 },
      wound: 1, timeScale: 600,
      labels: [{ part: 'barrel', title: 'Barrel', sub: `${z('barrelTeeth')} teeth · here ×600` }],
    }, [
      p('The barrel wears its teeth on the outside, 78 of them, and drives the rest of the watch. Because the train multiplies speed so steeply, the barrel turns very slowly: once every six and a half hours. About seven turns of the barrel, some 45 hours, is all the spring holds. That is the power reserve, and why a hand-wound watch likes to be wound every morning.'),
      specs(
        { label: 'Reserve', value: 45, unit: 'h' },
        { label: 'Barrel teeth', value: z('barrelTeeth') },
        { label: 'One turn', value: '6 h 30 min' },
        { label: 'Turns per wind', value: '≈ 7' },
        { label: 'Barrel bore', value: 14, unit: 'mm Ø', decimals: 1 },
      ),
    ]),
  ],
}

// ================================================================= 04 WINDING
// One bridge-side set looking from 12 o'clock (crown on the right): barrel bridge and the rest
// of the movement out of the way so the whole chain from crown to click reads in one shot.
const windOpacity = { ...all(0), plate: 1, power: 1, keyless: 1 }
const WIND_HIDE = [
  'barrel_bridge', 'train_bridge', 'jewels_bridges', 'screws_barrel_bridge', 'screws_train_bridge',
  'setting_lever', 'yoke', 'yoke_spring', 'setting_wheel', 'intermediate_setting_wheel',
]
const winding: Chapter = {
  id: 'winding', title: 'Winding', rail: 'Winding', side: 'left',
  beats: [
    beat({
      cam: { target: [7.5, 3.5, -3.6], az: 205, el: 50, dist: 100, shift: WATCH_RIGHT },
      flip: 1, explode: 0, opacity: windOpacity, hide: WIND_HIDE, timeScale: 1, wound: 0.25, dof: 0.08,
      labels: [{ part: 'crown', title: 'Crown' }, { part: 'click', title: 'Click' }],
    }, [
      lede('Turning the crown sends your effort through five parts and into the spring.'),
      { k: 'chain', items: [
        { name: 'Crown' }, { name: 'Stem' }, { name: 'Winding pinion' },
        { name: 'Crown wheel', value: String(z('crownWheel')) }, { name: 'Ratchet wheel', value: String(z('ratchetWheel')) },
        { name: 'Barrel arbor' },
      ] },
    ], { head: true }),
    beat({
      cam: { target: [15.2, 0.3, -3.2], az: 192, el: 30, dist: 52, shift: [0.17, 0] },
      crownTurn: 1.2, wound: 0.55, dim: 0.5,
      focus: ['crown', 'stem', 'winding_pinion', 'sliding_pinion', 'crown_wheel'],
      labels: [
        { part: 'stem', title: 'Stem' },
        { part: 'winding_pinion', title: 'Winding pinion', sub: 'Turns the drive through 90°' },
        { part: 'crown_wheel', title: 'Crown wheel', sub: `${z('crownWheel')} teeth` },
      ],
    }, [
      p('The crown is screwed onto the stem, a steel rod that enters the movement at three o’clock. On the stem turns the winding pinion. Its teeth meet the crown wheel at a right angle, turning the stem’s rotation through ninety degrees into a wheel lying flat: the crown wheel, 52 teeth, mounted on top of the barrel bridge where you can see it through the caseback.'),
    ]),
    beat({
      cam: { target: [7, 4.5, -4.2], az: 205, el: 56, dist: 72, shift: WATCH_RIGHT },
      crownTurn: 1.2, wound: 0.8,
      focus: ['crown_wheel', 'ratchet_wheel', 'barrel_arbor', 'stem', 'crown', 'winding_pinion'],
      labels: [
        { part: 'crown_wheel', title: 'Crown wheel', sub: `${z('crownWheel')} teeth` },
        { part: 'ratchet_wheel', title: 'Ratchet wheel', sub: `${z('ratchetWheel')} teeth, on the barrel arbor` },
      ],
    }, [
      p('The crown wheel turns the ratchet wheel, 80 teeth, which sits on a square on the barrel arbor. Turn the ratchet and you turn the arbor, coiling the mainspring tighter from the inside.'),
    ]),
    beat({
      cam: { target: nudge(aim('click'), 200, 1, -2.5), az: 200, el: 58, dist: 58 },
      crownTurn: 0.6, wound: 0.95,
      focus: ['click', 'click_spring', 'ratchet_wheel'],
      labels: [
        { part: 'click', title: 'Click', sub: 'Lets the ratchet turn one way only' },
        { part: 'click_spring', title: 'Click spring' },
      ],
    }, [
      p('Something has to stop the spring from simply unwinding back out through the crown. That is the click: a small spring-loaded pawl that rides over the ratchet teeth one way and catches them the other. The faint clicking you feel as you wind is exactly that, tooth after tooth.'),
      p('Turn the crown backwards and the sloped teeth between the sliding pinion and the winding pinion slip past each other, so nothing is forced.'),
      specs(
        { label: 'Crown wheel', value: z('crownWheel'), unit: 'teeth' },
        { label: 'Ratchet wheel', value: z('ratchetWheel'), unit: 'teeth' },
        { label: 'Stem axis', value: 'z −2.6 mm' },
      ),
    ]),
  ],
}

// ================================================================= 05 THE GOING TRAIN
// Bridges, balance and keyless works out; the barrel and the four wheels seen from the bridge
// side, nearly straight down, each mesh in turn brought to the middle of the free half.
const trainOpacity = { ...all(0), plate: 1, power: 1, train: 1, escapement: 1 }
const TRAIN = all(0)
const TRAIN_HIDE = ['ratchet_wheel', 'crown_wheel', 'click', 'click_spring', 'pallet_bridge', 'banking_pins']
/** the plate stays as a backdrop while everything but the focused pair fades right out */
const PLATE = ['mainplate', 'jewels_plate']
const TRAIN_R: [number, number] = [0.22, 0]
const train: Chapter = {
  id: 'train', title: 'The going train', rail: 'Going train', side: 'left',
  beats: [
    beat({
      cam: { target: [0.3, 2.2, -2.4], az: -8, el: 74, dist: 100, shift: WATCH_RIGHT },
      flip: 1, explode: TRAIN, opacity: trainOpacity, hide: TRAIN_HIDE, timeScale: 60, wound: -1, dof: 0.06,
    }, [
      lede('Four wheels turn one slow, strong rotation into many quick, light ones.'),
      p('A wheel driving a smaller pinion makes it spin faster by the ratio of their teeth, and passes on proportionally less force. The going train is four of those steps in a row. Here it runs sixty times faster than life, so a minute of the hour passes every second.'),
    ], {
      head: true,
      live: trainLabels([
        ['barrel', 'Barrel', 'barrel'], ['center_wheel', 'Centre wheel', 'center'], ['third_wheel', 'Third wheel', 'third'],
        ['fourth_wheel', 'Fourth wheel', 'fourth'], ['escape_wheel', 'Escape wheel', 'escape'],
      ]),
    }),
    beat({
      cam: { target: aimBetween(['barrel', 'center_wheel'], TRAIN), az: -10, el: 72, dist: 70, shift: TRAIN_R },
      focus: ['barrel', 'barrel_lid', 'barrel_arbor', 'center_wheel', ...PLATE], dim: 1,
    }, [{ k: 'step', n: `${z('barrelTeeth')} → ${z('centerPinion')}`, name: 'Barrel to centre pinion', sub: '6.5 : 1', text: 'The centre wheel turns once an hour. Its arbor runs through the plate to the dial side, where it carries the minute hand.' }],
    { live: trainLabels([['barrel', 'Barrel', 'barrel'], ['center_wheel', 'Centre wheel', 'center']]) }),
    beat({
      cam: { target: aimBetween(['center_wheel', 'third_wheel'], TRAIN), az: -4, el: 74, dist: 56 },
      focus: ['center_wheel', 'third_wheel', ...PLATE], dim: 1,
    }, [{ k: 'step', n: `${z('centerWheel')} → ${z('thirdPinion')}`, name: 'Centre wheel to third pinion', sub: '8 : 1', text: 'The third wheel turns every seven and a half minutes. It carries the drive across the movement and supplies part of the ratio.' }],
    { live: trainLabels([['center_wheel', 'Centre wheel', 'center'], ['third_wheel', 'Third wheel', 'third']]) }),
    beat({
      cam: { target: aimBetween(['third_wheel', 'fourth_wheel'], TRAIN), az: 2, el: 76, dist: 50 },
      focus: ['third_wheel', 'fourth_wheel', ...PLATE], dim: 1,
    }, [{ k: 'step', n: `${z('thirdWheel')} → ${z('fourthPinion')}`, name: 'Third wheel to fourth pinion', sub: '7.5 : 1', text: 'The fourth wheel turns exactly once a minute, so its arbor comes through the dial at six o’clock and carries the small seconds hand.' }],
    { live: trainLabels([['third_wheel', 'Third wheel', 'third'], ['fourth_wheel', 'Fourth wheel', 'fourth']]) }),
    beat({
      cam: { target: aimBetween(['fourth_wheel', 'escape_wheel'], TRAIN), az: 8, el: 76, dist: 44 },
      focus: ['fourth_wheel', 'escape_wheel', ...PLATE], dim: 1,
    }, [{ k: 'step', n: `${z('fourthWheel')} → ${z('escapePinion')}`, name: 'Fourth wheel to escape pinion', sub: '10 : 1', text: 'The escape wheel turns ten times a minute. Each of its turns is thirty beats of the balance.' }],
    { live: trainLabels([['fourth_wheel', 'Fourth wheel', 'fourth'], ['escape_wheel', 'Escape wheel', 'escape']]) }),
    beat({
      cam: { target: [0.3, 1.2, -2.4], az: -6, el: 66, dist: 96, shift: WATCH_RIGHT },
      focus: ['barrel', 'barrel_lid', 'barrel_arbor', 'center_wheel', 'third_wheel', 'fourth_wheel', 'escape_wheel', ...PLATE], dim: 0.6,
    }, [
      p('Follow it from the centre wheel. The fourth wheel turns 60 times for each turn of the centre wheel, and the escape wheel 10 times for each turn of the fourth: 60 × 10 = 600. The escape wheel spins six hundred times for every circuit of the minute hand.'),
      p('Read the other way, the same ratios are why the barrel barely moves and why the escape wheel feels only a whisper of the spring’s force. At every mesh, speed is bought with torque.'),
      specs(
        { label: 'Centre', value: '1 / h' },
        { label: 'Third', value: '1 / 7.5 min' },
        { label: 'Fourth', value: '1 / min' },
        { label: 'Escape', value: 10, unit: '/ min' },
        { label: 'Centre → escape', value: 600, unit: '×' },
      ),
    ], {
      live: trainLabels([
        ['center_wheel', 'Centre wheel', 'center'], ['third_wheel', 'Third wheel', 'third'],
        ['fourth_wheel', 'Fourth wheel', 'fourth'], ['escape_wheel', 'Escape wheel', 'escape'],
      ]),
    }),
  ],
}

// ================================================================= 06 THE ESCAPEMENT
// Close and nearly straight down from the bridge side, against the dark: plate, bridges, cock,
// pallet bridge and train out of the way. The balance rim passes right over the pallet stones
// from this side, so it is faded (or taken out for Lock and Drop) to keep both stones clear.
// az 120 stacks it the textbook way up the free half: balance on top, fork, escape wheel below.
const escOpacity = { ...all(0), escapement: 1, balance: 0.22 }
const ESC_HIDE = ['hairspring', 'balance_cock', 'pallet_bridge', 'banking_pins']
const ESC_AZ = 120
const STONES: [number, number, number] = [5.25, -6.35, -1.7]
const escapement: Chapter = {
  id: 'escapement', title: 'The escapement', rail: 'Escapement', side: 'right', accent: 'ruby',
  beats: [
    beat({
      cam: { target: nudge([6.5, -7.1, -1.7], ESC_AZ, 1, 1), az: ESC_AZ, el: 84, dist: 40, shift: [-0.2, 0] },
      flip: 1, explode: 0, opacity: escOpacity, hide: ESC_HIDE, timeScale: 0.05, wound: -1, dof: 0.08,
      labels: [
        { part: 'escape_wheel', title: 'Escape wheel', sub: `${z('escapeWheel')} club teeth` },
        { part: 'pallet_fork', title: 'Pallet fork', sub: 'Two ruby pallet stones' },
      ],
    }, [
      lede('This is where the watch actually ticks. Slowed here twenty to forty times, so you can follow a single beat.'),
      p('The train wants to spin freely. The escapement lets it move only in equal steps, and only when the balance allows. It has two moving parts: the escape wheel, with fifteen club-shaped teeth, and the pallet fork, a lever carrying two ruby stones, the pallets, that take turns blocking the teeth.'),
    ], { head: true }),
    beat({
      cam: { target: nudge(STONES, ESC_AZ, 1, 1.2), az: ESC_AZ, el: 86, dist: 19 }, timeScale: 0.03,
      hide: [...ESC_HIDE, 'balance_wheel'],
      labels: [{ part: 'pallet_fork', title: 'Locking face', sub: 'Tooth at rest on the stone', at: [5.05, -7.55, -1.65] }],
    }, [{ k: 'step', n: 'I', name: 'Lock', text: 'A tooth rests against the locking face of one pallet stone. The train is stopped, and the balance swings freely, touching nothing. Most of every beat is spent here.' }]),
    beat({
      cam: { target: nudge([7.4, -7.6, -1.7], ESC_AZ, 1, 1.2), az: ESC_AZ, el: 85, dist: 25 }, timeScale: 0.03,
      hide: ESC_HIDE, opacity: { balance: 0.28 },
      focus: ['pallet_fork', 'balance_wheel'], dim: 0.55,
      labels: [{ part: 'balance_wheel', title: 'Impulse jewel', sub: 'Ruby pin on the roller' }],
    }, [{ k: 'step', n: 'II', name: 'Unlock', text: 'The returning balance brings its impulse jewel into the notch of the fork and flicks the lever across. The pallet stone slides off the tooth tip and the train is free.' }]),
    beat({
      cam: { target: nudge([5.7, -6.65, -1.7], ESC_AZ, 1, 1.2), az: ESC_AZ, el: 86, dist: 20 }, timeScale: 0.025,
      hide: ESC_HIDE, opacity: { balance: 0.2 },
      labels: [{ part: 'pallet_fork', title: 'Impulse face', sub: 'The tooth pushes the stone', at: [5.05, -7.55, -1.65] }],
    }, [{ k: 'step', n: 'III', name: 'Impulse', text: 'Driven by the whole spring through the train, the tooth slides across the sloped impulse face of the stone. That pushes the fork, and the fork pushes the impulse jewel: the balance gets back the energy it lost on that swing.' }]),
    beat({
      cam: { target: nudge([4.5, -5.95, -1.7], ESC_AZ, 1, 1.2), az: ESC_AZ, el: 86, dist: 21 }, timeScale: 0.025,
      hide: [...ESC_HIDE, 'balance_wheel'],
      focus: ['escape_wheel', 'pallet_fork'], dim: 0.4,
      labels: [{ part: 'escape_wheel', title: 'Drop', sub: 'Advances 12° per beat' }],
    }, [{ k: 'step', n: 'IV', name: 'Drop', text: 'The tooth leaves the stone and the wheel jumps forward until another tooth lands on the locking face of the other pallet. That landing is the tick. Each beat moves the wheel on by half a tooth, twelve degrees.' }]),
    beat({
      cam: { target: nudge([5.6, -7.0, -1.7], ESC_AZ, 1, 1), az: ESC_AZ, el: 80, dist: 40 }, timeScale: 0.05,
      hide: [...ESC_HIDE, 'center_wheel', 'third_wheel'], opacity: { balance: 0.35, train: 0.16 },
    }, [
      p('So the fork does two jobs at once. It counts, releasing the train half a tooth per swing of the balance, and it maintains, topping the balance up on every swing. Fifteen teeth, two beats per tooth, ten turns a minute: 300 beats a minute, 18,000 an hour.'),
      specs(
        { label: 'Escape teeth', value: z('escapeWheel') },
        { label: 'Per beat', value: 12, unit: '°' },
        { label: 'Beats / min', value: 300 },
        { label: 'Beats / h', value: M.beatsPerHour, group: true },
        { label: 'Pallet stones', value: 2, unit: 'ruby' },
      ),
    ]),
  ],
}

// ================================================================= 07 BALANCE AND HAIRSPRING
// The balance alone against the dark. The cock comes off for the hairspring beats so the
// spiral can be seen breathing, then goes back for the regulator and the shock setting.
const balOpacity = { ...all(0), balance: 1 }
const BAL = aim('balance_wheel')
const REGULATOR: [number, number, number] = [11.45, -6.7, -3.5]
const SHOCK: [number, number, number] = [9.2, -8.6, -4.05]
const balance: Chapter = {
  id: 'balance', title: 'Balance and hairspring', rail: 'Balance', side: 'left',
  beats: [
    beat({
      cam: { target: nudge([9.4, -9.4, -3.4], 200, 1, -1.5), az: 200, el: 42, dist: 46, shift: WATCH_RIGHT },
      flip: 1, explode: 0, opacity: balOpacity, hide: [], timeScale: 0.2, wound: -1, dof: 0.1,
      labels: [
        { part: 'balance_wheel', title: 'Balance wheel' },
        { part: 'hairspring', title: 'Hairspring' },
        { part: 'balance_cock', title: 'Balance cock' },
      ],
    }, [
      lede('The balance and its hairspring are the watch’s true timekeeper. Everything else serves them.'),
    ], { head: true }),
    beat({
      cam: { target: nudge(BAL, 200, 1, -1.2), az: 200, el: 84, dist: 34 }, timeScale: 0.2,
      hide: ['balance_cock'],
      labels: [{ part: 'hairspring', title: 'Hairspring', sub: 'Shown at 1/5 speed' }],
    }, [
      p('The balance is a wheel on a staff held between jewelled pivots. Coiled around the staff is the hairspring, a spiral of steel thinner than a hair, pinned at its inner end to the staff and at its outer end to a stud on the balance cock. Turn the wheel and the spring winds up; let go and the spring sends it back, past rest, until the spring winds the other way.'),
      p('This balance swings 270 degrees either side of rest and completes 2.5 full oscillations a second: two beats each, 18,000 an hour. Here it is slowed fivefold. Watch the hairspring breathe as its coils open and close.'),
    ]),
    beat({
      cam: { target: nudge(BAL, 228, 1, -1.5), az: 228, el: 56, dist: 36 }, timeScale: 0.2,
      hide: ['balance_cock'],
      labels: [{ part: 'balance_wheel', title: 'Amplitude 270°', sub: 'Period 0.4 s' }],
    }, [
      p('What makes it a clock is isochronism. The spring’s restoring force grows in step with how far it is wound, so a wide swing travels faster and a narrow one slower, and both take almost exactly the same time. As the mainspring runs down and the amplitude falls from 270 degrees towards 200, the period barely changes. No real hairspring is perfect; the watchmaker’s art is getting it close.'),
    ]),
    beat({
      cam: { target: nudge([10.6, -7.5, -3.6], 230, 1, -1.2), az: 230, el: 60, dist: 21 }, timeScale: 0.2,
      hide: [],
      labels: [
        { part: 'balance_cock', title: 'Regulator', sub: 'Index pins on the outer coil', at: REGULATOR },
        { part: 'hairspring', title: 'Active length' },
      ],
    }, [
      p('Fine adjustment comes from the regulator, a lever on the balance cock whose two index pins straddle the outer coil. Move it towards + and the pins shorten the working length of the spring, making it stiffer and the watch faster; towards − lengthens it and slows the watch. A few seconds a day is a movement of hundredths of a millimetre.'),
    ]),
    beat({
      cam: { target: nudge(SHOCK, 205, 1, -1), az: 205, el: 40, dist: 17 }, timeScale: 0.2,
      labels: [{ part: 'balance_cock', title: 'Shock setting', sub: 'Sprung cap jewel', at: SHOCK }],
    }, [
      p('The pivots of the balance staff are finer than a tenth of a millimetre and would snap if the watch were dropped. So the balance jewels sit in sprung settings that let the staff jolt sideways and upward, then centre it again. That is shock protection.'),
      specs(
        { label: 'Frequency', value: 2.5, unit: 'Hz', decimals: 1 },
        { label: 'Amplitude', value: M.balanceAmplitudeDeg, unit: '°' },
        { label: 'Period', value: 0.4, unit: 's', decimals: 1 },
        { label: 'Beats / h', value: M.beatsPerHour, group: true },
      ),
    ]),
  ],
}

// ================================================================= 08 JEWELS AND BRIDGES
const JEWEL_X = { ...all(0.35), ...set(OUTSIDE, 0), dial: 0, hands: 0, motion: 0 }
const jewels: Chapter = {
  id: 'jewels', title: 'Jewels and bridges', rail: 'Jewels', side: 'left',
  beats: [
    beat({
      cam: { target: [0, -1, -3], az: -16, el: 54, dist: 112, shift: WATCH_RIGHT },
      flip: 1, explode: 0, opacity: { ...naked(), dial: 0, hands: 0 }, hide: [], timeScale: 1, wound: -1, dof: 0.1,
    }, [
      lede('Seventeen rubies, and the plates and bridges that hold them in place.'),
    ], { head: true }),
    beat({
      cam: { target: aim('jewels_bridges'), az: -8, el: 62, dist: 90, shift: [0.25, 0] },
      focus: ['jewels_bridges', 'jewels_plate', 'balance_cock', 'pallet_bridge'],
      labels: [{ part: 'jewels_bridges', title: 'Jewel bearings', sub: 'Synthetic ruby' }],
    }, [
      p('Every arbor turns on two pivots, and every pivot needs a bearing. Brass would wear; steel on steel would gall. So watchmakers use synthetic ruby: corundum, aluminium oxide, grown in a flame since 1902. It is second only to diamond in hardness, takes a mirror polish, and runs with very little friction against polished steel. Each jewel’s outer side is cupped, so a single drop of oil stays put by capillary action for years.'),
    ]),
    beat({
      cam: { target: [0.5, -2, -5], az: 18, el: 40, dist: 112, shift: [0.25, 0] },
      explode: JEWEL_X,
      focus: ['jewels_bridges', 'jewels_plate', 'balance_wheel', 'pallet_fork'], dim: 0.6,
      labels: [
        { part: 'balance_wheel', title: 'Balance', sub: '2 hole + 2 cap + impulse jewel' },
        { part: 'pallet_fork', title: 'Pallets', sub: '2 stones + 2 arbor' },
        { part: 'jewels_bridges', title: 'Train', sub: 'Escape, fourth, third, centre: 2 each' },
      ],
    }, [
      p('Count them. The balance has four, a hole jewel and a cap jewel at each end, plus the impulse jewel on its roller. The pallet fork has its two stones and two jewels for its arbor. The escape, fourth, third and centre wheels have two each. The barrel arbor turns so slowly it runs in the metal itself.'),
      { k: 'chain', items: [
        { name: 'Balance', value: '4' }, { name: 'Impulse', value: '1' }, { name: 'Pallet stones', value: '2' },
        { name: 'Pallet arbor', value: '2' }, { name: 'Escape', value: '2' }, { name: 'Fourth', value: '2' },
        { name: 'Third', value: '2' }, { name: 'Centre', value: '2' },
      ], result: '17' },
    ]),
    beat({
      cam: { target: aim('train_bridge'), az: -24, el: 26, dist: 84, shift: [0.27, 0] },
      explode: 0, dof: 0.45,
      focus: ['barrel_bridge', 'train_bridge', 'balance_cock', 'mainplate'], dim: 0.35,
      labels: [
        { part: 'barrel_bridge', title: 'Côtes de Genève' },
        { part: 'train_bridge', title: 'Anglage', sub: '0.12 mm polished bevel' },
      ],
    }, [
      p('The jewels are pressed into the mainplate below and the bridges above: shaped plates of brass, here rhodium-plated, screwed to the mainplate on feet so the wheels run between them. Their jewel holes fix every centre distance in the train to hundredths of a millimetre.'),
      p('Then comes the finishing, which does nothing for timekeeping and everything for the watch. Côtes de Genève, the Geneva stripes, run in parallel waves across the bridges. Perlage, overlapping circles of graining, covers the plate. Anglage is the polished bevel along every bridge edge, here 0.12 millimetres wide, that flashes as the watch turns in the light.'),
      specs(
        { label: 'Jewels', value: 17 },
        { label: 'Ruby hardness', value: 9, unit: 'Mohs' },
        { label: 'Anglage', value: 0.12, unit: 'mm', decimals: 2 },
        { label: 'Bridge plate', value: '0.7 mm' },
      ),
    ]),
  ],
}

// ================================================================= 09 MOTION WORKS
// The dial side of the mainplate with dial and hands taken away, seen from 12 o'clock so the
// wheels run away from the copy. The motion works build up one wheel at a time: the hour wheel
// sits over the cannon pinion's leaves, so it stays out until its own beat.
const mwOpacity = { ...all(0), plate: 1, motion: 1, keyless: 1, train: 1 }
const MW_AZ = 200
const motionWorks: Chapter = {
  id: 'motion', title: 'Motion works', rail: 'Motion works', side: 'right',
  beats: [
    beat({
      cam: { target: nudge([3.4, 0, 0.4], MW_AZ, 0, 1.5), az: MW_AZ, el: 46, dist: 44, shift: WATCH_LEFT },
      flip: 0, explode: 0, opacity: mwOpacity, hide: [], timeScale: 120, wound: -1, crownOut: 0, dof: 0.08,
      labels: [{ part: 'minute_wheel', title: 'Motion works', sub: 'Under the dial' }],
    }, [
      lede('Back on the dial side, three wheels turn one hand into two.'),
      p('The going train gives us one arbor that turns once an hour. To get an hour hand as well, the dial side carries the motion works, under the dial. Time runs at ×120 here: a minute every half-second.'),
    ], { head: true }),
    beat({
      cam: { target: nudge([0.3, 0, 0.8], MW_AZ, 0, 1.4), az: MW_AZ, el: 54, dist: 24 },
      hide: ['hour_wheel'],
      focus: ['cannon_pinion', 'center_wheel', 'mainplate'], dim: 0.6,
      labels: [{ part: 'cannon_pinion', title: 'Cannon pinion', sub: `${z('cannonPinion')} leaves, on the centre arbor` }],
    }, [{ k: 'step', n: String(z('cannonPinion')), name: 'Cannon pinion', sub: 'Carries the minute hand', text: 'The cannon pinion sits on the end of the centre arbor and turns with it, once an hour. Its tube rises through the dial and carries the minute hand.' }]),
    beat({
      cam: { target: nudge([1.8, 0, 0.4], MW_AZ, 0, 1.4), az: MW_AZ, el: 56, dist: 28 },
      hide: ['hour_wheel'],
      focus: ['cannon_pinion', 'minute_wheel', 'mainplate'], dim: 0.6,
      labels: [{ part: 'minute_wheel', title: 'Minute wheel', sub: `${z('minuteWheel')} teeth · pinion ${z('minutePinion')}` }],
    }, [{ k: 'step', n: `${z('minuteWheel')} / ${z('minutePinion')}`, name: 'Minute wheel', sub: '3 : 1', text: 'The cannon pinion drives the minute wheel, 36 teeth, at a third of its speed. On the same arbor is a 10-leaf pinion.' }]),
    beat({
      cam: { target: nudge([1.6, 0, 0.6], MW_AZ, 0, 1.4), az: MW_AZ, el: 56, dist: 28 },
      hide: [],
      focus: ['minute_wheel', 'hour_wheel', 'cannon_pinion', 'mainplate'], dim: 0.6,
      labels: [{ part: 'hour_wheel', title: 'Hour wheel', sub: `${z('hourWheel')} teeth · 1 turn / 12 h` }],
    }, [{ k: 'step', n: String(z('hourWheel')), name: 'Hour wheel', sub: '4 : 1', text: 'The minute pinion drives the hour wheel, 40 teeth: a quarter again. 3 × 4 = 12, so the hour wheel, riding loose on the cannon pinion’s tube and carrying the hour hand, turns once for every twelve turns of the minute hand.' }]),
    beat({
      cam: { target: nudge([0, 0, 1.4], MW_AZ, 0, 1.2), az: MW_AZ, el: 30, dist: 22 },
      explode: { motion: 0.22 }, hide: ['hour_wheel', 'minute_wheel'],
      focus: ['cannon_pinion', 'center_wheel', 'mainplate'], dim: 0.6,
      labels: [{ part: 'cannon_pinion', title: 'Friction fit', sub: 'Grips the arbor, can slip' }],
    }, [
      p('The cannon pinion is not fixed to the centre arbor. It is a friction fit: a pinched tube that grips the arbor firmly enough to be driven, loosely enough to slip. That slip is what lets you set the time. When you turn the hands, the cannon pinion slides round the arbor, and the going train, the escapement and the balance never feel it.'),
      specs(
        { label: 'Cannon pinion', value: z('cannonPinion') },
        { label: 'Minute wheel', value: z('minuteWheel') },
        { label: 'Minute pinion', value: z('minutePinion') },
        { label: 'Hour wheel', value: z('hourWheel') },
        { label: 'Ratio', value: '12 : 1' },
      ),
    ]),
  ],
}

// ================================================================= 10 SETTING THE TIME
// The levers live on the bridge side, under the barrel bridge: the crown beats look at them from
// there (crown on the right), then cut to the dial side for the wheels that turn the hands.
const SET_HIDE = [
  'barrel_bridge', 'train_bridge', 'jewels_bridges', 'screws_barrel_bridge', 'screws_train_bridge',
]
const setBridge = { ...all(0), plate: 1, keyless: 1 }
const LEVERS: [number, number, number] = [13.6, 1.6, -2.1]
const setting: Chapter = {
  id: 'setting', title: 'Setting the time', rail: 'Setting', side: 'left',
  beats: [
    beat({
      cam: { target: [17.6, 1, -2.3], az: 190, el: 50, dist: 46, shift: WATCH_RIGHT },
      flip: 1, explode: 0, opacity: setBridge, hide: SET_HIDE, timeScale: 1, crownOut: 0, dof: 0.08,
      labels: [{ part: 'sliding_pinion', title: 'Sliding pinion', sub: 'Winding position' }],
    }, [
      lede('Pull the crown out one click and the same stem sets the hands instead.'),
    ], { head: true }),
    beat({
      cam: { target: nudge(LEVERS, 190, 1, -0.8), az: 190, el: 56, dist: 33 },
      crownOut: 1,
      focus: ['crown', 'stem', 'setting_lever', 'yoke', 'yoke_spring', 'mainplate'], dim: 0.55,
      labels: [
        { part: 'setting_lever', title: 'Setting lever' },
        { part: 'yoke', title: 'Yoke' },
      ],
    }, [
      p('Pulling the crown slides the stem 0.8 millimetres outward. A pin on the setting lever rides in a groove on the stem, so the lever pivots with it and pushes on the yoke, a forked, spring-loaded arm that holds the sliding pinion.'),
    ]),
    beat({
      cam: { target: nudge([14, 0.2, -2.2], 190, 1, -0.6), az: 190, el: 58, dist: 28 },
      crownOut: 1,
      // the levers fade right back so the setting wheel under them shows
      focus: ['sliding_pinion', 'winding_pinion', 'setting_wheel', 'stem', 'crown', 'mainplate'], dim: 1,
      labels: [
        { part: 'sliding_pinion', title: 'Sliding pinion', sub: 'Setting position' },
        { part: 'setting_wheel', title: 'Setting wheel', sub: `${z('settingWheel')} teeth` },
      ],
    }, [
      p('The sliding pinion has a square hole, so it always turns with the stem, but it can slide along it. Crown in, the yoke spring presses its outer face teeth against the winding pinion. Crown out, the yoke draws it inward, away from the winding pinion, until its inner teeth mesh with the setting wheel.'),
    ]),
    beat({
      cam: { target: [5.6, 0, 0.2], az: -12, el: 48, dist: 50, shift: [0.22, 0] },
      flip: 0, opacity: { ...setBridge, motion: 1, train: 1 }, hide: [],
      crownOut: 1, crownTurn: 0.5,
      focus: ['sliding_pinion', 'setting_wheel', 'intermediate_setting_wheel', 'minute_wheel', 'cannon_pinion', 'hour_wheel', 'stem', 'crown', 'mainplate'], dim: 0.5,
      labels: [
        { part: 'setting_wheel', title: 'Setting wheel', sub: `${z('settingWheel')} teeth` },
        { part: 'intermediate_setting_wheel', title: 'Intermediate wheel', sub: `${z('intermediateSettingWheel')} teeth` },
      ],
    }, [
      { k: 'chain', items: [
        { name: 'Sliding pinion' }, { name: 'Setting wheel', value: String(z('settingWheel')) },
        { name: 'Intermediate wheel', value: String(z('intermediateSettingWheel')) },
        { name: 'Minute wheel', value: String(z('minuteWheel')) }, { name: 'Cannon pinion + hour wheel' },
      ] },
      p('Now turning the crown drives the setting wheel, the intermediate setting wheel and the minute wheel, which turns the cannon pinion around the centre arbor and the hour wheel with it. The hands move; the train underneath does not.'),
    ]),
    beat({
      cam: { target: [17, 1.2, -2.3], az: 190, el: 52, dist: 42, shift: WATCH_RIGHT },
      flip: 1, opacity: setBridge, hide: SET_HIDE, crownOut: 0,
      focus: ['crown', 'stem', 'sliding_pinion', 'winding_pinion', 'yoke', 'yoke_spring', 'mainplate'], dim: 0.55,
      labels: [{ part: 'yoke_spring', title: 'Yoke spring', sub: 'Snaps the pinion home' }],
    }, [
      p('Push the crown home and the yoke spring snaps the sliding pinion back against the winding pinion. The next turn of the crown winds the spring again.'),
      specs(
        { label: 'Crown travel', value: M.stem.crownPull, unit: 'mm', decimals: 1 },
        { label: 'Positions', value: 2 },
        { label: 'Setting wheel', value: z('settingWheel') },
        { label: 'Intermediate', value: z('intermediateSettingWheel') },
      ),
    ]),
  ],
}

// ================================================================= 11 REASSEMBLY
const finale: Chapter = {
  id: 'reassembly', title: 'Reassembly', rail: 'Reassembly', side: 'left',
  beats: [
    beat({
      cam: { target: [0, 0, 0], az: -18, el: 50, dist: 132, shift: WATCH_RIGHT },
      flip: 0, explode: 0, opacity: all(1), hide: [], timeScale: 1, crownOut: 0, wound: -1, dof: 0.12,
    }, [
      lede('Put it all back.'),
      p('Bridges over the train, the balance under its cock, the dial on its feet, the hands on their arbors, the case around it all. It runs at the real time again, the small seconds hand stepping five times every second.'),
    ], { head: true }),
    beat({
      cam: { target: [0, -1, 0], az: -6, el: 64, dist: 120 },
    }, [
      p('No battery, no circuit, no signal from anywhere. A spring you wound this morning, a train of wheels, and a small wheel swinging on a hair of steel, let go one half-tooth at a time.'),
    ]),
    beat({
      cam: { target: [0, -1, 0], az: 0, el: 70, dist: 180, shift: [0, 0.23 * SHIFT_UP] },
    }, [{ k: 'cta' }], { size: 1.1 }),
  ],
}

export const CHAPTERS: Chapter[] = [
  hero, opening, jobs, spring, winding, train, escapement, balance, jewels, motionWorks, setting, finale,
]

/** "PLATE 06" */
export const plateNo = (i: number) => `Plate ${String(i).padStart(2, '0')}`

/** Flattened beats in reading order, each tagged with its chapter index. */
export const BEATS = CHAPTERS.flatMap((c, ci) => c.beats.map((b, bi) => ({ ...b, chapter: ci, index: bi })))

/** First flattened beat index of each chapter. */
export const CHAPTER_START = CHAPTERS.map((_, ci) => BEATS.findIndex((b) => b.chapter === ci))

