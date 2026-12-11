import { content as c } from './content'
import { FindingCard, relative } from './FindingCard'
import type { Analysis } from './data'
import { daysUntil, formatDate } from './lib'
import { Icon, Message, Reveal, Working } from './ui'

/** The road to each rule date. Dates, statuses and verified flags all come from the service. */
export function Timeline({ analysis }: { analysis: Analysis }) {
  const t = c.timeline
  const report = analysis.report
  const dated = (report?.findings ?? [])
    .filter((f) => f.due_date)
    .sort((a, b) => (a.due_date! < b.due_date! ? -1 : 1))
  const undated = (report?.findings ?? []).filter((f) => !f.due_date)
  const idx = dated.findIndex((f) => daysUntil(f.due_date!) >= 0)
  const split = idx === -1 ? dated.length : idx
  const todayIso = analysis.asOf

  const marker = (
    <li className="today-stop" aria-label={`${t.today}, ${todayIso && formatDate(todayIso)}`}>
      <Icon name="tier1" />
      <span>
        <strong>{t.today}</strong> {todayIso && formatDate(todayIso)}
      </span>
    </li>
  )

  return (
    <div aria-label={t.roadLabel}>
      <p className="muted">{t.lede}</p>
      {analysis.status === 'working' && <Working label={t.waiting} />}
      {analysis.status === 'error' && <Message kind="error">{analysis.error}</Message>}
      {report && dated.length === 0 && <p>{t.noDated}</p>}
      {report && dated.length > 0 && (
        <ol className="road">
          {dated.slice(0, split).map((f) => (
            <Reveal as="li" key={f.rule_id} className="stop">
              <span className="stop-date">
                {formatDate(f.due_date!)}, {relative(f.due_date!)}
              </span>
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
      )}
      {undated.length > 0 && (
        <>
          <h3 className="sub">{t.undated}</h3>
          <ul className="findings">
            {undated.map((f) => (
              <FindingCard key={f.rule_id} f={f} />
            ))}
          </ul>
        </>
      )}
      {report && <p className="disclaimer">{report.disclaimer}</p>}
    </div>
  )
}
