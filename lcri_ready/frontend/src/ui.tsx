import { animate, motion, useInView, useReducedMotion } from 'framer-motion'
import { useEffect, useRef, useState, type ReactNode } from 'react'

const files = import.meta.glob('./art/*.svg', { query: '?raw', import: 'default', eager: true }) as Record<
  string,
  string
>
const art: Record<string, string> = {}
for (const [path, raw] of Object.entries(files)) art[path.replace('./art/', '').replace('.svg', '')] = raw

// Scene illustrations are drawn in src/art-v2 by another hand and may not exist yet.
// Until a file lands, a small stand-in from the older set shows, with a plain note.
const sceneFiles = import.meta.glob('./art-v2/*.svg', { query: '?raw', import: 'default', eager: true }) as Record<
  string,
  string
>
const scenes: Record<string, string> = {}
for (const [path, raw] of Object.entries(sceneFiles)) scenes[path.replace('./art-v2/', '').replace('.svg', '')] = raw

export type SceneName = 'street' | 'journey' | 'pipe' | 'timeline' | 'lookup' | 'inspect' | 'empty'
const sceneFile: Record<SceneName, string> = {
  street: 'scene-street',
  journey: 'scene-journey',
  pipe: 'scene-pipe-cutaway',
  timeline: 'scene-timeline',
  lookup: 'scene-lookup',
  inspect: 'scene-inspect',
  empty: 'scene-empty',
}
const stand: Record<SceneName, ArtName> = {
  street: 'house-line',
  journey: 'drop',
  pipe: 'pipe-section',
  timeline: 'calendar',
  lookup: 'school',
  inspect: 'magnifier',
  empty: 'empty-state',
}

/** An illustration with a plain words caption beside it. The caption is real text on the page. */
export function Scene({
  name,
  caption,
  label,
  flip = false,
  className = '',
}: {
  name: SceneName
  caption: string
  label: string
  flip?: boolean
  className?: string
}) {
  const ref = useRef<HTMLDivElement>(null)
  const seen = useInView(ref, { once: true, margin: '0px 0px -10% 0px' })
  const raw = scenes[sceneFile[name]]
  return (
    <figure className={`scene ${flip ? 'flip' : ''} ${className}`}>
      <div
        ref={ref}
        className={`scene-art ${raw ? '' : 'standin'}`}
        role="img"
        aria-label={label}
        dangerouslySetInnerHTML={seen ? { __html: raw ?? art[stand[name]] } : undefined}
      />
      <figcaption>{caption}</figcaption>
    </figure>
  )
}

export type ArtName =
  | 'hero'
  | 'drop'
  | 'pipe-section'
  | 'house-line'
  | 'school'
  | 'magnifier'
  | 'calendar'
  | 'checklist'
  | 'empty-state'
  | 'shield-check'

/**
 * Inlines one of the hairline illustrations so currentColor and --art-accent apply.
 * The SVG is inserted only once it scrolls into view, so its draw-in plays when you can see it.
 */
export function Art({ name, className = '' }: { name: ArtName; className?: string }) {
  const ref = useRef<HTMLDivElement>(null)
  const seen = useInView(ref, { once: true, margin: '0px 0px -10% 0px' })
  return (
    <div
      ref={ref}
      className={`art ${className}`}
      dangerouslySetInnerHTML={seen ? { __html: art[name] } : undefined}
    />
  )
}

/** Fades and lifts its children in when they scroll into view. Plain when motion is reduced. */
export function Reveal({
  children,
  delay = 0,
  className,
  as = 'div',
}: {
  children: ReactNode
  delay?: number
  className?: string
  as?: 'div' | 'section' | 'li'
}) {
  const reduce = useReducedMotion()
  const M = motion[as]
  if (reduce) {
    const Tag = as
    return <Tag className={className}>{children}</Tag>
  }
  return (
    <M
      className={className}
      initial={{ opacity: 0, y: 18 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: '0px 0px -8% 0px' }}
      transition={{ duration: 0.7, delay, ease: [0.2, 0.7, 0.2, 1] }}
    >
      {children}
    </M>
  )
}

/** Counts up to a number the first time it is visible. Shows the final number at once when motion is reduced. */
export function CountUp({ value, digits = 0 }: { value: number; digits?: number }) {
  const ref = useRef<HTMLSpanElement>(null)
  const seen = useInView(ref, { once: true })
  const reduce = useReducedMotion()
  const [shown, setShown] = useState(reduce ? value : 0)
  useEffect(() => {
    if (reduce) {
      setShown(value)
      return
    }
    if (!seen) return
    const c = animate(0, value, { duration: 1.3, ease: [0.2, 0.7, 0.2, 1], onUpdate: setShown })
    return () => c.stop()
  }, [seen, value, reduce])
  return (
    <span ref={ref}>
      <span className="sr-only">{value.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits })}</span>
      <span aria-hidden="true">{shown.toLocaleString('en-US', { minimumFractionDigits: digits, maximumFractionDigits: digits })}</span>
    </span>
  )
}

