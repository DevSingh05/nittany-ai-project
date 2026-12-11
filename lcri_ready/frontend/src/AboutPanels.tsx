import { useEffect, useId, useState } from 'react'
import { request } from './api'
import { getFairness, getTemplateColumns, type FairAxis, type Fairness as FairnessData } from './api-extra'
import { content as k } from './content'
import { Message, Working } from './ui'

const pct = (v: number | null) => (typeof v === 'number' ? `${(v * 100).toFixed(1)} percent` : 'n/a')
const ci = (c: [number, number] | null) => (c ? `${(c[0] * 100).toFixed(1)} to ${(c[1] * 100).toFixed(1)}` : '')

interface HostFact {
  host: string
  used_for: string
  sent: string[]
}

/** Feasibility. The sources, the cache time, the upload limit and the template columns are read from the service. */
export function Feasibility() {
  const f = k.feasibility
  const [cols, setCols] = useState<string[] | null>(null)
  const [hosts, setHosts] = useState<HostFact[] | null>(null)
  const [hours, setHours] = useState<number | null>(null)
  const [limit, setLimit] = useState('')
  const [failed, setFailed] = useState('')
  useEffect(() => {
    getTemplateColumns().then(setCols).catch(() => setFailed(f.templateFail))
    // The data practices facts carry the hosts, the cache time and the upload limit, each backed by code.
    request('/data-practices')
      .then((r) => r.json())
      .then((b: { facts?: Record<string, unknown>[] }) => {
        const facts = Array.isArray(b.facts) ? b.facts : []
        const ext = facts.find((x) => x.id === 'external_calls')
        setHosts(Array.isArray(ext?.hosts) ? (ext.hosts as HostFact[]) : [])
        const cache = facts.find((x) => x.id === 'disk_cache')
        setHours(typeof cache?.ttl_hours === 'number' ? cache.ttl_hours : null)
        const up = facts.find((x) => x.id === 'uploads_not_stored')
        setLimit(typeof up?.limit === 'string' ? up.limit : '')
      })
      .catch(() => setFailed(f.practicesFail))
  }, [f.templateFail, f.practicesFail])

  const list = (items: string[]) => (
    <ul>
      {items.map((t) => (
        <li key={t}>{t}</li>
      ))}
    </ul>
  )
  return (
    <section className="wrap section" id="feasibility" aria-labelledby="feas-h">
      <h2 id="feas-h" className="sub">
        {f.heading}
      </h2>
      <p className="muted">{f.lede}</p>
      {failed && <Message kind="error">{failed}</Message>}

      <h3 className="q">{f.costHeading}</h3>
      {list(f.costFacts)}
      {limit && <p>{f.memoryLine(limit)}</p>}

      <h3 className="q">{f.sourcesHeading}</h3>
      {hours !== null && <p>{f.sourcesLine(hours)}</p>}
      <p className="muted">{f.cadenceNote}</p>
      {hosts && hosts.length > 0 && (
        <div className="table-scroll" tabIndex={0} role="region" aria-label={f.sourcesHeading}>
          <table>
            <caption className="sr-only">{f.sourcesHeading}</caption>
            <thead>
              <tr>
                <th scope="col">{f.hostLabel}</th>
                <th scope="col">{f.usedFor}</th>
                <th scope="col">{f.sentLabel}</th>
              </tr>
            </thead>
            <tbody>
              {hosts.map((h) => (
                <tr key={h.host + h.used_for}>
                  <th scope="row">{h.host}</th>
                  <td>{h.used_for}</td>
                  <td>{h.sent.join('. ')}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <h3 className="q">{f.needsHeading}</h3>
      <p>{f.needsLead}</p>
      {cols && (
        <p>
          <code>{cols.join(', ')}</code>
        </p>
      )}
      <p>
        <a href="/api/lcri/template.csv" download>
          {f.templateLink}
        </a>
      </p>
      {list(f.needsFacts)}

      <h3 className="q">{f.dataHeading}</h3>
      {list(f.dataFacts)}

      <h3 className="q">{f.rolloutHeading}</h3>
      <ol>
        {f.rollout.map((t) => (
          <li key={t}>{t}</li>
        ))}
      </ol>
    </section>
  )
}

function AxisTable({ axis }: { axis: FairAxis }) {
  const e = k.ethics
  return (
    <div className="table-scroll" tabIndex={0} role="region" aria-label={e.axisCaption(axis.axis)}>
      <table>
        <caption>{e.axisCaption(axis.axis)}</caption>
        <thead>
          <tr>
            <th scope="col">{e.colBand}</th>
            <th scope="col">{e.colLines}</th>
            <th scope="col">{e.colUnknown}</th>
            <th scope="col">{e.colTop}</th>
            <th scope="col">{e.colLead}</th>
          </tr>
        </thead>
        <tbody>
          {axis.bands.map((b) => (
            <tr key={b.band}>
              <th scope="row">{b.band}</th>
              <td>{b.n_lines.toLocaleString('en-US')}</td>
              <td>
                {pct(b.unknown_share)}
                <br />
                <span className="muted cite">{ci(b.unknown_share_ci)}</span>
              </td>
              <td>
                {pct(b.top_tier_share_of_unknown)}
                <br />
                <span className="muted cite">{ci(b.top_tier_share_ci)}</span>
              </td>
              <td>{pct(b.recorded_lead_share_of_known)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

/** Ethics and fairness. The area check is computed by the service from the Norfolk rows. */
export function Ethics() {
  const e = k.ethics
  const [d, setD] = useState<FairnessData | null>(null)
  const [failed, setFailed] = useState('')
  useEffect(() => {
    getFairness()
      .then(setD)
      .catch((x: unknown) => setFailed(x instanceof Error ? x.message : e.unavailable))
  }, [e.unavailable])
  return (
    <section className="wrap section" id="ethics" aria-labelledby="eth-h">
      <h2 id="eth-h" className="sub">
        {e.heading}
      </h2>
      <p className="muted">{e.lede}</p>
      {!d && !failed && <Working label={e.working} />}
      {failed && (
        <Message kind="error">
          {e.unavailable} {failed}
        </Message>
      )}
      {d && (
        <>
          <div className="note">
            <strong>{e.notTestedHeading}</strong>
            <p>{d.demographic.reason}</p>
          </div>
          <h3 className="q">{e.areaHeading}</h3>
          <p className="muted">{d.method}</p>
          <p className="muted">{d.flag_rule}</p>
          {d.axes.map((a) => (
            <AxisTable key={a.axis} axis={a} />
          ))}
          <h4 className="mini-h">{e.flaggedHeading}</h4>
          {d.flagged.length === 0 ? (
            <p>{e.flaggedNone}</p>
          ) : (
            <>
              <p>{e.flaggedLead}</p>
              <ul>
                {d.flagged.map((x) => (
                  <li key={x}>{x.replace(/_/g, ' ')}</li>
                ))}
              </ul>
            </>
          )}
          <p className="muted">{d.reading}</p>
          <p className="muted">{e.noteLimits}</p>
          <p className="muted cite">
            {d.dataset_title}, as of {d.as_of}.{' '}
            <a href={d.source_url} target="_blank" rel="noreferrer">
              {k.tabs.compliance.sourceLink}
            </a>
          </p>
          <h3 className="q">{e.misuseHeading}</h3>
          <ul>
            {d.misuse.map((m) => (
              <li key={m}>{m}</li>
            ))}
          </ul>
        </>
      )}
    </section>
  )
}

/** Feedback plan with a draft form that only builds an email or an issue link. Nothing is sent to this service. */
export function FeedbackPlan() {
  const f = k.feedback
  const id = useId()
  const [role, setRole] = useState('utility')
  const [text, setText] = useState('')
  const body = `${f.roleLabel}: ${f.roles[role]}\n\n${text}`
  const mail = `mailto:?subject=${encodeURIComponent(f.subject)}&body=${encodeURIComponent(body)}`
  const issue = `${f.issueUrl}?title=${encodeURIComponent(f.subject)}&body=${encodeURIComponent(body)}`
  const list = (items: string[]) => (
    <ul>
      {items.map((t) => (
        <li key={t}>{t}</li>
      ))}
    </ul>
  )
  return (
    <section className="wrap section" id="feedback" aria-labelledby="fb-h">
      <h2 id="fb-h" className="sub">
        {f.heading}
      </h2>
      <p className="muted">{f.lede}</p>
      <p className="note">{f.status}</p>
      <h3 className="q">{f.planHeading}</h3>
      <div className="three">
        <div>
          <h4 className="mini-h">{f.utilityHeading}</h4>
          {list(f.utilityPlan)}
        </div>
        <div>
          <h4 className="mini-h">{f.householdHeading}</h4>
          {list(f.householdPlan)}
        </div>
      </div>
      <h3 className="q">{f.formHeading}</h3>
      <p className="muted">{f.formHelp}</p>
      <div className="ctl">
        <label htmlFor={`${id}-role`}>{f.roleLabel}</label>
        <select id={`${id}-role`} value={role} onChange={(e) => setRole(e.target.value)}>
          {Object.entries(f.roles).map(([key, label]) => (
            <option key={key} value={key}>
              {label}
            </option>
          ))}
        </select>
      </div>
      <label htmlFor={`${id}-text`}>{f.textLabel}</label>
      <textarea id={`${id}-text`} className="letter" value={text} onChange={(e) => setText(e.target.value)} />
      <div className="btn-row" style={{ marginTop: '1rem' }}>
        <a className="btn" href={mail}>
          {f.mail}
        </a>
        <a className="btn ghost" href={issue} target="_blank" rel="noreferrer">
          {f.issue}
        </a>
      </div>
    </section>
  )
}
