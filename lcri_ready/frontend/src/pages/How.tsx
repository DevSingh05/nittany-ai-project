import { Link } from 'react-router-dom'
import { content as c } from '../content'
import { useData$ } from '../Layout'
import { Reveal, Scene } from '../ui'

export function How() {
  const { analysis } = useData$()
  const h = c.how
  const findings = analysis.report?.findings ?? []
  const v = findings.filter((f) => f.verified).length
  const u = findings.length - v

  return (
    <>
      <div className="wrap page-head">
        <p className="eyebrow">{c.nav.how}</p>
        <h1>{c.titles.how}</h1>
        <p className="lede">{c.pageIntro.how}</p>
      </div>

      <section className="wrap section split" aria-labelledby="q1">
        <Reveal>
          <h2 id="q1" className="q">
            {h.q1}
          </h2>
          <p>{h.a1}</p>
        </Reveal>
        <Reveal delay={0.1}>
          <Scene name="pipe" caption={c.captions.pipe} label={c.sceneNames.pipe} />
        </Reveal>
      </section>

      <section className="wrap section split flip" aria-labelledby="q2">
        <Reveal>
          <h2 id="q2" className="q">
            {h.q2}
          </h2>
          <p>{h.a2}</p>
        </Reveal>
        <Reveal delay={0.1}>
          <Scene name="journey" caption={c.captions.journey} label={c.sceneNames.journey} />
        </Reveal>
      </section>

      <section className="wrap section split" aria-labelledby="q3">
        <Reveal>
          <h2 id="q3" className="q">
            {h.q3}
          </h2>
          <p>{h.a3}</p>
        </Reveal>
        <Reveal delay={0.1}>
          <Scene name="inspect" caption={c.captions.inspect} label={c.sceneNames.inspect} />
        </Reveal>
      </section>

      <section className="wrap section" aria-labelledby="q4">
        <Reveal>
          <h2 id="q4" className="q">
            {h.q4}
          </h2>
          <p>{h.a4}</p>
          {analysis.report && <p className="note">{h.ruleCount(v, u)}</p>}
          <p className="note">{h.notWaterTest}</p>
          <div className="btn-row">
            <Link className="btn" to="/lookup">
              {c.nav.lookup}
            </Link>
            <Link className="btn ghost" to="/system">
              {c.nav.system}
            </Link>
          </div>
        </Reveal>
      </section>
    </>
  )
}
