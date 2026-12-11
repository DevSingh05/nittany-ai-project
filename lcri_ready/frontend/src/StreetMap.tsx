import { motion, useReducedMotion } from 'framer-motion'
import { useEffect, useMemo, useRef, useState } from 'react'
import { content as k } from './content'
import { bucketOf, groupByStreet } from './lib'
import type { Inventory, RiskScore, ServiceLine } from './types'

const c = k.tabs.priority
const ROW = 62
const PAD = 14
const MAX_STREETS = 60

export type Kind = 'tier1' | 'tier2' | 'tier3' | 'lead' | 'nonLead' | 'unranked'

export function kindOf(line: ServiceLine, score?: RiskScore): Kind {
  if (score) {
    return score.tier === 'tier_1_inspect_first' ? 'tier1' : score.tier === 'tier_2_inspect_soon' ? 'tier2' : 'tier3'
  }
  const b = bucketOf(line)
  return b === 'lead' || b === 'grr' ? 'lead' : b === 'non_lead' ? 'nonLead' : 'unranked'
}

/** One mark. Shape and fill differ for every kind, so colour is never the only cue. */
export function Mark({ kind, x, y, big = false }: { kind: Kind; x: number; y: number; big?: boolean }) {
  const t = `translate(${x} ${y})`
  const s = big ? 1.3 : 1
  switch (kind) {
    case 'tier1':
      return (
        <g transform={t} stroke="var(--accent)" fill="none" strokeWidth="1" vectorEffect="non-scaling-stroke">
          <circle r={8.5 * s} />
          <circle r={3.6 * s} fill="var(--accent)" />
        </g>
      )
    case 'tier2':
      return (
        <g transform={t} stroke="var(--accent)" fill="none" strokeWidth="1">
          <circle r={4.2 * s} />
        </g>
      )
    case 'tier3':
      return (
        <g transform={t} stroke="currentColor" fill="none" strokeWidth="1">
          <circle r={2.6 * s} />
        </g>
      )
    case 'lead':
      return (
        <g transform={t} stroke="currentColor" fill="currentColor" strokeWidth="1">
          <rect x={-3.6 * s} y={-3.6 * s} width={7.2 * s} height={7.2 * s} />
        </g>
      )
    case 'nonLead':
      return (
        <g transform={t} stroke="currentColor" strokeWidth="1">
          <path d={`M${-3 * s} 0H${3 * s}`} />
        </g>
      )
    case 'unranked':
      return (
        <g transform={t} stroke="currentColor" strokeWidth="1">
          <path d={`M${-3 * s} ${-3 * s}L${3 * s} ${3 * s}M${3 * s} ${-3 * s}L${-3 * s} ${3 * s}`} />
        </g>
      )
  }
}

export function Legend() {
  const l = c.legend
  const items: [Kind, string][] = [
    ['tier1', l.tier1],
    ['tier2', l.tier2],
    ['tier3', l.tier3],
    ['lead', l.lead],
    ['nonLead', l.nonLead],
    ['unranked', l.unknownUnranked],
  ]
  return (
    <ul className="legend">
      {items.map(([kind, label]) => (
        <li key={kind}>
          <svg width="22" height="22" viewBox="-11 -11 22 22" aria-hidden="true" style={{ color: 'var(--ink)' }}>
            <Mark kind={kind} x={0} y={0} />
          </svg>
          {label}
        </li>
      ))}
      <li>
        <svg width="22" height="22" viewBox="-11 -11 22 22" aria-hidden="true" style={{ color: 'var(--ink)' }}>
          <rect x="-8" y="-8" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1" />
          <Mark kind="tier3" x={0} y={0} />
        </svg>
        {l.childcare}
      </li>
    </ul>
  )
}

/** A hairline street map made from the line data. Odd house numbers sit above a street, even numbers below. */
export function StreetMap({ inventory, scores }: { inventory: Inventory; scores: RiskScore[] }) {
  const box = useRef<HTMLDivElement>(null)
  const [w, setW] = useState(900)
  const reduce = useReducedMotion()

  useEffect(() => {
    const el = box.current
    if (!el) return
    const ro = new ResizeObserver(() => setW(el.clientWidth))
    ro.observe(el)
    setW(el.clientWidth)
    return () => ro.disconnect()
  }, [])

  const all = useMemo(() => groupByStreet(inventory, scores), [inventory, scores])
  const groups = useMemo(() => {
    if (all.length <= MAX_STREETS) return all
    const hot = (g: (typeof all)[number]) => g.lines.filter((x) => x.score?.tier === 'tier_1_inspect_first').length
    return [...all].sort((a, b) => hot(b) - hot(a)).slice(0, MAX_STREETS)
  }, [all])

  const cols = w >= 860 ? 3 : w >= 560 ? 2 : 1
  const colW = (w - PAD * 2) / cols
  const rows = Math.ceil(groups.length / cols)
  const height = rows * ROW + PAD * 2

  let order = 0
  return (
    <div ref={box} className="mapbox">
      <svg
        viewBox={`0 0 ${w} ${height}`}
        width={w}
        height={height}
        role="img"
        aria-label={c.mapAlt(all.length, inventory.lines.length)}
      >
        {groups.map((g, gi) => {
          const col = Math.floor(gi / rows)
          const row = gi % rows
          const x0 = PAD + col * colW + 8
          const x1 = PAD + (col + 1) * colW - 14
          const y = PAD + row * ROW + ROW / 2 + 6
          const step = (x1 - x0 - 12) / Math.max(g.lines.length, 1)
          return (
            <g key={g.street}>
              <text className="map-label" x={x0} y={y - 24}>
                {g.street}
              </text>
              <motion.line
                x1={x0}
                x2={x1}
                y1={y}
                y2={y}
                stroke="currentColor"
                strokeWidth="1"
                initial={reduce ? false : { pathLength: 0, opacity: 0 }}
                whileInView={{ pathLength: 1, opacity: 1 }}
                viewport={{ once: true }}
                transition={{ duration: 0.9, delay: Math.min(gi * 0.03, 0.8) }}
              />
              {g.lines.map(({ line, score, above }, i) => {
                const cx = x0 + 10 + i * step + step / 2
                const cy = y + (above ? -13 : 13)
                const kind = kindOf(line, score)
                const d = reduce ? 0 : Math.min(order++ * 0.006, 1.4) + 0.3
                return (
                  <motion.g
                    key={line.line_id}
                    initial={reduce ? false : { opacity: 0, scale: 0.4 }}
                    whileInView={{ opacity: 1, scale: 1 }}
                    viewport={{ once: true }}
                    transition={{ duration: 0.35, delay: d }}
                    style={{ transformBox: 'fill-box', transformOrigin: 'center' }}
                  >
                    <title>{`${line.address}. ${c.tierNames[score?.tier ?? ''] ?? k.status[bucketOf(line)]}`}</title>
                    <path d={`M${cx} ${y}V${cy}`} stroke="currentColor" strokeWidth="1" opacity="0.4" />
                    {line.is_school_or_childcare && (
                      <rect x={cx - 8} y={cy - 8} width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1" />
                    )}
                    <Mark kind={kind} x={cx} y={cy} />
                  </motion.g>
                )
              })}
            </g>
          )
        })}
      </svg>
    </div>
  )
}
