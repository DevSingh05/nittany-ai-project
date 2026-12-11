import { content as k } from './content'
import { daysUntil, formatDate } from './lib'
import type { Finding, FindingStatus } from './types'
import { Icon, type IconName } from './ui'

const c = k.tabs.compliance

const iconFor: Record<FindingStatus, IconName> = {
  met: 'met',
  due: 'due',
  overdue: 'overdue',
  not_applicable: 'na',
  needs_info: 'needs',
  unverified_rule: 'unverified',
}

export function relative(iso: string): string {
  const d = daysUntil(iso)
  return d === 0 ? c.today : d > 0 ? c.inDays(d) : c.overdueDays(-d)
}

/** One rule. An unverified rule is dashed and hatched and is labelled in words, so it never reads as done. */
export function FindingCard({ f, as: Tag = 'li' }: { f: Finding; as?: 'li' | 'div' }) {
  const unverified = !f.verified || f.status === 'unverified_rule'
  return (
    <Tag className={`finding ${unverified ? 'unverified' : ''}`}>
      <div>
        <div className="status">
          <Icon name={iconFor[f.status]} />
          <span>{c.statusNames[f.status] ?? f.status}</span>
        </div>
        {f.due_date ? (
          <div className="when">
            <span className="muted">{c.due}</span> {formatDate(f.due_date)}
            <br />
            <span className="muted">{relative(f.due_date)}</span>
          </div>
        ) : (
          <div className="when muted">{c.noDate}</div>
        )}
      </div>
      <div>
        <h3>{f.title}</h3>
        <p>
          <span className={`vtag ${f.verified ? '' : 'no'}`}>
            <Icon name={f.verified ? 'verified' : 'unverified'} size={14} />
            {f.verified ? c.verifiedLabel : c.unverifiedLabel}
          </span>
        </p>
        {!f.verified && <p className="muted">{c.unverifiedHelp}</p>}
        <p>{f.detail}</p>
        <p className="cite">
          {c.citation}: {f.citation}
          {f.source_url && (
            <>
              {' '}
              <a href={f.source_url} target="_blank" rel="noreferrer">
                {c.sourceLink}
              </a>
            </>
          )}
        </p>
        {f.action && (
          <p className="action">
            <strong>{c.action}:</strong> {f.action}
          </p>
        )}
      </div>
    </Tag>
  )
}
