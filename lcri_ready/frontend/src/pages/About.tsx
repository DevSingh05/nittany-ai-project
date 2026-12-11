import { Link } from 'react-router-dom'
import { content as c } from '../content'
import { useData$ } from '../Layout'
import { formatDateTime } from '../lib'
import { Timeline } from '../Timeline'
import { Ethics, Feasibility, FeedbackPlan } from '../AboutPanels'
import { Reveal, Scene } from '../ui'

export function About() {
  const { loaded, datasets, analysis } = useData$()
  const a = c.about
  const h = c.how
  const findings = analysis.report?.findings ?? []
  const v = findings.filter((f) => f.verified).length
  const u = findings.length - v

  return (
    <>
      <div className="wrap page-head">
        <p className="eyebrow">{c.nav.about}</p>
        <h1>{c.titles.about}</h1>
        <p className="lede">{a.lede}</p>
        <nav aria-label="On this page" className="toc">
          <a href="#how">{c.nav.how}</a>
          <a href="#dates">{c.nav.timeline}</a>
          <a href="#sources">{a.nowHeading}</a>
          <a href="#feasibility">{c.feasibility.heading}</a>
          <a href="#ethics">{c.ethics.heading}</a>
          <a href="#feedback">{c.feedback.heading}</a>
          <Link to="/terms">{c.footerNav.terms}</Link>
          <Link to="/privacy">{c.footerNav.privacy}</Link>
        </nav>
      </div>

      <section className="wrap section" id="how" aria-labelledby="how-h">
        <h2 id="how-h" className="sub">
          {c.nav.how}
        </h2>
        <div className="qa">
          <Reveal>
            <h3 className="q">{h.q1}</h3>
            <p>{h.a1}</p>
          </Reveal>
          <Reveal delay={0.05}>
            <h3 className="q">{h.q2}</h3>
            <p>{h.a2}</p>
          </Reveal>
          <Reveal delay={0.1}>
            <h3 className="q">{h.q3}</h3>
            <p>{h.a3}</p>
          </Reveal>
          <Reveal delay={0.15}>
            <h3 className="q">{h.q4}</h3>
            <p>{h.a4}</p>
            {analysis.report && <p className="note">{h.ruleCount(v, u)}</p>}
            <p className="note">{h.notWaterTest}</p>
          </Reveal>
        </div>
        <Scene name="inspect" caption={c.captions.inspect} label={c.sceneNames.inspect} />
      </section>

      <section className="wrap section" id="dates" aria-labelledby="dates-h">
        <h2 id="dates-h" className="sub">
          {c.titles.timeline}
        </h2>
        <p className="muted">{c.pageIntro.timeline}</p>
        <Timeline analysis={analysis} />
      </section>

      <section className="wrap section" id="sources" aria-labelledby="now-h">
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
                <dd>
                  {loaded.sourceLabel ?? c.banner.publicNoSource}
                  {loaded.sourceUrl && (
                    <>
                      {' '}
                      <a href={loaded.sourceUrl} target="_blank" rel="noreferrer">
                        {c.tabs.compliance.sourceLink}
                      </a>
                    </>
                  )}
                </dd>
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

        <Reveal>
          <h3 className="q">{a.datasetsHeading}</h3>
          {datasets.length === 0 ? (
            <p>{a.datasetsNone}</p>
          ) : (
            <ul className="findings">
              {datasets.map((d) => (
                <li key={d.id} className="plain-row">
                  <strong>{d.name}</strong>
                  {d.provenance && <span className="muted"> {a.types[d.provenance]}</span>}
                  {d.description && <p className="muted">{d.description}</p>}
                  {d.rowCount !== null && (
                    <p className="muted">
                      {d.rowCount.toLocaleString('en-US')} {a.linesInSource}
                    </p>
                  )}
                  {d.sourceUrl && (
                    <p>
                      <a href={d.sourceUrl} target="_blank" rel="noreferrer">
                        {c.tabs.compliance.sourceLink}
                      </a>
                    </p>
                  )}
                </li>
              ))}
            </ul>
          )}
        </Reveal>

        <div className="three">
          <Reveal>
            <h3 className="q">{a.realHeading}</h3>
            <p>{a.realBody}</p>
          </Reveal>
          <Reveal delay={0.08}>
            <h3 className="q">{a.privacyHeading}</h3>
            <p>{a.privacyBody}</p>
          </Reveal>
          <Reveal delay={0.16}>
            <h3 className="q">{a.limitsHeading}</h3>
            <p>{a.limitsBody}</p>
          </Reveal>
        </div>
      </section>
      <Feasibility />
      <Ethics />
      <FeedbackPlan />
    </>
  )
}
