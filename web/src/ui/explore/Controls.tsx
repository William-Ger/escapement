/** Explore toolbar: explode, speed, layers, flip, crown, readouts, reset. Built on shadcn/ui. */
import { useEffect, useRef, type ReactNode } from 'react'
import { FlipVertical2, Layers, RotateCcw, SlidersHorizontal } from 'lucide-react'
import { GROUPS, type GroupId } from '@/data/parts'
import { telemetry } from '@/state/stage'
import { Slider } from '@/ui/shadcn/slider'
import { Switch } from '@/ui/shadcn/switch'
import { Popover, PopoverContent, PopoverTrigger } from '@/ui/shadcn/popover'
import { Tooltip, TooltipContent, TooltipTrigger } from '@/ui/shadcn/tooltip'
import { LAYERS, SPEEDS, overallExplode, useExplore } from './store'
import { cn } from '@/ui/lib/utils'

const GROUP_LABEL: Record<GroupId, string> = {
  case: 'Case', crystal: 'Crystal', caseback: 'Caseback', dial: 'Dial', hands: 'Hands', motion: 'Motion works',
  keyless: 'Keyless works', plate: 'Mainplate', power: 'Barrel', train: 'Going train', escapement: 'Escapement',
  balance: 'Balance', bridges: 'Bridges', tourbillon: 'Tourbillon',
}

const toolBtn =
  'pointer-events-auto inline-flex h-9 items-center gap-2 whitespace-nowrap border border-hairline px-3 font-mono text-[0.68rem] uppercase tracking-[0.12em] text-ivory-dim transition-colors hover:border-ivory/40 hover:text-ivory aria-pressed:border-brass aria-pressed:text-ivory data-[state=open]:border-brass data-[state=open]:text-ivory'

function Field({ label, value, children, className }: { label: string; value?: ReactNode; children: ReactNode; className?: string }) {
  return (
    <div className={cn('flex min-w-0 flex-col gap-0.5', className)}>
      <div className="flex items-baseline justify-between gap-3">
        <span className="smallcaps text-ivory-faint">{label}</span>
        {value != null && <span className="font-mono text-[0.72rem] text-brass tabular">{value}</span>}
      </div>
      {children}
    </div>
  )
}

function Tip({ tip, children }: { tip: string; children: ReactNode }) {
  return (
    <Tooltip>
      <TooltipTrigger asChild>{children}</TooltipTrigger>
      <TooltipContent side="top">{tip}</TooltipContent>
    </Tooltip>
  )
}

export function ExplodeControl({ className }: { className?: string }) {
  const explode = useExplore((s) => s.explode)
  const setAll = useExplore((s) => s.setExplodeAll)
  const setOne = useExplore((s) => s.setExplode)
  const overall = overallExplode(explode)
  return (
    <div className={cn('flex items-end gap-2', className)}>
      <Field label="Explode" value={`${Math.round(overall * 100)}%`} className="w-40 max-md:w-auto max-md:flex-1">
        <Slider aria-label="Explode all" min={0} max={1} step={0.01} value={[overall]} onValueChange={([v]) => setAll(v)} />
      </Field>
      <Popover>
        <Tip tip="Per-system explode">
          <PopoverTrigger className={toolBtn} aria-label="Explode by system">
            <SlidersHorizontal className="size-3.5" />
          </PopoverTrigger>
        </Tip>
        <PopoverContent side="top" align="start" className="w-72" data-lenis-prevent>
          <p className="smallcaps mb-3 text-brass">Explode by system</p>
          <div className="flex flex-col gap-1.5">
            {GROUPS.map((g) => (
              <Field key={g} label={GROUP_LABEL[g]} value={`${Math.round(explode[g] * 100)}%`}>
                <Slider aria-label={`Explode ${GROUP_LABEL[g]}`} min={0} max={1} step={0.01} value={[explode[g]]} onValueChange={([v]) => setOne(g, v)} />
              </Field>
            ))}
          </div>
        </PopoverContent>
      </Popover>
    </div>
  )
}

export function SpeedControl({ className }: { className?: string }) {
  const speed = useExplore((s) => s.speed)
  const setSpeed = useExplore((s) => s.setSpeed)
  return (
    <Field label="Speed" value={SPEEDS[speed].label} className={cn('w-48', className)}>
      <Slider
        aria-label="Simulation speed"
        aria-valuetext={SPEEDS[speed].label}
        min={0} max={SPEEDS.length - 1} step={1}
        value={[speed]} onValueChange={([v]) => setSpeed(v)}
      />
      <div aria-hidden className="flex justify-between font-mono text-[0.55rem] text-ivory-faint">
        <span>1/100</span><span>1×</span><span>3600×</span>
      </div>
    </Field>
  )
}

export function LayersControl() {
  const layers = useExplore((s) => s.layers)
  const toggle = useExplore((s) => s.toggleLayer)
  return (
    <Popover>
      <PopoverTrigger className={toolBtn}>
        <Layers className="size-3.5" /> Layers
      </PopoverTrigger>
      <PopoverContent side="top" align="center" className="w-72" data-lenis-prevent>
        <p className="smallcaps mb-3 text-brass">Layers</p>
        <ul className="flex flex-col">
          {LAYERS.map((l) => (
            <li key={l.id} className="flex items-center justify-between border-t border-hairline py-2 first:border-t-0">
              <label htmlFor={`layer-${l.id}`} className="text-[0.86rem] text-ivory-dim">{l.label}</label>
              <Switch id={`layer-${l.id}`} checked={layers[l.id]} onCheckedChange={(v) => toggle(l.id, v)} />
            </li>
          ))}
        </ul>
      </PopoverContent>
    </Popover>
  )
}

