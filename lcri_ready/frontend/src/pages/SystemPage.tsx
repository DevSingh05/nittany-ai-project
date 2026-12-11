import { motion, useReducedMotion } from 'framer-motion'
import { useEffect, useMemo, useRef, useState } from 'react'
import { Link } from 'react-router-dom'
import { downloadExport } from '../api'
import { content as k } from '../content'
import { DatasetPicker } from '../DatasetPicker'
import { FindingCard, relative } from '../FindingCard'
import { useData$ } from '../Layout'
import { download, formatDate, pct } from '../lib'
import { Legend, StreetMap } from '../StreetMap'
import type { Data } from '../data'
import type { RiskScore } from '../types'
import { CountUp, Icon, Message, Reveal, Scene, Working } from '../ui'

const t = k.tabs

function Stepper({ step }: { step: number }) {
  return (
    <ol className="stepper" aria-label={t.system.progressLabel}>
      {t.system.steps.map((s, i) => (
        <li
          key={s.key}
          data-state={i < step ? 'done' : i === step ? 'now' : 'todo'}
          aria-current={i === step ? 'step' : undefined}
        >
          <span className="num">{i + 1}</span>
          <span>
            {s.title}
            {i < step && <span className="sr-only"> (done)</span>}
          </span>
          <Icon name="met" size={16} />
        </li>
      ))}
    </ol>
  )
}

function Load({ data }: { data: Data }) {
  const { loaded, busy, error } = data
  const s = t.load
  return (
    <>
      <h2>{t.system.steps[0].title}</h2>
      <p className="lede muted">{s.lede}</p>
      {error && <Message kind="error">{error}</Message>}
      {busy && <Working label={k.banner.loading} />}
      {loaded && (
        <dl className="facts wide">
          <div>
            <dt>{s.system}</dt>
            <dd>{loaded.inventory.system.name}</dd>
          </div>
          <div>
            <dt>{s.lines}</dt>
            <dd>{loaded.inventory.lines.length.toLocaleString('en-US')}</dd>
          </div>
          <div>
            <dt>{s.county}</dt>
            <dd>{loaded.inventory.system.county ?? k.hero.notRecorded}</dd>
          </div>
          <div>
            <dt>{s.population}</dt>
            <dd>{loaded.inventory.system.population_served.toLocaleString('en-US')}</dd>
          </div>
        </dl>
      )}
      <DatasetPicker data={data} />
      {data.datasets.length === 0 && <p className="hint">{s.unavailableDatasets}</p>}
      <p className="hint">
        {s.sampleHelp} <Link to="/upload">{k.nav.upload}</Link>
      </p>
    </>
  )
}

const order = ['lead', 'grr', 'unknown', 'non_lead'] as const

function Inventory({ data }: { data: Data }) {
  const { report } = data.analysis
  const s = t.inventory
  if (!report) return <Pending data={data} />
  const total = report.counts.total || 1
  return (
    <>
      <h2>{t.system.steps[1].title}</h2>
      <p className="lede muted">{s.lede}</p>
      <div className="bignums">
        <div className="bignum">
          <div className="n">
            <CountUp value={report.counts.total ?? 0} />
          </div>
          <div className="l">{t.load.lines}</div>
        </div>
        <div className="bignum hot">
          <div className="n">
            <CountUp value={report.percent_unknown} digits={1} />
          </div>
          <div className="l">{s.unknownHeading}, percent</div>
        </div>
        <div className="bignum">
          <div className="n">
            <CountUp value={report.counts.lead ?? 0} />
          </div>
          <div className="l">{k.status.lead}</div>
        </div>
      </div>
      <p>{s.unknownLead(report.percent_unknown.toFixed(1))}</p>
      <p className="muted">{s.unknownHelp}</p>
      <div className="compbar" role="img" aria-label={s.barLabel}>
        {order.map((key) => (
          <motion.span
            key={key}
            className={`fill-${key}`}
            style={{ width: `${((report.counts[key] ?? 0) / total) * 100}%` }}
            initial={{ scaleX: 0 }}
            animate={{ scaleX: 1 }}
            transition={{ duration: 0.8, ease: [0.2, 0.7, 0.2, 1] }}
          />
        ))}
      </div>
      <div className="table-scroll">
        <table>
          <caption>{s.table}</caption>
          <thead>
            <tr>
              <th scope="col">{s.colMaterial}</th>
              <th scope="col" className="num">
                {s.colCount}
              </th>
              <th scope="col" className="num">
                {s.colShare}
              </th>
            </tr>
          </thead>
          <tbody>
            {order.map((key) => (
              <tr key={key}>
                <th scope="row">
                  <span className={`swatch fill-${key}`} aria-hidden="true" />
                  {k.status[key]}
                </th>
                <td className="num">{(report.counts[key] ?? 0).toLocaleString('en-US')}</td>
                <td className="num">{pct((report.counts[key] ?? 0) / total, 1)}%</td>
              </tr>
            ))}
          </tbody>
          <tfoot>
            <tr>
              <th scope="row">{s.total}</th>
              <td className="num">{report.counts.total.toLocaleString('en-US')}</td>
              <td className="num" />
            </tr>
          </tfoot>
        </table>
      </div>
    </>
  )
}

