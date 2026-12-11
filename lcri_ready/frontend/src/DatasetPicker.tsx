import { useId } from 'react'
import { content as c } from './content'
import { SAMPLE_ID, type Data } from './data'

/** Lets the person choose which inventory to use. Public datasets show only if the service lists them. */
export function DatasetPicker({ data }: { data: Data }) {
  const id = useId()
  const { datasets, datasetId, busy, select } = data
  if (datasets.length === 0) return null
  return (
    <div className="field">
      <label htmlFor={id} className="muted" style={{ marginRight: '0.6rem' }}>
        {c.hero.datasetLabel}
      </label>
      <select
        id={id}
        value={datasetId}
        disabled={busy}
        onChange={(e) => void select(e.target.value)}
      >
        <option value={SAMPLE_ID}>Synthetic sample</option>
        {datasetId === 'upload' && <option value="upload">Your uploaded file</option>}
        {datasets.map((d) => (
          <option key={d.id} value={d.id}>
            {d.name}
          </option>
        ))}
      </select>
    </div>
  )
}
