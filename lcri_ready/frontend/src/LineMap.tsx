import L from 'leaflet'
import 'leaflet.markercluster'
import 'leaflet/dist/leaflet.css'
import 'leaflet.markercluster/dist/MarkerCluster.css'
import { useEffect, useRef } from 'react'
import { content as k } from './content'
import type { Kind } from './StreetMap'
import { Mark, kindOf } from './StreetMap'
import type { RiskScore, ServiceLine } from './types'

const m = k.map

export interface Pt {
  line: ServiceLine
  score?: RiskScore
}

/** SVG for one mark, as a string so Leaflet can use it as a marker icon. */
function markHtml(kind: Kind, school: boolean, selected: boolean): string {
  const body: Record<Kind, string> = {
    tier1:
      '<circle r="8.5" fill="none" stroke="#a8430a"/><circle r="3.6" fill="#a8430a" stroke="#a8430a"/>',
    tier2: '<circle r="4.2" fill="#f6f1e7" stroke="#a8430a"/>',
    tier3: '<circle r="2.8" fill="#f6f1e7" stroke="#1c2a2f"/>',
    lead: '<rect x="-3.8" y="-3.8" width="7.6" height="7.6" fill="#1c2a2f" stroke="#1c2a2f"/>',
    nonLead: '<path d="M-3.5 0H3.5" stroke="#1c2a2f"/>',
    unranked: '<path d="M-3.2 -3.2L3.2 3.2M3.2 -3.2L-3.2 3.2" stroke="#1c2a2f"/>',
  }
  const box = school ? '<rect x="-9" y="-9" width="18" height="18" fill="none" stroke="#1c2a2f"/>' : ''
  const sel = selected ? '<circle r="13" fill="none" stroke="#0a58b0" stroke-width="2"/>' : ''
  return `<svg width="28" height="28" viewBox="-14 -14 28 28" aria-hidden="true" stroke-width="1.2">${sel}${box}${body[kind]}</svg>`
}

export function iconFor(p: Pt, selected: boolean) {
  return L.divIcon({
    className: 'lcri-marker',
    html: markHtml(kindOf(p.line, p.score), p.line.is_school_or_childcare, selected),
    iconSize: [28, 28],
    iconAnchor: [14, 14],
  })
}

const OSM = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png'

/**
 * A Leaflet map of lines that have real coordinates. No tile request is made until `basemap` is true.
 * Until then the map shows a plain hairline background.
 */
export function LineMap({
  points,
  basemap,
  selectedId,
  onSelect,
}: {
  points: Pt[]
  basemap: boolean
  selectedId: string | null
  onSelect: (id: string) => void
}) {
  const el = useRef<HTMLDivElement>(null)
  const map = useRef<L.Map | null>(null)
  const tiles = useRef<L.TileLayer | null>(null)
  const group = useRef<L.MarkerClusterGroup | null>(null)
  const markers = useRef(new Map<string, L.Marker>())
  const pick = useRef(onSelect)
  pick.current = onSelect

  useEffect(() => {
    if (!el.current) return
    const mp = L.map(el.current, { zoomControl: true, attributionControl: true, maxZoom: 19, minZoom: 2 })
    mp.attributionControl.setPrefix(false)
    map.current = mp
    return () => {
      mp.remove()
      map.current = null
    }
  }, [])

  useEffect(() => {
    const mp = map.current
    if (!mp) return
    group.current?.remove()
    markers.current.clear()
    const cg = L.markerClusterGroup({
      chunkedLoading: true,
      maxClusterRadius: 46,
      showCoverageOnHover: false,
      iconCreateFunction: (c) =>
        L.divIcon({
          className: 'lcri-cluster',
          html: `<span>${c.getChildCount()}</span>`,
          iconSize: [34, 34],
        }),
    })
    const ms: L.Marker[] = []
    for (const p of points) {
      const mk = L.marker([p.line.lat as number, p.line.lon as number], {
        icon: iconFor(p, false),
        title: p.line.address,
        alt: p.line.address,
        keyboard: true,
      })
      mk.on('click', () => pick.current(p.line.line_id))
      markers.current.set(p.line.line_id, mk)
      ms.push(mk)
    }
    cg.addLayers(ms)
    cg.addTo(mp)
    group.current = cg
    if (ms.length) mp.fitBounds(cg.getBounds().pad(0.1), { maxZoom: 17 })
    else mp.setView([0, 0], 2)
  }, [points])

  useEffect(() => {
    const mp = map.current
    if (!mp) return
    if (basemap && !tiles.current) {
      tiles.current = L.tileLayer(OSM, { maxZoom: 19, attribution: `<a href="${m.attributionLink}" target="_blank" rel="noreferrer">${m.attribution}</a>` }).addTo(mp)
    } else if (!basemap && tiles.current) {
      tiles.current.remove()
      tiles.current = null
    }
  }, [basemap])

  // Redraw the selected marker with a focus ring.
  const last = useRef<string | null>(null)
  useEffect(() => {
    const byId = new Map(points.map((p) => [p.line.line_id, p]))
    for (const id of [last.current, selectedId]) {
      const mk = id ? markers.current.get(id) : undefined
      const p = id ? byId.get(id) : undefined
      if (mk && p) mk.setIcon(iconFor(p, id === selectedId))
    }
    last.current = selectedId
  }, [selectedId, points])

  return <div ref={el} className={`leaflet-host ${basemap ? '' : 'plain'}`} role="application" aria-label={m.mapLabel} />
}