export type IconName =
  | 'met'
  | 'due'
  | 'overdue'
  | 'na'
  | 'needs'
  | 'unverified'
  | 'verified'
  | 'info'
  | 'alert'
  | 'tier1'
  | 'tier2'
  | 'tier3'
  | 'lead'
  | 'grr'
  | 'non_lead'
  | 'unknown'

/** Hairline status icons. Shape carries the meaning, colour is only a second cue. */
export function Icon({ name, size = 22 }: { name: IconName; size?: number }) {
  const p = {
    width: size,
    height: size,
    viewBox: '0 0 24 24',
    fill: 'none',
    stroke: 'currentColor',
    strokeWidth: 1.25,
    strokeLinecap: 'round' as const,
    strokeLinejoin: 'round' as const,
    'aria-hidden': true,
    focusable: false,
  }
  switch (name) {
    case 'met':
    case 'verified':
      return (
        <svg {...p}>
          <circle cx="12" cy="12" r="9.5" />
          <path d="M7.5 12.5l3 3 6-7" />
        </svg>
      )
    case 'due':
      return (
        <svg {...p}>
          <circle cx="12" cy="12" r="9.5" />
          <path d="M12 6.5V12l3.5 2.2" />
        </svg>
      )
    case 'overdue':
      return (
        <svg {...p} style={{ color: 'var(--accent)' }}>
          <path d="M12 3L22 20H2z" />
          <path d="M12 10v4.5M12 17v.4" />
        </svg>
      )
    case 'na':
      return (
        <svg {...p}>
          <circle cx="12" cy="12" r="9.5" />
          <path d="M8 12h8" />
        </svg>
      )
    case 'needs':
      return (
        <svg {...p}>
          <circle cx="12" cy="12" r="9.5" />
          <path d="M9.5 9.5a2.6 2.6 0 015 .8c0 1.7-2.5 2-2.5 3.7M12 17v.4" />
        </svg>
      )
    case 'unverified':
      return (
        <svg {...p} style={{ color: 'var(--warn)' }}>
          <circle cx="12" cy="12" r="9.5" strokeDasharray="2.6 2.6" />
          <path d="M9.5 9.5a2.6 2.6 0 015 .8c0 1.7-2.5 2-2.5 3.7M12 17v.4" />
        </svg>
      )
    case 'info':
      return (
        <svg {...p}>
          <circle cx="12" cy="12" r="9.5" />
          <path d="M12 11v6M12 7.4v.4" />
        </svg>
      )
    case 'alert':
      return (
        <svg {...p} style={{ color: 'var(--accent)' }}>
          <path d="M12 3L22 20H2z" />
          <path d="M12 10v4.5M12 17v.4" />
        </svg>
      )
    case 'tier1':
      return (
        <svg {...p} style={{ color: 'var(--accent)' }}>
          <circle cx="12" cy="12" r="9.5" />
          <circle cx="12" cy="12" r="4.5" fill="currentColor" />
        </svg>
      )
    case 'tier2':
      return (
        <svg {...p} style={{ color: 'var(--accent)' }}>
          <circle cx="12" cy="12" r="6" />
        </svg>
      )
    case 'tier3':
      return (
        <svg {...p}>
          <circle cx="12" cy="12" r="3.5" />
        </svg>
      )
    case 'lead':
      return (
        <svg {...p} style={{ color: 'var(--accent)' }}>
          <rect x="4.5" y="4.5" width="15" height="15" fill="currentColor" />
        </svg>
      )
    case 'grr':
      return (
        <svg {...p} style={{ color: 'var(--accent)' }}>
          <rect x="4.5" y="4.5" width="15" height="15" />
          <path d="M4.5 12l7.5-7.5M4.5 19.5L19.5 4.5M12 19.5l7.5-7.5" />
        </svg>
      )
    case 'non_lead':
      return (
        <svg {...p}>
          <circle cx="12" cy="12" r="9.5" />
          <path d="M8 12h8" />
        </svg>
      )
    case 'unknown':
      return (
        <svg {...p}>
          <rect x="3.5" y="3.5" width="17" height="17" strokeDasharray="2.6 2.6" />
          <path d="M9.5 9.5a2.6 2.6 0 015 .8c0 1.7-2.5 2-2.5 3.7M12 17v.4" />
        </svg>
      )
  }
}

export function Working({ label }: { label: string }) {
  return (
    <div className="working" role="status">
      <Art name="drop" />
      <span>{label}</span>
    </div>
  )
}

export function Message({ children, kind = 'info' }: { children: ReactNode; kind?: 'info' | 'error' }) {
  return (
    <div className={`msg ${kind}`} role={kind === 'error' ? 'alert' : 'status'}>
      <Icon name={kind === 'error' ? 'alert' : 'info'} />
      <p>{children}</p>
    </div>
  )
}
