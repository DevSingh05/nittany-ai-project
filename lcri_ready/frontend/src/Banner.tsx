import { content as c } from './content'
import { formatDateTime } from './lib'
import type { Loaded } from './types'
import { Icon } from './ui'

/** Always visible. Says what kind of data is on screen and what that data can and cannot show. */
export function Banner({ loaded, busy }: { loaded: Loaded | null; busy: boolean }) {
  if (!loaded) {
    return (
      <aside className="banner" aria-label="Data provenance">
        <div className="wrap">
          <Icon name="info" size={18} />
          <p role="status">{busy ? c.banner.loading : c.errors.needsData}</p>
        </div>
      </aside>
    )
  }
  const kind = loaded.provenance
  return (
    <aside className={`banner ${kind}`} aria-label="Data provenance">
      <div className="wrap">
        <Icon name={kind === 'synthetic' ? 'alert' : 'info'} size={18} />
        <div>
          {kind === 'synthetic' && (
            <p>
              <strong>{c.banner.synthetic}</strong>
            </p>
          )}
          {kind === 'public_record' && (
            <p>
              <strong>{c.banner.publicLead}</strong> Source: {loaded.sourceLabel ?? c.banner.publicNoSource}. Fetched:{' '}
              {loaded.fetchedAtFromApi ? formatDateTime(loaded.fetchedAt) : c.banner.publicNoTime}.{' '}
              {c.banner.publicTail}
            </p>
          )}
          {kind === 'system_supplied' && (
            <p>
              <strong>{c.banner.supplied}</strong>
            </p>
          )}
          {loaded.truncated && loaded.totalLines !== null && (
            <p>
              {c.banner.partial(
                loaded.inventory.lines.length.toLocaleString('en-US'),
                loaded.totalLines.toLocaleString('en-US'),
              )}
            </p>
          )}
          {loaded.stub && <p>{c.banner.stub}</p>}
        </div>
      </div>
    </aside>
  )
}