function Pending({ data }: { data: Data }) {
  const a = data.analysis
  return a.status === 'error' ? <Message kind="error">{a.error}</Message> : <Working label={t.working} />
}

function RangeBar({ s }: { s: RiskScore }) {
  const p = t.priority
  return (
    <div className="range">
      <div className="range-track" aria-hidden="true">
        <span className="range-band" style={{ left: `${s.p_low * 100}%`, width: `${Math.max(s.p_high - s.p_low, 0.01) * 100}%` }} />
        <span className="range-dot" style={{ left: `${s.p_lead * 100}%` }} />
      </div>
      <span className="range-text">{p.rangeLabel(pct(s.p_lead), pct(s.p_low), pct(s.p_high))}</span>
    </div>
  )
}

function Priority({ data }: { data: Data }) {
  const { loaded, analysis } = data
  const [more, setMore] = useState(false)
  const p = t.priority
  const ranked = useMemo(() => {
    const rank = (x: RiskScore) => (x.tier === 'tier_1_inspect_first' ? 0 : x.tier === 'tier_2_inspect_soon' ? 1 : 2)
    return [...analysis.scores].sort((a, b) => rank(a) - rank(b) || b.p_lead - a.p_lead)
  }, [analysis.scores])
  if (!loaded || analysis.status !== 'ready') return <Pending data={data} />
  const byId = new Map(loaded.inventory.lines.map((l) => [l.line_id, l]))
  const list = more ? ranked.slice(0, 40) : ranked.slice(0, 8)
  const tierIcon = (tier: string) => (tier.startsWith('tier_1') ? 'tier1' : tier.startsWith('tier_2') ? 'tier2' : 'tier3')
  return (
    <>
      <h2>{t.system.steps[2].title}</h2>
      <p className="lede muted">{p.lede}</p>
      <h3 className="sub">{p.mapHeading}</h3>
      <p className="muted">{p.mapHelp}</p>
      <StreetMap inventory={loaded.inventory} scores={analysis.scores} />
      <Legend />

      <h3 className="sub" style={{ marginTop: '3rem' }}>
        {p.listHeading}
      </h3>
      <p className="muted">{p.listHelp}</p>
      {ranked.length === 0 ? (
        <p>{p.noScores}</p>
      ) : (
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th scope="col">{p.colRank}</th>
                <th scope="col">{p.colAddress}</th>
                <th scope="col">{p.colTier}</th>
                <th scope="col">{p.colRange}</th>
                <th scope="col">{p.colReasons}</th>
              </tr>
            </thead>
            <tbody>
              {list.map((s, i) => {
                const line = byId.get(s.line_id)
                return (
                  <tr key={s.line_id}>
                    <td className="num">{i + 1}</td>
                    <th scope="row">
                      {line?.address ?? s.line_id}
                      {line?.is_school_or_childcare && <div className="muted">{p.childcareFlag}</div>}
                    </th>
                    <td>
                      <span className="tierbadge">
                        <Icon name={tierIcon(s.tier)} size={16} />
                        {p.tierNames[s.tier] ?? s.tier}
                      </span>
                    </td>
                    <td>
                      <RangeBar s={s} />
                    </td>
                    <td>
                      {s.top_factors.length ? (
                        <ul className="reasons">
                          {s.top_factors.slice(0, 3).map((f) => (
                            <li key={f.feature}>{f.note || f.feature}</li>
                          ))}
                        </ul>
                      ) : (
                        <span className="muted">{p.noReasons}</span>
                      )}
                      <div className="muted cite">{s.caveat}</div>
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}
      {ranked.length > 8 && (
        <p>
          <button type="button" className="btn ghost" onClick={() => setMore((m) => !m)} aria-expanded={more}>
            {more ? p.showFewer : p.showAll}
          </button>
        </p>
      )}
      <p className="note">{p.rangeNote}</p>
    </>
  )
}

function Compliance({ data }: { data: Data }) {
  const { analysis, loaded } = data
  const [err, setErr] = useState('')
  const cm = t.compliance
  const report = analysis.report
  if (!report || !loaded) return <Pending data={data} />

  const open = report.findings
    .filter((f) => f.verified && (f.status === 'overdue' || f.status === 'due' || f.status === 'needs_info') )
    .sort((a, b) => (a.due_date ?? '9999') < (b.due_date ?? '9999') ? -1 : 1)
  const unverified = report.findings.filter((f) => !f.verified || f.status === 'unverified_rule').length
  const tier1 = analysis.scores.filter((x) => x.tier === 'tier_1_inspect_first').length
  const steps: string[] = []
  for (const f of open.slice(0, 3)) {
    steps.push(`${f.title}${f.due_date ? `, due ${formatDate(f.due_date)} (${relative(f.due_date)})` : ''}. ${f.action ?? ''}`.trim())
  }
  if (tier1 > 0) steps.push(cm.monthRankFirst(tier1))
  if ((report.counts.unknown ?? 0) > 0) steps.push(cm.monthUnknown(report.counts.unknown, report.percent_unknown.toFixed(1)))
  if (unverified > 0) steps.push(cm.monthUnverified(unverified))

  async function exp(kind: 'risk' | 'findings') {
    setErr('')
    try {
      const { blob, filename } = await downloadExport(kind, loaded!.inventory, analysis.asOf)
      download(blob, filename)
    } catch (e) {
      setErr(e instanceof Error ? e.message : k.errors.generic)
    }
  }

  return (
    <>
      <h2>{t.system.steps[3].title}</h2>
      <p className="lede muted">{cm.lede}</p>
      <p className="muted">
        {cm.asOf} {formatDate(analysis.asOf)}
      </p>
      <div className="legend-lite">
        <span className="vtag">
          <Icon name="verified" size={14} /> {cm.verifiedLabel}
        </span>{' '}
        <span className="muted">{cm.verifiedHelp}</span>{' '}
        <span className="vtag no">
          <Icon name="unverified" size={14} /> {cm.unverifiedLabel}
        </span>{' '}
        <span className="muted">{cm.unverifiedHelp}</span>
      </div>
      <ul className="findings">
        {report.findings.map((f) => (
          <FindingCard key={f.rule_id} f={f} />
        ))}
      </ul>

      <Reveal className="month">
        <Scene name="inspect" caption={k.captions.inspect} label={k.sceneNames.inspect} />
        <div>
          <h3>{cm.monthHeading}</h3>
          <p className="muted">{cm.monthLede}</p>
          {steps.length ? (
            <ol>
              {steps.map((s, i) => (
                <li key={i}>{s}</li>
              ))}
            </ol>
          ) : (
            <p>{cm.monthNone}</p>
          )}
        </div>
      </Reveal>

      <div className="btn-row" style={{ marginTop: '2rem' }}>
        <button type="button" className="btn ghost" onClick={() => exp('risk')}>
          {cm.exportRisk}
        </button>
        <button type="button" className="btn ghost" onClick={() => exp('findings')}>
          {cm.exportFindings}
        </button>
      </div>
      {err && <Message kind="error">{err}</Message>}
      <p className="disclaimer">
        <strong>{cm.disclaimerHeading}.</strong> {report.disclaimer}
      </p>
    </>
  )
}

export function SystemPage() {
  const data = useData$()
  const [step, setStep] = useState(-1)
  const reduce = useReducedMotion()
  const heading = useRef<HTMLDivElement>(null)
  const [announce, setAnnounce] = useState('')

  useEffect(() => {
    if (step >= 0) {
      setAnnounce(t.system.stepAnnounce(step + 1, t.system.steps[step].title))
      heading.current?.focus({ preventScroll: false })
    } else setAnnounce('')
  }, [step])

  if (step < 0) {
    return (
      <>
        <div className="wrap page-head">
          <p className="eyebrow">{k.nav.system}</p>
          <h1>{k.titles.system}</h1>
          <p className="lede">{k.pageIntro.system}</p>
        </div>
        <section className="wrap">
          <div className="start-card">
            <div>
              <h2>{t.system.start}</h2>
              <p className="muted">{t.system.lede}</p>
              <ol className="plain-steps">
                {t.system.steps.map((s) => (
                  <li key={s.key}>{s.title}</li>
                ))}
              </ol>
              <button type="button" className="btn" onClick={() => setStep(0)}>
                {t.system.start}
              </button>
            </div>
            <Scene name="street" caption={k.captions.street} label={k.sceneNames.street} />
          </div>
        </section>
      </>
    )
  }

  return (
    <div className="wrap page-head" style={{ paddingTop: '2.5rem' }}>
      <p className="eyebrow">{k.titles.system}</p>
      <Stepper step={step} />
      <p className="sr-only" aria-live="polite">
        {announce}
      </p>
      <p className="muted">{t.system.stepOf(step + 1, t.system.steps.length)}</p>
      <motion.div
        key={step}
        ref={heading}
        tabIndex={-1}
        className="step-panel"
        initial={reduce ? false : { opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.4 }}
      >
        {step === 0 && <Load data={data} />}
        {step === 1 && <Inventory data={data} />}
        {step === 2 && <Priority data={data} />}
        {step === 3 && <Compliance data={data} />}
      </motion.div>
      <div className="step-nav">
        <button
          type="button"
          className="btn ghost"
          onClick={() => setStep(step === 0 ? -1 : step - 1)}
        >
          {t.system.back}
        </button>
        {step < t.system.steps.length - 1 ? (
          <button type="button" className="btn" onClick={() => setStep(step + 1)} disabled={!data.loaded}>
            {t.system.next}
          </button>
        ) : (
          <button type="button" className="btn" onClick={() => setStep(0)}>
            {t.system.restart}
          </button>
        )}
      </div>
    </div>
  )
}