export function FlipButton() {
  const flipped = useExplore((s) => s.flipped)
  const flip = useExplore((s) => s.flip)
  return (
    <Tip tip="Turn over (F)">
      <button type="button" className={toolBtn} onClick={flip} aria-label={flipped ? 'Turn over to the dial side' : 'Turn over to the caseback side'}>
        <FlipVertical2 className="size-3.5" /> {flipped ? 'Show dial' : 'Show caseback'}
      </button>
    </Tip>
  )
}

/** Hold to wind: crownTurn while pressed (pointer, Space or Enter); always released on blur. */
export function WindButton() {
  const winding = useExplore((s) => s.winding)
  const setWinding = useExplore((s) => s.setWinding)
  const crownOut = useExplore((s) => s.crownOut)
  useEffect(() => {
    const off = () => setWinding(false)
    window.addEventListener('blur', off)
    window.addEventListener('pointerup', off)
    return () => { window.removeEventListener('blur', off); window.removeEventListener('pointerup', off); off() }
  }, [setWinding])
  return (
    <Tip tip={crownOut ? 'Crown is out: turning it sets the hands' : 'Hold to wind the mainspring'}>
      <button
        type="button"
        aria-pressed={winding}
        className={cn(toolBtn, 'select-none touch-none', winding && 'bg-brass/15')}
        onPointerDown={(e) => { e.currentTarget.setPointerCapture(e.pointerId); setWinding(true) }}
        onPointerUp={() => setWinding(false)}
        onPointerCancel={() => setWinding(false)}
        onLostPointerCapture={() => setWinding(false)}
        onKeyDown={(e) => { if ((e.key === ' ' || e.key === 'Enter') && !e.repeat) { e.preventDefault(); setWinding(true) } }}
        onKeyUp={(e) => { if (e.key === ' ' || e.key === 'Enter') setWinding(false) }}
        onBlur={() => setWinding(false)}
        onContextMenu={(e) => e.preventDefault()}
      >
        <svg aria-hidden viewBox="0 0 16 16" className={cn('size-3.5', winding && 'animate-spin [animation-duration:1.2s]')}>
          <circle cx="8" cy="8" r="5.5" fill="none" stroke="currentColor" strokeWidth="1.2" strokeDasharray="1.6 1.3" />
          <circle cx="8" cy="8" r="2" fill="currentColor" />
        </svg>
        {crownOut ? 'Hold to set' : 'Hold to wind'}
      </button>
    </Tip>
  )
}

export function CrownButton() {
  const crownOut = useExplore((s) => s.crownOut)
  const setCrownOut = useExplore((s) => s.setCrownOut)
  return (
    <Tip tip={crownOut ? 'Push the crown home (winding position)' : 'Pull the crown out (setting position)'}>
      <button type="button" className={toolBtn} aria-pressed={crownOut} onClick={() => setCrownOut(!crownOut)}>
        <span aria-hidden className="relative block h-2 w-4">
          <span className="absolute inset-y-[3px] left-0 w-2.5 bg-current" />
          <span className={cn('absolute inset-y-0 w-1.5 bg-current transition-transform', crownOut ? 'translate-x-[10px]' : 'translate-x-[7px]')} />
        </span>
        {crownOut ? 'Push crown' : 'Pull crown'}
      </button>
    </Tip>
  )
}

export function ResetButton({ onReset }: { onReset: () => void }) {
  return (
    <Tip tip="Reset the view and controls">
      <button type="button" className={toolBtn} onClick={onReset} aria-label="Reset">
        <RotateCcw className="size-3.5" />
      </button>
    </Tip>
  )
}

const fmtClock = (s: number) => {
  const t = ((Math.floor(s) % 86400) + 86400) % 86400
  return [Math.floor(t / 3600), Math.floor((t % 3600) / 60), t % 60].map((n) => String(n).padStart(2, '0')).join(':')
}

/** Live numbers from the engine; written straight to the DOM every frame (no React renders). */
export function Readouts({ className }: { className?: string }) {
  const refs = useRef<Record<string, HTMLElement | null>>({})
  useEffect(() => {
    let raf = 0
    const put = (k: string, v: string) => { const el = refs.current[k]; if (el && el.textContent !== v) el.textContent = v }
    const loop = () => {
      put('time', fmtClock(telemetry.displaySeconds))
      put('beats', Math.floor(telemetry.beats).toLocaleString('en-US'))
      const b = telemetry.balanceDeg
      put('balance', `${b >= 0 ? '+' : '−'}${Math.abs(b).toFixed(0).padStart(3, '0')}°`)
      put('reserve', `${(telemetry.wound * 45).toFixed(1)} h`)
      put('sim', fmtClock(telemetry.simTime))
      raf = requestAnimationFrame(loop)
    }
    raf = requestAnimationFrame(loop)
    return () => cancelAnimationFrame(raf)
  }, [])
  const item = (k: string, label: string) => (
    <div className="flex flex-col gap-0.5 border-l border-hairline pl-3 first:border-l-0 first:pl-0">
      <dt className="smallcaps text-ivory-faint">{label}</dt>
      <dd ref={(el) => { refs.current[k] = el }} className="font-mono text-[0.82rem] text-ivory tabular">—</dd>
    </div>
  )
  return (
    <dl aria-label="Live readings" className={cn('flex gap-3', className)}>
      {item('time', 'Hands')}
      {item('beats', 'Beats')}
      {item('balance', 'Balance')}
      {item('reserve', 'Reserve')}
      {item('sim', 'Run time')}
    </dl>
  )
}
