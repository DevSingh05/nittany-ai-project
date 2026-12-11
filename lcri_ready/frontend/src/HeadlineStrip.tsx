import { content as k } from './content'
import type { Data } from './data'
import { CountUp, Message, Working } from './ui'

const s = k.headlineStrip

/** Figures straight from the headline endpoint. Each carries its source, date and what it does not mean. */
export function HeadlineStrip({ data }: { data: Data }) {
  const { headline } = data
  return (
    <section className="wrap section" aria-labelledby="fig-h">
      <h2 id="fig-h" className="sub">
        {s.heading}
      </h2>
      <p className="muted">{s.lede}</p>
      {headline.status === 'working' && <Working label={s.waiting} />}
      {headline.status === 'error' && <Message kind="error">{headline.error ?? s.error}</Message>}
      <div className="figures">
        {headline.figures.map((f) => (
          <article key={f.id} className="figure">
            <div className="n">
              <CountUp value={f.value} digits={Number.isInteger(f.value) ? 0 : 1} />
            </div>
            <p className="unit">{f.unit}</p>
            <p>{f.label}</p>
            <p className="muted cite">
              {f.kind === 'computed_live' ? s.computed : s.published}. {s.asOf} {f.as_of}.
            </p>
            <details>
              <summary>{s.caveat}</summary>
              <p>{f.caveat}</p>
            </details>
            <p className="cite">
              <a href={f.source_url} target="_blank" rel="noreferrer">
                {s.source}: {f.source}
              </a>
            </p>
          </article>
        ))}
      </div>
    </section>
  )
}