/** A schematic map for synthetic data, drawn from the local x and y fields. Never a real place. */
export function GridMap({
  points,
  selectedId,
  onSelect,
}: {
  points: Pt[]
  selectedId: string | null
  onSelect: (id: string) => void
}) {
  const xs = points.map((p) => p.line.x as number)
  const ys = points.map((p) => p.line.y as number)
  const [x0, x1] = [Math.min(...xs), Math.max(...xs)]
  const [y0, y1] = [Math.min(...ys), Math.max(...ys)]
  const W = 900
  const H = Math.max(260, Math.min(700, ((y1 - y0 || 1) / (x1 - x0 || 1)) * W))
  const sx = (v: number) => 30 + ((v - x0) / (x1 - x0 || 1)) * (W - 60)
  const sy = (v: number) => 30 + ((v - y0) / (y1 - y0 || 1)) * (H - 60)
  return (
    <div className="mapbox">
      <svg viewBox={`0 0 ${W} ${H}`} role="group" aria-label={m.mapLabel} style={{ color: 'var(--ink)' }}>
        {[0.25, 0.5, 0.75].map((f) => (
          <g key={f} stroke="var(--rule)" strokeWidth="1">
            <path d={`M30 ${30 + f * (H - 60)}H${W - 30}`} />
            <path d={`M${30 + f * (W - 60)} 30V${H - 30}`} />
          </g>
        ))}
        <rect x="30" y="30" width={W - 60} height={H - 60} fill="none" stroke="var(--rule-strong)" strokeWidth="1" />
        {points.map((p) => {
          const id = p.line.line_id
          const cx = sx(p.line.x as number)
          const cy = sy(p.line.y as number)
          return (
            <g
              key={id}
              role="button"
              tabIndex={0}
              aria-label={p.line.address}
              onClick={() => onSelect(id)}
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                  e.preventDefault()
                  onSelect(id)
                }
              }}
              className="grid-mark"
            >
              <circle cx={cx} cy={cy} r="12" fill="transparent" />
              {id === selectedId && <circle cx={cx} cy={cy} r="13" fill="none" stroke="var(--focus)" strokeWidth="2" />}
              {p.line.is_school_or_childcare && (
                <rect x={cx - 9} y={cy - 9} width="18" height="18" fill="none" stroke="currentColor" strokeWidth="1" />
              )}
              <Mark kind={kindOf(p.line, p.score)} x={cx} y={cy} />
            </g>
          )
        })}
      </svg>
    </div>
  )
}
