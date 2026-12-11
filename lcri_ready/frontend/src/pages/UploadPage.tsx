import { useId, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { templateUrl, validateCsv, type ValidateResult } from '../api'
import { content as k } from '../content'
import { useData$ } from '../Layout'
import { Icon, Message, Working } from '../ui'

const MAX = 2 * 1024 * 1024
const u = k.upload

export function UploadPage() {
  const data = useData$()
  const nav = useNavigate()
  const inputId = useId()
  const [busy, setBusy] = useState(false)
  const [over, setOver] = useState(false)
  const [error, setError] = useState('')
  const [name, setName] = useState('')
  const [result, setResult] = useState<ValidateResult | null>(null)

  async function handle(file: File | undefined) {
    if (!file) return
    setError('')
    setResult(null)
    setName(file.name)
    if (file.size > MAX) {
      setError(u.tooBig)
      return
    }
    setBusy(true)
    try {
      setResult(await validateCsv(await file.text()))
    } catch (e) {
      setError(e instanceof Error ? e.message : u.failed)
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <div className="wrap page-head">
        <p className="eyebrow">{k.nav.upload}</p>
        <h1>{u.heading}</h1>
        <p className="lede">{u.lede}</p>
      </div>
      <section className="wrap">
        <div
          className={`drop ${over ? 'over' : ''}`}
          onDragOver={(e) => {
            e.preventDefault()
            setOver(true)
          }}
          onDragLeave={() => setOver(false)}
          onDrop={(e) => {
            e.preventDefault()
            setOver(false)
            void handle(e.dataTransfer.files[0])
          }}
        >
          <div className="btn-row">
            <input
              id={inputId}
              className="file-input"
              type="file"
              accept=".csv,text/csv"
              onChange={(e) => void handle(e.target.files?.[0])}
            />
            <label htmlFor={inputId} className="btn">
              {u.pick}
            </label>
            <span className="muted">{u.drop}</span>
            <a className="btn ghost" href={templateUrl} download>
              {u.template}
            </a>
          </div>
          <p className="hint">{u.fileHelp}</p>
        </div>

        <div role="status">{busy && <Working label={u.checking} />}</div>
        {error && <Message kind="error">{error}</Message>}

        {result && (
          <div style={{ marginTop: '2rem' }}>
            <h2 className="sub">{u.readTitle}</h2>
            <dl className="facts wide">
              <div>
                <dt>{u.nameLabel}</dt>
                <dd>{name}</dd>
              </div>
              <div>
                <dt>{u.rowsRead(result.rowsRead)}</dt>
                <dd>{result.rowsRejected === 0 ? u.allGood : u.rowsRejected(result.rowsRejected)}</dd>
              </div>
            </dl>
            {result.problems.length > 0 && (
              <>
                <h3 className="sub">{u.problemsHeading}</h3>
                <p className="muted">{u.problemsHelp}</p>
                <div className="table-scroll">
                  <table>
                    <thead>
                      <tr>
                        <th scope="col">{u.colRow}</th>
                        <th scope="col">{u.colLine}</th>
                        <th scope="col">{u.colMessage}</th>
                      </tr>
                    </thead>
                    <tbody>
                      {result.problems.map((p, i) => (
                        <tr key={i}>
                          <td className="num">{p.row ?? u.noRow}</td>
                          <td>{p.line_id ?? ''}</td>
                          <td>
                            <Icon name="alert" size={16} /> {p.message}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </>
            )}
            {result.rowsRead > 0 && (
              <p style={{ marginTop: '1.5rem' }}>
                <button
                  type="button"
                  className="btn"
                  onClick={() => {
                    data.adopt(result.loaded)
                    nav('/system')
                  }}
                >
                  {u.useIt}
                </button>
              </p>
            )}
          </div>
        )}
      </section>
    </>
  )
}
