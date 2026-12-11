import { Link } from 'react-router-dom'
import { content as c } from '../content'
import { useData$ } from '../Layout'
import { CountUp, Reveal, Scene } from '../ui'

export function Story() {
  const { analysis } = useData$()
  const s = c.story
  const report = analysis.report
  const tier1 = analysis.scores.filter((x) => x.tier === 'tier_1_inspect_first').length

  return (
    <>
      <section className="wrap story-hero" aria-labelledby="story-h">
        <div>
          <p className="eyebrow">{s.kicker}</p>
          <h1 id="story-h">{s.title}</h1>
          <p className="lede">{s.lede}</p>
          <div className="btn-row">
            <Link className="btn" to="/lookup">
              {s.ctaLookup}
            </Link>
            <Link className="btn ghost" to="/system">
              {s.ctaSystem}
            </Link>
          </div>
        </div>
        <Scene name="street" caption={c.captions.street} label={c.sceneNames.street} className="big" />
      </section>

      <section className="wrap section" aria-labelledby="live-h">
        <Reveal>
          <h2 id="live-h" className="sub">
            {s.liveHeading}
          </h2>
          <p className="muted">{s.liveLede}</p>
          {report ? (
            <div className="bignums">
              <div className="bignum">
                <div className="n">
                  <CountUp value={report.counts.total ?? 0} />
                </div>
                <div className="l">{s.liveLines}</div>
              </div>
              <div className="bignum hot">
                <div className="n">
                  <CountUp value={report.percent_unknown} digits={1} />
                </div>
                <div className="l">{s.liveUnknown}</div>
              </div>
              <div className="bignum">
                <div className="n">
                  <CountUp value={tier1} />
                </div>
                <div className="l">{s.liveFirst}</div>
              </div>
            </div>
          ) : (
            <p className="muted" role="status">
              {analysis.status === 'error' ? analysis.error : c.banner.loading}
            </p>
          )}
        </Reveal>
      </section>

      <section className="wrap section split" aria-labelledby="journey-h">
        <Reveal>
          <h2 id="journey-h">{s.journeyHeading}</h2>
          <p>{s.journeyBody}</p>
        </Reveal>
        <Reveal delay={0.1}>
          <Scene name="journey" caption={c.captions.journey} label={c.sceneNames.journey} />
        </Reveal>
      </section>

      <section className="wrap section split flip" aria-labelledby="pipe-h">
        <Reveal>
          <h2 id="pipe-h">{s.pipeHeading}</h2>
          <p>{s.pipeBody}</p>
          <p>
            <Link to="/how-it-works">{c.nav.how}</Link>
          </p>
        </Reveal>
        <Reveal delay={0.1}>
          <Scene name="pipe" caption={c.captions.pipe} label={c.sceneNames.pipe} />
        </Reveal>
      </section>

      <section className="wrap section split" aria-labelledby="inspect-h">
        <Reveal>
          <h2 id="inspect-h">{s.inspectHeading}</h2>
          <p>{s.inspectBody}</p>
        </Reveal>
        <Reveal delay={0.1}>
          <Scene name="inspect" caption={c.captions.inspect} label={c.sceneNames.inspect} />
        </Reveal>
      </section>

      <section className="wrap section" aria-labelledby="two-h">
        <h2 id="two-h" className="sub">
          {s.twoHeading}
        </h2>
        <div className="two paths">
          <Reveal>
            <Link to="/lookup" className="path">
              <h3>{s.forParents}</h3>
              <p>{s.forParentsBody}</p>
              <span className="arrow">{c.nav.lookup}</span>
            </Link>
          </Reveal>
          <Reveal delay={0.1}>
            <Link to="/system" className="path">
              <h3>{s.forSystems}</h3>
              <p>{s.forSystemsBody}</p>
              <span className="arrow">{c.nav.system}</span>
            </Link>
          </Reveal>
        </div>
      </section>
    </>
  )
}
