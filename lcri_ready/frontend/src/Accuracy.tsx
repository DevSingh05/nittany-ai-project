import { useEffect, useState, type ReactNode } from 'react'
import { getEvaluation } from './api-extra'
import { content as k } from './content'
import { Message, Working } from './ui'

const a = k.accuracy

const label = (key: string) => key.replace(/_/g, ' ')
const isLimit = (key: string) => /limit|caveat|statement|honest/i.test(key)
const isBase = (key: string) => /baseline/i.test(key)
const isMetric = (key: string) => /metric|result|auc|accuracy|ci|interval|score/i.test(key)

function fmt(n: number) {
  return Number.isInteger(n) ? n.toLocaleString('en-US') : n.toFixed(3)
}

/** Shows any JSON value as plain text and lists, exactly as the service wrote it. */
function Tree({ v }: { v: unknown }): ReactNode {
  if (v === null || v === undefined) return null
  if (typeof v === 'string') return <p>{v}</p>
  if (typeof v === 'number') return <p>{fmt(v)}</p>
  if (typeof v === 'boolean') return <p>{v ? 'yes' : 'no'}</p>
  if (Array.isArray(v)) {
    if (v.every((x) => typeof x !== 'object')) {
      return (
        <ul>
          {v.map((x, i) => (
            <li key={i}>{typeof x === 'number' ? fmt(x) : String(x)}</li>
          ))}
        </ul>
      )
    }
    return (
      <div className="acc-list">
        {v.map((x, i) => (
          <div key={i} className="acc-item">
            <Tree v={x} />
          </div>
        ))}
      </div>
    )
  }
  return (
    <dl className="facts wide">
      {Object.entries(v as Record<string, unknown>).map(([key, val]) => (
        <div key={key}>
          <dt>{label(key)}</dt>
          <dd>
            <Tree v={val} />
          </dd>
        </div>
      ))}
    </dl>
  )
}

/** The accuracy report for the ranking, read from the service, with its baselines and stated limits. */
export function Accuracy() {
  const [data, setData] = useState<Record<string, unknown> | null>(null)
  const [failed, setFailed] = useState('')
  useEffect(() => {
    getEvaluation()
      .then(setData)
      .catch((e: unknown) => setFailed(e instanceof Error ? e.message : a.unavailable))
  }, [])
  const entries = data ? Object.entries(data) : []
  const limits = entries.filter(([key]) => isLimit(key))
  const bases = entries.filter(([key]) => isBase(key))
  const metrics = entries.filter(([key]) => isMetric(key) && !isLimit(key) && !isBase(key))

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
          {limits.length > 0 && (
            <div className="note">
              <strong>{a.limits}</strong>
              {limits.map(([key, v]) => (
                <Tree key={key} v={v} />
              ))}
            </div>
          )}
          {bases.length > 0 && (
            <>
              <h3 className="mini-h">{a.baselines}</h3>
              {bases.map(([key, v]) => (
                <Tree key={key} v={v} />
              ))}
            </>
          )}
          {metrics.length > 0 && (
            <>
              <h3 className="mini-h">{a.metrics}</h3>
              {metrics.map(([key, v]) => (
                <Tree key={key} v={v} />
              ))}
            </>
          )}
          <details>
            <summary>{a.show}</summary>
            <Tree v={data} />
          </details>
        </>
      )}
    </section>
  )
}
