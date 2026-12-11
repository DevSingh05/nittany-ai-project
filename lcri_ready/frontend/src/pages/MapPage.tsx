import { useMemo, useState } from 'react'
import { content as k } from '../content'
import type { Data } from '../data'
import { DatasetPicker } from '../DatasetPicker'
import { useData$ } from '../Layout'
import { bucketOf, pct } from '../lib'
import { GridMap, LineMap, type Pt } from '../LineMap'
import { Legend, StreetMap } from '../StreetMap'
import { Icon, Message, Working } from '../ui'

const m = k.map
const finite = (v: unknown): v is number => typeof v === 'number' && Number.isFinite(v)

function Drawer({ pt, data, onClose }: { pt: Pt | null; data: Data; onClose: () => void }) {
  const p = k.tabs.priority
  const cm = k.tabs.compliance
  if (!pt)
    return (
      <aside className="drawer empty" aria-live="polite">
        <p className="muted">{m.drawerEmpty}</p>
      </aside>
    )
  const { line, score } = pt
  const b = bucketOf(line)
  const findings = data.analysis.report?.findings ?? []
  return (
    <aside className="drawer" aria-live="polite" aria-label={m.drawerHeading}>
      <div className="drawer-top">
        <p className="eyebrow">{m.drawerHeading}</p>
        <button type="button" className="btn ghost" onClick={onClose}>
          {m.drawerClose}
        </button>
      </div>
      <h2 className="sub">{line.address}</h2>
      {line.is_school_or_childcare && (
        <p>
          <span className="chip">{k.hero.childcareBadge}</span>
        </p>
      )}
      <div className={`verdict ${b}`}>
        <Icon name={b} size={26} />
        <div className="verdict-text" style={{ fontSize: '1.2rem' }}>
          {k.status[b]}
        </div>
      </div>
      <dl className="facts">
        <div>
          <dt>{k.hero.utility}</dt>
          <dd>{k.play.materials[line.utility_side]}</dd>
        </div>
        <div>
          <dt>{k.hero.customer}</dt>
          <dd>{k.play.materials[line.customer_side]}</dd>
        </div>
        <div>
          <dt>{m.how}</dt>
          <dd>{line.source ?? m.noHow}</dd>
        </div>
      </dl>
      <p>{line.verified ? k.hero.verifiedYes : k.hero.verifiedNo}.</p>

      <h3 className="sub">{m.modelHeading}</h3>
      {score ? (
        <>
          <p>
            {p.tierNames[score.tier]}. {p.rangeLabel(pct(score.p_lead), pct(score.p_low), pct(score.p_high))}.
          </p>
          {score.top_factors.length > 0 ? (
            <ul className="reasons">
              {score.top_factors.slice(0, 3).map((f) => (
                <li key={f.feature}>{f.note || f.feature}</li>
              ))}
            </ul>
          ) : (
            <p className="muted">{p.noReasons}</p>
          )}
          <p className="muted cite">{score.caveat}</p>
        </>
      ) : (
        <p className="muted">{b === 'unknown' ? m.modelOnly : m.notRanked}</p>
      )}

      <h3 className="sub">{m.rulesHeading}</h3>
      <p className="muted">{m.rulesLede}</p>
      <ul className="rule-mini">
        {findings
          .filter((f) => f.status !== 'not_applicable')
          .map((f) => (
            <li key={f.rule_id}>
              <span className={`vtag ${f.verified ? '' : 'no'}`}>
                <Icon name={f.verified ? 'verified' : 'unverified'} size={13} />
                {f.verified ? cm.verifiedLabel : cm.unverifiedLabel}
              </span>{' '}
              {f.title} <span className="muted">({cm.statusNames[f.status]}, {f.citation})</span>
            </li>
          ))}
      </ul>
    </aside>
  )
}

export function MapPage() {
  const data = useData$()
  const { loaded, analysis, busy, error } = data
  const [basemap, setBasemap] = useState(false)
  const [sel, setSel] = useState<string | null>(null)

  const all = useMemo<Pt[]>(() => {
    if (!loaded) return []
    const byId = new Map(analysis.scores.map((s) => [s.line_id, s]))
    return loaded.inventory.lines.map((line) => ({ line, score: byId.get(line.line_id) }))
  }, [loaded, analysis.scores])

  const real = useMemo(() => all.filter((p) => finite(p.line.lat) && finite(p.line.lon)), [all])
  const grid = useMemo(() => all.filter((p) => finite(p.line.x) && finite(p.line.y)), [all])
  const mode = real.length > 0 ? 'real' : grid.length > 0 ? 'grid' : 'street'
  const shown = mode === 'real' ? real : mode === 'grid' ? grid : []
  const selected = all.find((p) => p.line.line_id === sel) ?? null

  return (
    <>
      <div className="wrap page-head">
        <p className="eyebrow">{k.nav.map}</p>
        <h1>{k.titles.map}</h1>
        <p className="lede">{m.lede}</p>
        <DatasetPicker data={data} />
      </div>
      <section className="wrap">
        {busy && !loaded && <Working label={k.banner.loading} />}
        {error && <Message kind="error">{error}</Message>}
        {loaded && (
          <>
            <p className="note">
              {mode === 'real' ? m.realMode : mode === 'grid' ? m.gridMode : m.streetMode}
              {mode !== 'street' && shown.length < all.length && ` ${m.missingSome(all.length - shown.length, all.length)}`}
            </p>

            {mode === 'real' && (
              <div className="basemap-box">
                <h2 className="sub">{m.basemapHeading}</h2>
                <p className="muted" id="bm-help">
                  {basemap ? m.basemapOn : m.basemapOff} {!basemap && m.basemapWarn}
                </p>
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
            )}

            {mode === 'street' ? (
              <>
                <StreetMap inventory={loaded.inventory} scores={analysis.scores} />
                <Legend />
              </>
            ) : (
              <div className="map-layout">
                <div>
                  {mode === 'real' ? (
                    <LineMap points={shown} basemap={basemap} selectedId={sel} onSelect={setSel} />
                  ) : (
                    <GridMap points={shown} selectedId={sel} onSelect={setSel} />
                  )}
                  <Legend />
                  {mode === 'real' && <p className="muted cite">{m.clusterNote}</p>}
                </div>
                <Drawer pt={selected} data={data} onClose={() => setSel(null)} />
              </div>
            )}
          </>
        )}
      </section>
    </>
  )
}
