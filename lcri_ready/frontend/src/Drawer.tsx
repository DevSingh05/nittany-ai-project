import { content as k } from './content'
import type { Data } from './data'
import { bucketOf, pct } from './lib'
import type { Pt } from './LineMap'
import { Icon } from './ui'

const m = k.map

export function Drawer({ pt, data, onClose }: { pt: Pt | null; data: Data; onClose: () => void }) {
  const p = k.tabs.priority
  const cm = k.tabs.compliance
  if (!pt)
    return (
      <aside className="drawer empty" aria-live="polite">
        <p className="muted">{m.drawerEmpty}</p>
      </aside>
    )
  const { line, score } = pt
  const b = bucketOf(line)
  const findings = data.analysis.report?.findings ?? []
  return (
    <aside className="drawer" aria-live="polite" aria-label={m.drawerHeading}>
      <div className="drawer-top">
        <p className="eyebrow">{m.drawerHeading}</p>
        <button type="button" className="btn ghost" onClick={onClose}>
          {m.drawerClose}
        </button>
      </div>
      <h2 className="sub">{line.address}</h2>
      {line.is_school_or_childcare && (
        <p>
          <span className="chip">{k.hero.childcareBadge}</span>
        </p>
      )}
      <div className={`verdict ${b}`}>
        <Icon name={b} size={26} />
        <div className="verdict-text" style={{ fontSize: '1.2rem' }}>
          {k.status[b]}
        </div>
      </div>
      <dl className="facts">
        <div>
          <dt>{k.hero.utility}</dt>
          <dd>{k.play.materials[line.utility_side]}</dd>
        </div>
        <div>
          <dt>{k.hero.customer}</dt>
          <dd>{k.play.materials[line.customer_side]}</dd>
        </div>
        <div>
          <dt>{m.how}</dt>
          <dd>{line.source ?? m.noHow}</dd>
        </div>
      </dl>
      <p>{line.verified ? k.hero.verifiedYes : k.hero.verifiedNo}.</p>

      <h3 className="sub">{m.modelHeading}</h3>
      {score ? (
        <>
          <p>
            {p.tierNames[score.tier]}. {p.rangeLabel(pct(score.p_lead), pct(score.p_low), pct(score.p_high))}.
          </p>
          {score.top_factors.length > 0 ? (
            <ul className="reasons">
              {score.top_factors.slice(0, 3).map((f) => (
                <li key={f.feature}>{f.note || f.feature}</li>
              ))}
            </ul>
          ) : (
            <p className="muted">{p.noReasons}</p>
          )}
          <p className="muted cite">{score.caveat}</p>
        </>
      ) : (
        <p className="muted">{b === 'unknown' ? m.modelOnly : m.notRanked}</p>
      )}

      <h3 className="sub">{m.rulesHeading}</h3>
      <p className="muted">{m.rulesLede}</p>
      <ul className="rule-mini">
        {findings
          .filter((f) => f.status !== 'not_applicable')
          .map((f) => (
            <li key={f.rule_id}>
              <span className={`vtag ${f.verified ? '' : 'no'}`}>
                <Icon name={f.verified ? 'verified' : 'unverified'} size={13} />
                {f.verified ? cm.verifiedLabel : cm.unverifiedLabel}
              </span>{' '}
              {f.title} <span className="muted">({cm.statusNames[f.status]}, {f.citation})</span>
            </li>
          ))}
      </ul>
    </aside>
  )
}

