import { motion, useReducedMotion } from 'framer-motion'
import { useEffect, useId, useMemo, useState } from 'react'
import { getRules, whatIf } from '../api-extra'
import { content as k } from '../content'
import { useData$ } from '../Layout'
import { pct, splitAddress } from '../lib'
import { FindingCard } from '../FindingCard'
import type { Finding, Material, Rule, ServiceLine, SweepPoint, WhatIf } from '../types'
import { Icon, Message, Working } from '../ui'

const p = k.play
const MIN = 1880
const MAX = 2025
const mats: Material[] = ['lead', 'galvanized_requiring_replacement', 'non_lead', 'unknown']

/** The curve of the score across the slider, with the uncertainty band and a dot at the current value. */
function Curve({ sweep, at, what }: { sweep: SweepPoint[]; at: number | null; what: string }) {
  const reduce = useReducedMotion()
  if (sweep.length < 2) return null
  const W = 640
  const H = 220
  const L = 44
  const B = 28
  const xs = sweep.map((s) => s.value)
  const [x0, x1] = [Math.min(...xs), Math.max(...xs)]
  const X = (v: number) => L + ((v - x0) / (x1 - x0 || 1)) * (W - L - 10)
  const Y = (v: number) => 10 + (1 - v) * (H - B - 10)
  const line = sweep.map((s, i) => `${i ? 'L' : 'M'}${X(s.value).toFixed(1)} ${Y(s.p_lead).toFixed(1)}`).join('')
  const band =
    sweep.map((s, i) => `${i ? 'L' : 'M'}${X(s.value).toFixed(1)} ${Y(s.p_high).toFixed(1)}`).join('') +
    [...sweep].reverse().map((s) => `L${X(s.value).toFixed(1)} ${Y(s.p_low).toFixed(1)}`).join('') +
    'Z'
  const cur = at === null ? null : sweep.reduce((a, b) => (Math.abs(b.value - at) < Math.abs(a.value - at) ? b : a))
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="curve" role="img" aria-label={p.curveLabel(what, x0, x1)}>
      {[0, 0.5, 1].map((t) => (
        <g key={t}>
          <path d={`M${L} ${Y(t)}H${W - 10}`} stroke="var(--rule)" strokeWidth="1" />
          <text x={L - 6} y={Y(t) + 4} textAnchor="end" className="map-label">
            {pct(t)}
          </text>
        </g>
      ))}
      {[x0, Math.round((x0 + x1) / 2), x1].map((v) => (
        <text key={v} x={X(v)} y={H - 8} textAnchor="middle" className="map-label">
          {v}
        </text>
      ))}
      <path d={band} fill="rgba(168,67,10,0.12)" stroke="var(--accent)" strokeWidth="1" strokeDasharray="3 3" />
      <motion.path
        d={line}
        fill="none"
        stroke="var(--ink)"
        strokeWidth="1.25"
        initial={reduce ? false : { pathLength: 0 }}
        animate={{ pathLength: 1 }}
        transition={{ duration: 0.9 }}
      />
      {cur && (
        <g>
          <path d={`M${X(cur.value)} 10V${H - B}`} stroke="var(--accent)" strokeWidth="1" />
          <circle cx={X(cur.value)} cy={Y(cur.p_lead)} r="5" fill="var(--paper)" stroke="var(--accent)" strokeWidth="1.5" />
        </g>
      )}
    </svg>
  )
}

function WhyPanel({ f, rules }: { f: Finding; rules: Rule[] | null | 'error' }) {
  const rule = Array.isArray(rules) ? rules.find((r) => r.rule_id === f.rule_id) : undefined
  const inputs = f.inputs ? Object.entries(f.inputs) : []
  return (
    <div className="why" role="region" aria-label={p.why}>
      <h3 className="sub">{p.why}</h3>
      <FindingCard f={f} as="div" />
      <h4>{p.inputsHeading}</h4>
      {inputs.length ? (
        <dl className="facts wide">
          {inputs.map(([key, v]) => (
            <div key={key}>
              <dt>{key.replace(/_/g, ' ')}</dt>
              <dd>{typeof v === 'object' ? JSON.stringify(v) : String(v)}</dd>
            </div>
          ))}
        </dl>
      ) : (
        <p className="muted">{p.noInputs}</p>
      )}
      <h4>{p.ruleText}</h4>
      {rules === 'error' && <p className="muted">{p.rulesMissing}</p>}
      {rules && rules !== 'error' && (rule?.text ? <p className="quote">{rule.text}</p> : <p className="muted">{p.noRuleText}</p>)}
    </div>
  )
}

