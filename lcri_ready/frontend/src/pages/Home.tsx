import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { Accuracy } from '../Accuracy'
import { AddressCheck } from '../AddressCheck'
import { HeadlineStrip } from '../HeadlineStrip'
import type { LookupMatch } from '../api-extra'
import { content as k } from '../content'
import { DatasetPicker } from '../DatasetPicker'
import { Drawer } from '../Drawer'
import { HomeMap, countyKey, type Depth, type View } from '../HomeMap'
import { useData$ } from '../Layout'
import { formatDate, formatDateTime } from '../lib'
import type { Pt } from '../LineMap'
import { Legend } from '../StreetMap'
import { CountUp, Message, Reveal, Scene, Working } from '../ui'

const h = k.home
const m = k.map
const finite = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v)
const inPa = (lat: number, lon: number) => lat > 39.6 && lat < 42.4 && lon > -80.6 && lon < -74.6

export function Home() {
  const data = useData$()
  const { pa, loaded, analysis } = data
  const [basemap, setBasemap] = useState(false)
  const [county, setCounty] = useState<string | null>(null)
  const [line, setLine] = useState<string | null>(null)
  const [view, setView] = useState<View>('pa')
  const [depth, setDepth] = useState<Depth>('pa')
  const [system, setSystem] = useState<string | null>(null)
  const [crewsOn, setCrewsOn] = useState(false)
  const want = useRef<'lines' | null>(null)
  const [fly, setFly] = useState<{ lat: number; lon: number; tick: number } | null>(null)
  const [pending, setPending] = useState<{ lineId: string | null; lat: number | null; lon: number | null } | null>(null)
  const [params, setParams] = useSearchParams()
  const [tick, setTick] = useState(0)
  const [shared, setShared] = useState<{ dataset: string; line: string } | null>(null)
  const ask = (v: View) => {
    setView(v)
    setTick((t) => t + 1)
  }

  const d = pa.data
  const values = useMemo(() => new Map((d?.counties ?? []).map((c) => [countyKey(c.county), c.violations])), [d])
  const total = d?.totals?.violations ?? (d?.counties ?? []).reduce((a, c) => a + c.violations, 0)
  const shaded = (d?.counties ?? []).filter((c) => c.violations > 0)
  const systems = d?.totals?.systems ?? new Set((d?.items ?? []).map((i) => i.pwsid)).size
  const health = d?.totals?.health_based_violations ?? (d?.items ?? []).filter((i) => i.is_health_based === true).length
  const notHealth = Math.max(0, total - health)

  const all = useMemo<Pt[]>(() => {
    if (!loaded) return []
    const byId = new Map(analysis.scores.map((s) => [s.line_id, s]))
    return loaded.inventory.lines.map((l) => ({ line: l, score: byId.get(l.line_id) }))
  }, [loaded, analysis.scores])
  const points = useMemo(() => all.filter((p) => finite(p.line.lat) && finite(p.line.lon)), [all])
  const outside = points.some((p) => !inPa(p.line.lat as number, p.line.lon as number))
  const selectedPt = all.find((p) => p.line.line_id === line) ?? null

  // After a dataset with coordinates finishes loading, go down to the lines level if the visitor asked for it.
  useEffect(() => {
    if (want.current === 'lines' && points.length) {
      want.current = null
      setDepth('lines')
      ask('lines')
    }
  }, [points])

  // A match from the address check, or a shared link: go down to that line once its dataset is loaded.
  useEffect(() => {
    if (!pending || !points.length) return
    const pt = pending.lineId ? points.find((p) => p.line.line_id === pending.lineId) : undefined
    const lat = pt ? (pt.line.lat as number) : pending.lat
    const lon = pt ? (pt.line.lon as number) : pending.lon
    if (lat === null || lon === null) return
    setPending(null)
    setCounty(null)
    setSystem(null)
    if (pt) {
      setLine(pt.line.line_id)
      setDepth('line')
    } else setDepth('lines')
    setFly({ lat, lon, tick: Date.now() })
  }, [pending, points])

  const onMatch = (m: LookupMatch, dataset: string) => {
    setPending({ lineId: m.line_id, lat: m.lat, lon: m.lon })
    if (dataset && dataset !== data.datasetId) void data.select(dataset)
  }

  useEffect(() => {
    const ds = params.get('dataset')
    const ln = params.get('line')
    if (ds && ln) {
      setShared({ dataset: ds, line: ln })
      setPending({ lineId: ln, lat: null, lon: null })
      if (ds !== data.datasetId) void data.select(ds)
      setParams({}, { replace: true })
    }
    // run once for a shared link
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const inLines = depth === 'lines' || depth === 'line'
  const stops = useMemo(
    () =>
      inLines
        ? points
            .filter((p) => p.score?.tier === 'tier_1_inspect_first')
            .sort((a, b) => (b.score?.p_lead ?? 0) - (a.score?.p_lead ?? 0))
            .slice(0, 6)
        : [],
    [inLines, points],
  )

  const pickCounty = (key: string | null) => {
    setLine(null)
    setSystem(null)
    setCrewsOn(false)
    setCounty(key)
    setDepth(key ? 'county' : 'pa')
  }
  const up = (to: Depth) => {
    setCrewsOn(false)
    if (to === 'pa') {
      setCounty(null)
      setSystem(null)
      setLine(null)
      ask('pa')
    }
    if (to === 'county') {
      setSystem(null)
      setLine(null)
    }
    if (to === 'system') setLine(null)
    if (to === 'lines') setLine(null)
    setDepth(to)
  }
  const goLines = (datasetId: string | null) => {
    if (datasetId && datasetId !== data.datasetId) {
      want.current = 'lines'
      void data.select(datasetId)
    } else if (points.length) {
      setDepth('lines')
      ask('lines')
    }
  }

  const sysInfo = (d?.items ?? []).find((i) => i.pwsid === system) ?? null
  const sysDataset = data.datasets.find((x) => x.pwsId === system) ?? null
  const otherDataset = data.datasets.find((x) => x.state !== 'PA') ?? data.datasets[0] ?? null
  const sel = d?.counties.find((c) => countyKey(c.county) === county) ?? null
  const selItems = (d?.items ?? []).filter((i) => i.county && countyKey(i.county) === county)
  const systemsInCounty = useMemo(() => {
    const acc = new Map<string, { pwsid: string; name: string; n: number }>()
    for (const i of selItems) acc.set(i.pwsid, { pwsid: i.pwsid, name: i.name, n: (acc.get(i.pwsid)?.n ?? 0) + 1 })
    return [...acc.values()].sort((a, b) => b.n - a.n)
  }, [selItems])
  const rows = [...shaded].sort((a, b) => b.violations - a.violations || a.county.localeCompare(b.county))

  return (
    <>
      <section className="wrap home-head" aria-labelledby="home-h">
        <div>
          <p className="eyebrow">{h.kicker}</p>
          <h1 id="home-h">{h.title}</h1>
          <p className="lede">{h.lede}</p>
        </div>
        <div className="headline" aria-live="polite">
          {pa.status === 'working' && <Working label={h.waiting} />}
          {pa.status === 'error' && <Message kind="error">{pa.error ?? h.unavailable}</Message>}
          {d && (
            <>
              <p className="eyebrow">{h.headline}</p>
              <div className="bignums">
                <div className="bignum hot">
                  <div className="n">
                    <CountUp value={total} />
                  </div>
                  <div className="l">{h.headline}</div>
                </div>
                <div className="bignum">
                  <div className="n">
                    <CountUp value={systems} />
                  </div>
                  <div className="l">{h.systemsLabel}</div>
                </div>
                <div className="bignum">
                  <div className="n">
                    <CountUp value={shaded.length} />
                  </div>
                  <div className="l">{h.countiesLabel}</div>
                </div>
              </div>
              <p className="muted cite">
                {health} {h.healthLabel}, {notHealth} {h.otherLabel}. {h.window(formatDate(d.window_start), formatDate(d.window_end))}.{' '}
                {h.sourceLine(d.source, d.fetched_at ? formatDateTime(d.fetched_at) : k.banner.publicNoTime)}
              </p>
            </>
          )}
        </div>
      </section>

      <div className="wrap">
        <AddressCheck data={data} onMatch={onMatch} shared={shared} />
      </div>

      <section className="wrap" aria-labelledby="map-h">
        <h2 id="map-h" className="sub">
          {h.mapHeading}
        </h2>
        <p className="muted">{h.shadeKey}</p>
        <nav className="crumbs" aria-label={h.crumbLabel}>
          <ol>
            <li>
              <button type="button" className="linkish" aria-current={depth === 'pa' && county === null ? 'location' : undefined} onClick={() => up('pa')}>
                {view === 'world' ? h.crumbWorld : h.crumbPa}
              </button>
            </li>
            {county && sel && (
              <li>
                <button type="button" className="linkish" aria-current={depth === 'county' ? 'location' : undefined} onClick={() => up('county')}>
                  {sel.county}
                </button>
              </li>
            )}
            {system && sysInfo && (
              <li>
                <button type="button" className="linkish" aria-current={depth === 'system' ? 'location' : undefined} onClick={() => up('system')}>
                  {sysInfo.name}
                </button>
              </li>
            )}
            {inLines && (
              <li>
                <button type="button" className="linkish" aria-current={depth === 'lines' ? 'location' : undefined} onClick={() => up('lines')}>
                  {h.crumbLines}
                </button>
              </li>
            )}
            {depth === 'line' && selectedPt && (
              <li>
                <span aria-current="location">{selectedPt.line.address}</span>
              </li>
            )}
          </ol>
        </nav>
        <p className="muted cite" role="status">
          {h.levelHint[view === 'world' ? 'world' : depth]}
        </p>
        <div className="map-tools">
          <button type="button" className="btn ghost" onClick={() => up('pa')}>
            {h.zoomPa}
          </button>
          <button
            type="button"
            className="btn ghost"
            onClick={() => {
              up('pa')
              ask('world')
            }}
          >
            {h.zoomWorld}
          </button>
          {points.length > 0 && (
            <button type="button" className="btn ghost" onClick={() => goLines(null)}>
              {h.zoomLines}
            </button>
          )}
          <button
            type="button"
            className="btn ghost"
            aria-pressed={basemap}
            aria-describedby="bm-help"
            onClick={() => setBasemap((b) => !b)}
          >
            {basemap ? m.basemapHide : m.basemapButton}
          </button>
        </div>
        <p className="muted cite" id="bm-help">
          {basemap ? m.basemapOn : `${m.basemapOff} ${m.basemapWarn}`}
        </p>

        <div className="map-layout">
          <div>
            <HomeMap
              values={values}
              selectedCounty={county}
              onCounty={(c) => pickCounty(c === county ? null : c)}
              points={inLines ? points : []}
              selectedLine={line}
              onLine={(id) => {
                setLine(id)
                setDepth('line')
              }}
              basemap={basemap}
              view={view}
              viewTick={tick}
              depth={depth}
              stops={stops}
              crewsOn={crewsOn}
              fly={fly}
            />
            {inLines && <Legend />}
            {inLines && outside && <p className="muted cite">{h.linesFar}</p>}
          </div>
          {selectedPt && depth === 'line' ? (
            <Drawer pt={selectedPt} data={data} onClose={() => up('lines')} />
          ) : (
            <aside className={`drawer ${sel || inLines ? '' : 'empty'}`} aria-live="polite" aria-label={h.panelHeading}>
              {inLines ? (
                points.length === 0 ? (
                  <p>{h.linesLevelNone}</p>
                ) : (
                  <>
                    <p className="eyebrow">{h.crumbLines}</p>
                    <p>{loaded?.inventory.system.name}</p>
                    <p className="muted">
                      {h.streetsHeading}: {new Set(points.map((p) => p.line.address.replace(/^\d+[A-Za-z]?\s+/, ''))).size}
                    </p>
                    <p className="muted">{h.linesCount(points.length)}</p>
                  </>
                )
              ) : depth === 'system' && system ? (
                <>
                  <div className="drawer-top">
                    <p className="eyebrow">{h.panelHeading}</p>
                    <button type="button" className="btn ghost" onClick={() => up('county')}>
                      {h.systemBack}
                    </button>
                  </div>
                  <h2 className="sub">{sysInfo?.name}</h2>
                  <p className="muted">{system}</p>
                  {sysDataset ? (
                    <>
                      <p>{h.systemHasLines}</p>
                      <button type="button" className="btn" onClick={() => goLines(sysDataset.id)}>
                        {h.showLines}
                      </button>
                    </>
                  ) : (
                    <>
                      <p>{h.systemNoLines}</p>
                      {otherDataset && (
                        <>
                          <p className="muted">{h.jumpNote}</p>
                          <button type="button" className="btn" onClick={() => goLines(otherDataset.id)}>
                            {h.jumpNorfolk}: {otherDataset.name}
                          </button>
                        </>
                      )}
                    </>
                  )}
                  <ul className="rule-mini">
                    {selItems
                      .filter((i) => i.pwsid === system)
                      .map((i, n) => (
                        <li key={n}>
                          <span className={`vtag ${i.is_health_based ? '' : 'no'}`}>
                            {i.is_health_based === true ? h.healthYes : i.is_health_based === false ? h.healthNo : h.healthUnknown}
                          </span>{' '}
                          <span className="muted">
                            {h.code} {i.violation_code ?? h.notReported}. {h.began} {i.begin_date ? formatDate(i.begin_date) : h.notReported}. {h.status} {i.status ?? h.notReported}.
                          </span>
                        </li>
                      ))}
                  </ul>
                </>
              ) : sel ? (
                <>
                  <div className="drawer-top">
                    <p className="eyebrow">{h.panelHeading}</p>
                    <button type="button" className="btn ghost" onClick={() => up('pa')}>
                      {h.clear}
                    </button>
                  </div>
                  <h2 className="sub">{sel.county}</h2>
                  <p>
                    {h.countyViolations(sel.violations)}. {h.countySystems(sel.systems)}.
                    {sel.population_served !== null && ` ${h.population}: ${sel.population_served.toLocaleString('en-US')}.`}
                  </p>
                  <h3 className="sub">{h.systemsHeading}</h3>
                  <p className="muted cite">{h.systemsNoCoords}</p>
                  {systemsInCounty.length === 0 ? (
                    <p>{h.systemsNone}</p>
                  ) : (
                    <ul className="rule-mini">
                      {systemsInCounty.map((x) => (
                        <li key={x.pwsid}>
                          <button
                            type="button"
                            className="linkish"
                            onClick={() => {
                              setSystem(x.pwsid)
                              setDepth('system')
                            }}
                          >
                            {x.name}
                          </button>{' '}
                          <span className="muted">
                            ({x.pwsid}) {h.countyViolations(x.n)}
                          </span>
                        </li>
                      ))}
                    </ul>
                  )}
                  {points.length > 0 && (
                    <button type="button" className="btn ghost" onClick={() => goLines(null)}>
                      {h.showLines}
                    </button>
                  )}
                </>
              ) : (
                <p className="muted">{h.panelEmpty}</p>
              )}
            </aside>
          )}
        </div>

        {inLines && stops.length > 0 && (
          <div className="dispatch" aria-labelledby="disp-h">
            <h3 id="disp-h" className="sub">
              {h.dispatch.heading}
            </h3>
            <p className="note">{h.dispatch.label}</p>
            <p className="muted">{h.dispatch.help}</p>
            <button type="button" className="btn ghost" aria-pressed={crewsOn} onClick={() => setCrewsOn((c) => !c)}>
              {crewsOn ? h.dispatch.stop : h.dispatch.start}
            </button>
            <ol className="stops">
              {stops.map((p, i) => (
                <li key={p.line.line_id}>
                  <span className="muted">
                    {h.dispatch.crew((i % 2) + 1)}, {h.dispatch.stop_n(i + 1)}:
                  </span>{' '}
                  {p.line.address}
                </li>
              ))}
            </ol>
          </div>
        )}
        {inLines && stops.length === 0 && points.length > 0 && <p className="muted">{h.dispatch.none}</p>}
      </section>

      <section className="wrap section" aria-labelledby="tbl-h">
        <h2 id="tbl-h" className="sub">
          {h.tableHeading}
        </h2>
        {d && rows.length === 0 && <p>{h.emptyWindow}</p>}
        {rows.length > 0 && (
          <div className="table-scroll">
            <table>
              <caption>{h.tableCaption}</caption>
              <thead>
                <tr>
                  <th scope="col">{h.colCounty}</th>
                  <th scope="col" className="num">
                    {h.colSystems}
                  </th>
                  <th scope="col" className="num">
                    {h.colViolations}
                  </th>
                  <th scope="col" className="num">
                    {h.colPop}
                  </th>
                </tr>
              </thead>
              <tbody>
                {rows.map((c) => (
                  <tr key={c.county}>
                    <th scope="row">
                      <button
                        type="button"
                        className="linkish"
                        aria-pressed={county === countyKey(c.county)}
                        onClick={() => pickCounty(countyKey(c.county))}
                      >
                        {c.county}
                      </button>
                    </th>
                    <td className="num">{c.systems.toLocaleString('en-US')}</td>
                    <td className="num">{c.violations.toLocaleString('en-US')}</td>
                    <td className="num">{c.population_served?.toLocaleString('en-US') ?? h.notReported}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <HeadlineStrip data={data} />

      <section className="wrap section split" aria-labelledby="what-h">
        <Reveal>
          <h2 id="what-h" className="q">
            {h.whatTitle}
          </h2>
          <p>{h.whatBody}</p>
          <p className="note">{h.noDeaths}</p>
        </Reveal>
        <Reveal delay={0.1}>
          <Scene name="pipe" caption={k.captions.pipe} label={k.sceneNames.pipe} />
        </Reveal>
      </section>

      <Accuracy />

      <section className="wrap section" aria-labelledby="lines-h">
        <h2 id="lines-h" className="sub">
          {h.linesHeading}
        </h2>
        <p className="muted">{h.linesLede}</p>
        <DatasetPicker data={data} />
        {loaded && points.length === 0 && <p className="muted">{h.linesNone}</p>}
        <p style={{ marginTop: '1rem' }}>
          <Link to="/lookup">{k.nav.lookup}</Link>
        </p>
      </section>

      <section className="wrap section split flip" aria-labelledby="exp-h">
        <Reveal>
          <h2 id="exp-h" className="q">
            {h.explainHeading}
          </h2>
          <p>{h.explainBody}</p>
          <p>{h.pipeBody}</p>
        </Reveal>
        <Reveal delay={0.1}>
          <Scene name="street" caption={k.captions.street} label={k.sceneNames.street} />
        </Reveal>
      </section>
    </>
  )
}
