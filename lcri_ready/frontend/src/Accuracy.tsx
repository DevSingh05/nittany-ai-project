import { useEffect, useState } from 'react'
import { getEvaluation, type Evaluation } from './api-extra'
import { content as k } from './content'
import { Message, Working } from './ui'

const a = k.accuracy

const pct = (v: number | null | undefined) => (typeof v === 'number' ? `${(v * 100).toFixed(1)} percent` : 'n/a')
const num = (v: number | null | undefined) => (typeof v === 'number' ? v.toFixed(2) : 'n/a')
const range = (c: [number, number] | null | undefined, f: (v: number) => string) => (c ? `${f(c[0])} to ${f(c[1])}` : '')

type Cell = { value: number | null; ci: [number, number] | null }

/** The accuracy report for the ranking, read from the service. Every number is shown with its interval. */
export function Accuracy() {
  const [data, setData] = useState<Evaluation | null>(null)
  const [failed, setFailed] = useState('')
  useEffect(() => {
    getEvaluation()
      .then(setData)
      .catch((e: unknown) => setFailed(e instanceof Error ? e.message : a.unavailable))
  }, [])

  const cell = (method: string, scope: string, metric: string): Cell => {
    const m = data?.metrics
    const c = data?.ci
    const pick = (t: Record<string, unknown> | undefined): unknown => {
      if (!t) return undefined
      const inModel = (t.model ?? {}) as Record<string, unknown>
      return method in inModel ? inModel[method] : t[method]
    }
    const mm = ((pick(m as never) ?? {}) as Record<string, Record<string, number | null>>)[scope]
    const cc = ((pick(c as never) ?? {}) as Record<string, Record<string, [number, number] | null>>)[scope]
    return { value: mm?.[metric] ?? null, ci: cc?.[metric] ?? null }
  }

  const methods: [string, string][] = [
    ['synthetic_transfer', a.methods.synthetic],
    ['retrained_real', a.methods.retrained],
    ['oldest_first', a.methods.oldest],
    ['random', a.methods.random],
  ]
  const scopes = data
    ? Object.entries(data.splits)
        .filter(([key]) => key.endsWith('_full'))
        .map(([key, s]) => ({ key, ...s }))
    : []

  // A computed plain statement: do the intervals of the shipped model and of oldest first overlap on the full set?
  const sameAsOldest = scopes.map((s) => {
    const m = cell('synthetic_transfer', s.key, 'auc')
    const o = cell('oldest_first', s.key, 'auc')
    return !!(m.ci && o.ci && m.ci[0] <= o.ci[1] && o.ci[0] <= m.ci[1])
  })

  return (
    <section className="wrap section" aria-labelledby="acc-h">
      <h2 id="acc-h" className="sub">
        {a.heading}
      </h2>
      <p className="muted">{a.lede}</p>
      {!data && !failed && <Working label={a.working} />}
      {failed && (
        <Message kind="error">
          {a.unavailable} {failed}
        </Message>
      )}
      {data && (
        <>
          <p>
            {a.summary(data.n_known.toLocaleString('en-US'), data.n_lines.toLocaleString('en-US'))}
          </p>
          {scopes.length > 0 && sameAsOldest.every(Boolean) && <p className="note">{a.sameAsOldest}</p>}
          {scopes.map((s) => (
            <div className="table-scroll" key={s.key} tabIndex={0} role="region" aria-label={a.scopeCaption(s.description, s.n_test.toLocaleString("en-US"), pct(s.prevalence))}>
              <table>
                <caption>
                  {a.scopeCaption(s.description, s.n_test.toLocaleString('en-US'), pct(s.prevalence))}
                </caption>
                <thead>
                  <tr>
                    <th scope="col">{a.col.method}</th>
                    <th scope="col">{a.col.auc}</th>
                    <th scope="col">{a.col.top10}</th>
                    <th scope="col">{a.col.top20}</th>
                  </tr>
                </thead>
                <tbody>
                  {methods.map(([key, label]) => {
                    const cells = [cell(key, s.key, 'auc'), cell(key, s.key, 'precision_top_10'), cell(key, s.key, 'precision_top_20')]
                    if (cells.every((c) => c.value === null)) return null
                    return (
                      <tr key={key}>
                        <th scope="row">{label}</th>
                        {cells.map((c, i) => (
                          <td key={i}>
                            {i === 0 ? num(c.value) : pct(c.value)}
                            <br />
                            <span className="muted cite">{range(c.ci, i === 0 ? num : pct)}</span>
                          </td>
                        ))}
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          ))}
          <p className="muted cite">{a.reading}</p>
          <div className="note">
            <strong>{a.limits}</strong>
            <ul>
              {data.caveats.map((c) => (
                <li key={c}>{c}</li>
              ))}
            </ul>
          </div>
          <p className="muted cite">
            {a.basisLine(data.basis, data.ci_method, data.as_of)} <a href="https://data.norfolk.gov/d/62wx-9fci" target="_blank" rel="noreferrer">{a.source}</a>
          </p>
        </>
      )}
    </section>
  )
}