export function Playground() {
  const { loaded, analysis } = useData$()
  const [id, setId] = useState<string>('')
  const [draft, setDraft] = useState<ServiceLine | null>(null)
  const [sweepKey, setSweepKey] = useState<'install_year' | 'year_built'>('install_year')
  const [res, setRes] = useState<WhatIf | null>(null)
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)
  const [rules, setRules] = useState<Rule[] | null | 'error'>(null)
  const [why, setWhy] = useState<string | null>(null)
  const uid = useId()

  // Start with the first unknown line, since those are the ones the model ranks.
  const options = useMemo(() => {
    const lines = loaded?.inventory.lines ?? []
    const unk = lines.filter((l) => l.utility_side === 'unknown' || l.customer_side === 'unknown')
    return [...unk, ...lines.filter((l) => !unk.includes(l))].slice(0, 300)
  }, [loaded])

  useEffect(() => {
    if (options.length && !options.some((l) => l.line_id === id)) {
      setId(options[0].line_id)
      setDraft({ ...options[0] })
    }
  }, [options, id])

  useEffect(() => {
    getRules()
      .then(setRules)
      .catch(() => setRules('error'))
  }, [])

  useEffect(() => {
    if (!loaded || !draft) return
    let live = true
    setBusy(true)
    const t = setTimeout(() => {
      whatIf({ line: draft, street: splitAddress(draft.address).street }, sweepKey)
        .then((r) => {
          if (live) {
            setRes(r)
            setErr('')
          }
        })
        .catch((e: unknown) => {
          if (live) {
            setRes(null)
            setErr(e instanceof Error ? e.message : p.unavailable)
          }
        })
        .finally(() => live && setBusy(false))
    }, 220)
    return () => {
      live = false
      clearTimeout(t)
    }
  }, [loaded, draft, sweepKey])

  const set = (patch: Partial<ServiceLine>) => setDraft((d) => (d ? { ...d, ...patch } : d))
  const findings = analysis.report?.findings ?? []
  const open = findings.find((f) => f.rule_id === why) ?? null
  const known = draft && draft.utility_side !== 'unknown' && draft.customer_side !== 'unknown'

  function year(key: 'install_year' | 'year_built', label: string) {
    if (!draft) return null
    const v = draft[key]
    const fid = `${uid}-${key}`
    return (
      <div className="ctl">
        <label htmlFor={fid}>
          {label}: <strong>{v ?? p.blank}</strong>
        </label>
        <input
          id={fid}
          type="range"
          min={MIN}
          max={MAX}
          value={v ?? 1950}
          onChange={(e) => {
            set({ [key]: Number(e.target.value) })
            setSweepKey(key)
          }}
        />
        {v !== null && v !== undefined && (
          <button type="button" className="linkish" onClick={() => set({ [key]: null })}>
            {p.setBlank}
          </button>
        )}
      </div>
    )
  }

  function material(key: 'utility_side' | 'customer_side', label: string) {
    if (!draft) return null
    const fid = `${uid}-${key}`
    return (
      <div className="ctl">
        <label htmlFor={fid}>{label}</label>
        <select id={fid} value={draft[key]} onChange={(e) => set({ [key]: e.target.value as Material })}>
          {mats.map((mt) => (
            <option key={mt} value={mt}>
              {p.materials[mt]}
            </option>
          ))}
        </select>
      </div>
    )
  }

  const sc = res?.score
  return (
    <>
      <div className="wrap page-head">
        <p className="eyebrow">{k.nav.playground}</p>
        <h1>{k.titles.playground}</h1>
        <p className="lede">{p.lede}</p>
        <p className="note">{p.stripNote}</p>
      </div>

      <section className="wrap" aria-label={p.controls}>
        {!loaded && <Message>{p.needsData}</Message>}
        {loaded && draft && (
          <div className="play-grid">
            <div className="play-controls">
              <h2 className="sub">{p.controls}</h2>
              <div className="ctl">
                <label htmlFor={`${uid}-line`}>{p.startFrom}</label>
                <select
                  id={`${uid}-line`}
                  value={id}
                  onChange={(e) => {
                    const l = options.find((o) => o.line_id === e.target.value)
                    if (l) {
                      setId(l.line_id)
                      setDraft({ ...l })
                    }
                  }}
                >
                  {options.map((l) => (
                    <option key={l.line_id} value={l.line_id}>
                      {l.address}
                    </option>
                  ))}
                </select>
              </div>
              {year('install_year', p.installYear)}
              {year('year_built', p.yearBuilt)}
              {material('utility_side', p.utility)}
              {material('customer_side', p.customer)}
              <div className="ctl check">
                <input
                  id={`${uid}-ver`}
                  type="checkbox"
                  checked={draft.verified}
                  onChange={(e) => set({ verified: e.target.checked })}
                />
                <label htmlFor={`${uid}-ver`}>{p.verified}</label>
              </div>
            </div>

            <div className="play-result" aria-live="polite">
              <h2 className="sub">{p.resultHeading}</h2>
              {busy && !sc && <Working label={p.working} />}
              {err && <Message kind="error">{err}</Message>}
              {known && <p className="muted">{p.noKnown}</p>}
              {sc && (
                <>
                  <div className="bignums">
                    <div className="bignum hot">
                      <div className="n">{pct(sc.p_lead)}</div>
                      <div className="l">{p.estimate}, percent</div>
                    </div>
                    <div className="bignum">
                      <div className="n small">
                        {pct(sc.p_low)} to {pct(sc.p_high)}
                      </div>
                      <div className="l">{p.range}, percent</div>
                    </div>
                    <div className="bignum">
                      <div className="n small">{k.tabs.priority.tierNames[sc.tier]}</div>
                      <div className="l">{p.tier}</div>
                    </div>
                  </div>
                  <h3 className="sub">{p.reasonsHeading}</h3>
                  {sc.top_factors.length ? (
                    <ul className="reasons">
                      {sc.top_factors.map((f) => (
                        <li key={f.feature}>
                          {f.note || f.feature}
                          <span className="muted"> ({f.contribution >= 0 ? '+' : ''}{(f.contribution * 100).toFixed(0)} points)</span>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="muted">{p.reasonsNone}</p>
                  )}
                  <p className="muted cite">{sc.caveat}</p>
                </>
              )}
            </div>
          </div>
        )}

        {res && res.sweep.length > 1 && (
          <div className="curve-box">
            <h2 className="sub">{p.curveHeading}</h2>
            <p className="muted">{p.curveHelp}</p>
            <fieldset className="sweep-pick">
              <legend>{p.sweepOn}</legend>
              {(['install_year', 'year_built'] as const).map((key) => (
                <label key={key}>
                  <input type="radio" name={`${uid}-sw`} checked={sweepKey === key} onChange={() => setSweepKey(key)} />{' '}
                  {key === 'install_year' ? p.installYear : p.yearBuilt}
                </label>
              ))}
            </fieldset>
            <Curve
              sweep={res.sweep}
              at={draft ? (draft[sweepKey] ?? null) : null}
              what={sweepKey === 'install_year' ? p.installYear : p.yearBuilt}
            />
          </div>
        )}
      </section>

      <section className="wrap section" aria-labelledby="why-h">
        <h2 id="why-h" className="sub">
          {p.findingsHeading}
        </h2>
        <p className="muted">{p.findingsLede}</p>
        <ul className="why-list">
          {findings.map((f) => (
            <li key={f.rule_id}>
              <button type="button" className="why-btn" aria-expanded={why === f.rule_id} onClick={() => setWhy(why === f.rule_id ? null : f.rule_id)}>
                <Icon name={f.verified ? 'verified' : 'unverified'} size={16} /> {f.title}
              </button>
            </li>
          ))}
        </ul>
        {open && <WhyPanel f={open} rules={rules} />}
      </section>
    </>
  )
}
