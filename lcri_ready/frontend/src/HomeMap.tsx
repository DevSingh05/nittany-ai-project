import L from 'leaflet'
import 'leaflet.markercluster'
import 'leaflet/dist/leaflet.css'
import 'leaflet.markercluster/dist/MarkerCluster.css'
import { useEffect, useRef } from 'react'
import { content as k } from './content'
import counties from './geo/pa-counties.json'
import { iconFor, type Pt } from './LineMap'

const m = k.map
const h = k.home
const OSM = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png'

/** County names in the EPA data and in the outlines are compared in lower case without the word County. */
export const countyKey = (s: string) => s.toLowerCase().replace(/\s+county$/i, '').trim()

export type View = 'pa' | 'world' | 'lines'
export type Depth = 'pa' | 'county' | 'system' | 'lines' | 'line'

/**
 * Pennsylvania county map. Counties are shaded by a figure from the service. Optional line marks
 * are drawn when the loaded inventory has real coordinates. No tile request is made until `basemap` is true.
 */
export function HomeMap({
  values,
  selectedCounty,
  onCounty,
  points,
  selectedLine,
  onLine,
  basemap,
  view,
  viewTick,
  depth,
  stops,
  crewsOn,
  fly,
}: {
  values: Map<string, number>
  selectedCounty: string | null
  onCounty: (key: string | null) => void
  points: Pt[]
  selectedLine: string | null
  onLine: (id: string) => void
  basemap: boolean
  view: View
  /** Changes whenever the visitor asks for a view, even the same one twice. */
  viewTick: number
  depth: Depth
  /** Ranked lines the simulated crews travel between, in ranking order. */
  stops: Pt[]
  crewsOn: boolean
  /** Fly to a point, for example the address the visitor checked. */
  fly: { lat: number; lon: number; tick: number } | null
}) {
  const el = useRef<HTMLDivElement>(null)
  const map = useRef<L.Map | null>(null)
  const layer = useRef<L.GeoJSON | null>(null)
  const tiles = useRef<L.TileLayer | null>(null)
  const group = useRef<L.MarkerClusterGroup | null>(null)
  const markers = useRef(new Map<string, L.Marker>())
  const pickCounty = useRef(onCounty)
  const pickLine = useRef(onLine)
  pickCounty.current = onCounty
  pickLine.current = onLine
  const lastLine = useRef<string | null>(null)

  const max = Math.max(1, ...values.values())

  useEffect(() => {
    if (!el.current) return
    const mp = L.map(el.current, { attributionControl: true, maxZoom: 19, minZoom: 1, zoomSnap: 0.25 })
    mp.attributionControl.setPrefix(false)
    map.current = mp
    // County numbers would pile up when the map is zoomed far out, so they hide there.
    mp.on('zoomend', () => mp.getContainer().classList.toggle('far', mp.getZoom() < 5.5))
    const gj = L.geoJSON(counties as unknown as GeoJSON.FeatureCollection, {
      style: () => ({ color: '#1c2a2f', weight: 1, fillColor: '#a8430a', fillOpacity: 0 }),
      onEachFeature: (f, lyr) => {
        const key = countyKey(String(f.properties?.name ?? ''))
        lyr.on('click', () => pickCounty.current(key))
        lyr.on('mouseover', () => (lyr as L.Path).setStyle({ weight: 2 }))
        lyr.on('mouseout', () => gj.resetStyle(lyr as L.Path))
      },
    }).addTo(mp)
    layer.current = gj
    mp.fitBounds(gj.getBounds(), { padding: [10, 10] })
    return () => {
      mp.remove()
      map.current = null
    }
  }, [])

  // Shade the counties, label those with a figure and ring the selected one.
  useEffect(() => {
    const gj = layer.current
    if (!gj) return
    gj.eachLayer((lyr) => {
      const path = lyr as L.Path & { feature?: GeoJSON.Feature }
      const key = countyKey(String(path.feature?.properties?.name ?? ''))
      const v = values.get(key) ?? 0
      const sel = key === selectedCounty
      path.setStyle({
        color: sel ? '#0a58b0' : '#1c2a2f',
        weight: sel ? 3 : 1,
        fillColor: '#a8430a',
        fillOpacity: v > 0 ? 0.12 + 0.68 * Math.sqrt(v / max) : 0,
      })
      path.unbindTooltip()
      if (v > 0) {
        path.bindTooltip(String(v), { permanent: true, direction: 'center', className: 'county-count', interactive: false })
      }
      if (sel) path.bringToFront()
    })
  }, [values, selectedCounty, max])

  // Line marks, clustered.
  useEffect(() => {
    const mp = map.current
    if (!mp) return
    group.current?.remove()
    markers.current.clear()
    if (!points.length) return
    const cg = L.markerClusterGroup({
      chunkedLoading: true,
      maxClusterRadius: 46,
      showCoverageOnHover: false,
      iconCreateFunction: (c) =>
        L.divIcon({ className: 'lcri-cluster', html: `<span>${c.getChildCount()}</span>`, iconSize: [34, 34] }),
    })
    const ms = points.map((p) => {
      const mk = L.marker([p.line.lat as number, p.line.lon as number], {
        icon: iconFor(p, false),
        title: p.line.address,
        alt: p.line.address,
        keyboard: true,
      })
      mk.on('click', () => pickLine.current(p.line.line_id))
      markers.current.set(p.line.line_id, mk)
      return mk
    })
    cg.addLayers(ms)
    cg.addTo(mp)
    group.current = cg
  }, [points])

  useEffect(() => {
    const byId = new Map(points.map((p) => [p.line.line_id, p]))
    for (const id of [lastLine.current, selectedLine]) {
      const mk = id ? markers.current.get(id) : undefined
      const p = id ? byId.get(id) : undefined
      if (mk && p) mk.setIcon(iconFor(p, id === selectedLine))
    }
    lastLine.current = selectedLine
  }, [selectedLine, points])

  useEffect(() => {
    const mp = map.current
    if (!mp) return
    if (basemap && !tiles.current) {
      tiles.current = L.tileLayer(OSM, {
        maxZoom: 19,
        attribution: `<a href="${m.attributionLink}" target="_blank" rel="noreferrer">${m.attribution}</a>`,
      }).addTo(mp)
      tiles.current.bringToBack()
    } else if (!basemap && tiles.current) {
      tiles.current.remove()
      tiles.current = null
    }
  }, [basemap])

  useEffect(() => {
    const mp = map.current
    if (mp && fly) mp.flyTo([fly.lat, fly.lon], 17, { duration: 1.4 })
  }, [fly])

  // Fly down to a county when one is chosen.
  useEffect(() => {
    const mp = map.current
    const gj = layer.current
    if (!mp || !gj || !selectedCounty) return
    gj.eachLayer((lyr) => {
      const path = lyr as L.Polygon & { feature?: GeoJSON.Feature }
      if (countyKey(String(path.feature?.properties?.name ?? '')) === selectedCounty) {
        mp.flyToBounds(path.getBounds(), { padding: [30, 30], duration: 1.1 })
      }
    })
  }, [selectedCounty])

  // Simulated crews. They only animate: the stops and their order come from the real ranking.
  useEffect(() => {
    const mp = map.current
    if (!mp || !crewsOn || stops.length < 2) return
    if (!mp.getPane('routes')) mp.createPane('routes').style.zIndex = '450'
    const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    const pos = stops.map((p) => L.latLng(p.line.lat as number, p.line.lon as number))
    const lanes = [pos.filter((_, i) => i % 2 === 0), pos.filter((_, i) => i % 2 === 1)].filter((l) => l.length > 0)
    const layers: L.Layer[] = []
    const frames: number[] = []
    lanes.forEach((lane, n) => {
      layers.push(L.polyline(lane, { pane: 'routes', color: '#a8430a', weight: 1, dashArray: '4 5' }).addTo(mp))
      const crew = L.marker(lane[0], {
        pane: 'routes',
        interactive: false,
        keyboard: false,
        icon: L.divIcon({ className: 'crew-mark', html: `<span>${n + 1}</span>`, iconSize: [22, 22] }),
      }).addTo(mp)
      layers.push(crew)
      if (reduce || lane.length < 2) return
      const t0 = performance.now() + n * 1200
      const leg = 2600
      const tick = (now: number) => {
        const t = Math.max(0, now - t0)
        const i = Math.floor(t / leg) % lane.length
        const f = (t % leg) / leg
        const a = lane[i]
        const b = lane[(i + 1) % lane.length]
        crew.setLatLng([a.lat + (b.lat - a.lat) * f, a.lng + (b.lng - a.lng) * f])
        frames[n] = requestAnimationFrame(tick)
      }
      frames[n] = requestAnimationFrame(tick)
    })
    return () => {
      frames.forEach((f) => cancelAnimationFrame(f))
      layers.forEach((l) => l.remove())
    }
  }, [crewsOn, stops])

  // Move the camera when the visitor asks for a view.
  useEffect(() => {
    const mp = map.current
    if (!mp) return
    if (view === 'world') mp.flyTo([20, 0], 2, { duration: 1.2 })
    else if (view === 'lines' && group.current && points.length) mp.flyToBounds(group.current.getBounds().pad(0.15), { maxZoom: 16, duration: 1.2 })
    else if (layer.current) mp.flyToBounds(layer.current.getBounds(), { padding: [10, 10], duration: 1.2 })
    // viewTick makes a repeated request run again
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [viewTick])

  return <div ref={el} className={`leaflet-host home-map depth-${depth} ${basemap ? '' : 'plain'}`} role="application" aria-label={h.mapLabel} />
}
