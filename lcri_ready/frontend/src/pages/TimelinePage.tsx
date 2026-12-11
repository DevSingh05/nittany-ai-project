import { content as c } from '../content'
import { FindingCard, relative } from '../FindingCard'
import { useData$ } from '../Layout'
import { daysUntil, formatDate } from '../lib'
import { Icon, Message, Reveal, Scene, Working } from '../ui'

export function TimelinePage() {
  const { analysis } = useData$()
  const t = c.timeline
  const report = analysis.report
  const dated = (report?.findings ?? [])
    .filter((f) => f.due_date)
    .sort((a, b) => (a.due_date! < b.due_date! ? -1 : 1))
  const undated = (report?.findings ?? []).filter((f) => !f.due_date)
  const todayIso = analysis.asOf
  // The today marker goes before the first stop that is still ahead.
  const idx = dated.findIndex((f) => daysUntil(f.due_date!) >= 0)
  const split = idx === -1 ? dated.length : idx

  const marker = (
    <li className="today-stop" aria-label={`${t.today}, ${formatDate(todayIso)}`}>
      <Icon name="tier1" />
      <span>
        <strong>{t.today}</strong> {todayIso && formatDate(todayIso)}
      </span>
    </li>
  )

  return (
    <>
      <div className="wrap page-head split">
        <div>
          <p className="eyebrow">{c.nav.timeline}</p>
          <h1>{c.titles.timeline}</h1>
          <p className="lede">{c.pageIntro.timeline}</p>
          <p className="muted">{t.lede}</p>
        </div>
        <Scene name="timeline" caption={c.captions.timeline} label={c.sceneNames.timeline} />
      </div>

      <section className="wrap section" aria-label={t.roadLabel}>
        {analysis.status === 'working' && <Working label={t.waiting} />}
        {analysis.status === 'error' && <Message kind="error">{analysis.error}</Message>}
        {report && dated.length === 0 && <p>{t.noDated}</p>}
        {report && dated.length > 0 && (
          <>
            <p className="muted">
              {t.asOf} {formatDate(todayIso)}.
            </p>
            <ol className="road">
              {dated.slice(0, split).map((f) => (
                <Reveal as="li" key={f.rule_id} className="stop">
                  <span className="stop-date">{formatDate(f.due_date!)}</span>
                  <FindingCard f={f} as="div" />
                </Reveal>
              ))}
              {marker}
              {dated.slice(split).map((f) => (
                <Reveal as="li" key={f.rule_id} className="stop">
                  <span className="stop-date">
                    {formatDate(f.due_date!)}, {relative(f.due_date!)}
                  </span>
                  <FindingCard f={f} as="div" />
                </Reveal>
              ))}
            </ol>
          </>
        )}
        {undated.length > 0 && (
          <>
            <h2 className="sub">{t.undated}</h2>
            <ul className="findings">
              {undated.map((f) => (
                <FindingCard key={f.rule_id} f={f} />
              ))}
            </ul>
          </>
        )}
        {report && <p className="disclaimer">{report.disclaimer}</p>}
      </section>
    </>
  )
}
