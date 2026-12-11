import { content as c } from '../content'
import { formatDateTime } from '../lib'
import { useData$ } from '../Layout'
import { Reveal } from '../ui'

export function About() {
  const { loaded, datasets } = useData$()
  const a = c.about
  return (
    <>
      <div className="wrap page-head">
        <p className="eyebrow">{c.nav.about}</p>
        <h1>{c.titles.about}</h1>
        <p className="lede">{a.lede}</p>
      </div>

      <section className="wrap section" aria-labelledby="now-h">
        <Reveal>
          <h2 id="now-h" className="sub">
            {a.nowHeading}
          </h2>
          {loaded ? (
            <dl className="facts wide">
              <div>
                <dt>{a.nowSystem}</dt>
                <dd>{loaded.inventory.system.name}</dd>
              </div>
              <div>
                <dt>{a.nowType}</dt>
                <dd>{a.types[loaded.provenance]}</dd>
              </div>
              <div>
                <dt>{a.nowSource}</dt>
                <dd>{loaded.sourceLabel ?? c.banner.publicNoSource}{loaded.sourceUrl && (<> <a href={loaded.sourceUrl} target="_blank" rel="noreferrer">{c.tabs.compliance.sourceLink}</a></>)}</dd>
              </div>
              <div>
                <dt>{a.nowFetched}</dt>
                <dd>
                  {loaded.fetchedAtFromApi
                    ? formatDateTime(loaded.fetchedAt)
                    : `${c.hero.timeBrowser} ${formatDateTime(loaded.fetchedAt)}`}
                </dd>
              </div>
            </dl>
          ) : (
            <p className="muted">{c.banner.loading}</p>
          )}
        </Reveal>
      </section>

      <section className="wrap section" aria-labelledby="ds-h">
        <Reveal>
          <h2 id="ds-h" className="sub">
            {a.datasetsHeading}
          </h2>
          {datasets.length === 0 ? (
            <p>{a.datasetsNone}</p>
          ) : (
            <ul className="findings">
              {datasets.map((d) => (
                <li key={d.id} className="plain-row">
                  <strong>{d.name}</strong>
                  {d.provenance && <span className="muted"> {a.types[d.provenance]}</span>}
                  {d.description && <p className="muted">{d.description}</p>}
                  {d.rowCount !== null && <p className="muted">{d.rowCount.toLocaleString("en-US")} lines in the source</p>}
                </li>
              ))}
            </ul>
          )}
        </Reveal>
      </section>

      <section className="wrap section three" aria-label={a.realHeading}>
        <Reveal>
          <h2 className="q">{a.realHeading}</h2>
          <p>{a.realBody}</p>
        </Reveal>
        <Reveal delay={0.08}>
          <h2 className="q">{a.privacyHeading}</h2>
          <p>{a.privacyBody}</p>
        </Reveal>
        <Reveal delay={0.16}>
          <h2 className="q">{a.limitsHeading}</h2>
          <p>{a.limitsBody}</p>
        </Reveal>
      </section>
    </>
  )
}
