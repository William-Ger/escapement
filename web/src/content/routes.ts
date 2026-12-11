/**
 * Chapter addresses. Each entry gives one chapter of the story its own URL (`/mainspring`),
 * with its own title, description and heading. The app opens the same experience scrolled to
 * that chapter; scripts/prerender.mjs writes one HTML page per entry.
 */
export interface Route {
  slug: string
  /** chapter id in content/chapters.ts */
  chapter: string
  title: string
  description: string
  h1: string
  intro: string
}

export const ROUTES: Route[] = [
  {
    slug: 'movement', chapter: 'case',
    title: 'What Is Inside a Mechanical Watch? The Movement in 3D',
    description: 'Turn a mechanical watch over and look through the display back: the movement, its bridges, wheels and jewels, shown on an interactive 3D model.',
    h1: 'What is inside a mechanical watch',
    intro: 'The movement is the mechanism inside the case: the part of a watch that stores energy, counts time and turns the hands. This page opens the case of a hand-wound watch in 3D and shows what is in there.',
  },
  {
    slug: 'five-jobs', chapter: 'jobs',
    title: 'The Five Jobs of a Watch Movement: Power, Train, Escapement, Balance, Hands',
    description: 'Every mechanical watch does the same five things: store power, transmit it, release it in steps, regulate the steps and display the result. See each one in 3D.',
    h1: 'The five jobs every mechanical watch movement does',
    intro: 'A mechanical movement is easier to understand as five systems working in a chain: power, transmission, distribution, regulation and display. This page points to each of them on a 3D model of a complete movement.',
  },
  {
    slug: 'mainspring', chapter: 'mainspring',
    title: 'How a Watch Mainspring Works: The Barrel, Explained in 3D',
    description: 'The mainspring is a coiled strip of steel in a toothed drum, the barrel, and it powers the whole watch. See it wind, run down and drive the gear train in 3D.',
    h1: 'How a watch mainspring works',
    intro: 'The mainspring is the power source of a mechanical watch: a long strip of spring steel coiled inside a drum called the barrel. This page opens the barrel on a 3D model and shows how the spring stores energy and hands it to the gears.',
  },
  {
    slug: 'winding', chapter: 'winding',
    title: 'How Winding a Watch Works: Crown, Ratchet Wheel and Click in 3D',
    description: 'What happens when you wind a mechanical watch: the crown turns the stem, winding pinion, crown wheel and ratchet wheel, and a click stops the spring unwinding. Shown in 3D.',
    h1: 'How winding a mechanical watch works',
    intro: 'Winding a watch tightens its mainspring. This page follows the turn of the crown through the stem, the winding pinion, the crown wheel and the ratchet wheel, and shows the click that keeps the spring from letting go.',
  },
  {
    slug: 'gear-train', chapter: 'train',
    title: 'How a Watch Gear Train Works: The Going Train in 3D',
    description: 'The going train carries the mainspring’s power to the escapement through the centre, third and fourth wheels, speeding it up 600 times on the way. See the ratios turn in 3D.',
    h1: 'How the gear train of a watch works',
    intro: 'The gear train, or going train, connects the barrel to the escapement. Each wheel drives a small pinion on the next, trading force for speed, and the wheels are sized so that one turns once an hour and another once a minute.',
  },
  {
    slug: 'escapement', chapter: 'escapement',
    title: 'How a Watch Escapement Works: The Swiss Lever Escapement in 3D',
    description: 'The escapement is what makes a watch tick. Watch the escape wheel, pallet fork and impulse jewel lock, unlock and give impulse, slowed down on an interactive 3D model.',
    h1: 'How a watch escapement works',
    intro: 'The escapement releases the gear train one tooth at a time and gives the balance wheel a small push on every swing. This page slows a Swiss lever escapement down so that a single beat can be followed: lock, unlock, impulse and drop.',
  },
  {
    slug: 'balance-wheel', chapter: 'balance',
    title: 'How a Balance Wheel and Hairspring Work, Explained in 3D',
    description: 'The balance wheel and hairspring are the timekeeper of a mechanical watch, swinging back and forth at a fixed rate. See how they keep time and how the rate is adjusted, in 3D.',
    h1: 'How the balance wheel and hairspring keep time',
    intro: 'The balance wheel and its hairspring form the oscillator of a mechanical watch, the part that decides how long a tick lasts. This page shows them swinging on a 3D model and explains what sets their rate.',
  },
  {
    slug: 'jewels', chapter: 'jewels',
    title: 'What Are the Jewels in a Watch For? 17 Jewels Explained in 3D',
    description: 'Watch jewels are synthetic ruby bearings that cut friction and wear where steel pivots turn. See where all 17 sit in a movement, and the bridges that hold them, in 3D.',
    h1: 'What the jewels in a watch are for',
    intro: 'The jewels in a watch are bearings. Each is a small piece of synthetic ruby with a polished hole or face, set where a steel pivot turns or a tooth slides. This page shows where the seventeen jewels of a hand-wound movement sit and what holds them.',
  },
  {
    slug: 'motion-works', chapter: 'motion',
    title: 'How Watch Hands Are Driven: The Motion Works in 3D',
    description: 'The motion works are the wheels under the dial that turn the hour hand once for every twelve turns of the minute hand. See the cannon pinion, minute wheel and hour wheel in 3D.',
    h1: 'How the hands of a watch are driven',
    intro: 'The motion works sit under the dial and gear the minute hand down to the hour hand, twelve to one. This page shows the wheels that do it and how both hands share one centre.',
  },
  {
    slug: 'setting-the-time', chapter: 'setting',
    title: 'How Setting the Time on a Watch Works: The Keyless Works in 3D',
    description: 'Pull the crown and the same stem that winds the watch sets its hands. See the keyless works, the levers and sliding pinion that switch between winding and setting, in 3D.',
    h1: 'How setting the time on a mechanical watch works',
    intro: 'Pulling the crown out switches the stem from winding the spring to turning the hands. The parts that make the switch are called the keyless works. This page shows them move on a 3D model.',
  },
]

export const ROUTE_BY_CHAPTER: Record<string, Route> = Object.fromEntries(ROUTES.map((r) => [r.chapter, r]))

/** Address of a chapter: its own page if it has one, otherwise the start of the story. */
export const hrefForChapter = (chapterId: string) => (ROUTE_BY_CHAPTER[chapterId] ? `/${ROUTE_BY_CHAPTER[chapterId].slug}` : '/')

/** Chapter id addressed by a pathname such as `/mainspring` or `/mainspring/`, if any. */
export function chapterForPath(pathname: string): string | null {
  const slug = pathname.replace(/^\/+|\/+$/g, '')
  return ROUTES.find((r) => r.slug === slug)?.chapter ?? null
}
