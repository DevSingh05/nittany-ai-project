import { useEffect, useId, useState } from 'react'
import { lookupAddress, makeLetter, type Letter, type LookupMatch } from './api-extra'
import { content as k } from './content'
import type { Data } from './data'
import { formatDateTime, pct } from './lib'
import { Icon, Message, Working } from './ui'

type Lang = 'en' | 'es'

/** Labels in the chosen language. Spanish falls back to English for any label it does not define. */
function labels(lang: Lang) {
  return lang === 'es' ? { ...k.check, ...k.checkEs } : k.check
}

function escapeHtml(s: string) {
  return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
}

function LetterBox({ match, lang }: { match: LookupMatch; lang: Lang }) {
  const L = labels(lang)
  const id = useId()
  const [role, setRole] = useState('resident')
  const [utility, setUtility] = useState('')
  const [letter, setLetter] = useState<Letter | null>(null)
  const [body, setBody] = useState('')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  const [note, setNote] = useState('')

  async function write() {
    setBusy(true)
    setErr('')
    setNote('')
    try {
      const l = await makeLetter({ address: match.address, utility_name: utility.trim() || undefined, requester_role: role, lang })
      setLetter(l)
      setBody(l.body)
    } catch (e) {
      setErr(e instanceof Error ? e.message : k.check.letterFailed)
    } finally {
      setBusy(false)
    }
  }
  async function copy() {
    try {
      await navigator.clipboard.writeText(`${letter?.subject ?? ''}\n\n${body}`)
      setNote(L.copied)
    } catch {
      setNote(k.request.copyFailed)
    }
  }
  function print() {
    const w = window.open('', '_blank')
    if (!w) return
    w.document.write(`<title>${escapeHtml(letter?.subject ?? '')}</title><pre style="font:16px/1.5 Georgia,serif;white-space:pre-wrap;max-width:42rem;margin:2rem auto">${escapeHtml(letter?.subject ?? '')}\n\n${escapeHtml(body)}</pre>`)
    w.document.close()
    w.print()
  }
  const mailto = `mailto:?subject=${encodeURIComponent(letter?.subject ?? '')}&body=${encodeURIComponent(body)}`

  return (
    <section className="request" aria-labelledby={`${id}-h`}>
      <h3 id={`${id}-h`}>{L.letter}</h3>
      <p className="muted">{k.check.letterHelp}</p>
      <div className="ctl">
        <label htmlFor={`${id}-role`}>{L.role}</label>
        <select id={`${id}-role`} value={role} onChange={(e) => setRole(e.target.value)}>
          {Object.entries(L.roles).map(([key, label]) => (
            <option key={key} value={key}>
              {label}
            </option>
          ))}
        </select>
      </div>
      <div className="ctl">
        <label htmlFor={`${id}-util`}>{L.utility}</label>
        <input id={`${id}-util`} type="text" className="plain-input" value={utility} onChange={(e) => setUtility(e.target.value)} />
      </div>
      <button type="button" className="btn" onClick={write} disabled={busy}>
        {L.makeLetter}
      </button>
      {busy && <Working label={k.check.working} />}
      {err && <Message kind="error">{err}</Message>}
      {letter && (
        <div style={{ marginTop: '1.5rem' }}>
          <h4 className="mini-h">{L.letterTitle}</h4>
          <p>
            <strong>{letter.subject}</strong>
          </p>
          <label htmlFor={`${id}-body`} className="sr-only">
            {L.letterTitle}
          </label>
          <textarea id={`${id}-body`} className="letter" value={body} onChange={(e) => setBody(e.target.value)} />
          <div className="btn-row" style={{ marginTop: '1rem' }}>
            <button type="button" className="btn" onClick={copy}>
              {L.copy}
            </button>
            <button type="button" className="btn ghost" onClick={print}>
              {L.print}
            </button>
            <a className="btn ghost" href={mailto}>
              {L.email}
            </a>
            <span role="status" className="muted">
              {note}
            </span>
          </div>
          {letter.cites.length > 0 && (
            <>
              <h4 className="mini-h">{L.cites}</h4>
              <ul className="cite">
                {letter.cites.map((c, i) => (
                  <li key={i}>{c}</li>
                ))}
              </ul>
            </>
          )}
        </div>
      )}
    </section>
  )
}

/**
 * The home address check. It calls the lookup service, shows a plain language card in English or Spanish
 * and tells the map where to fly. Nothing is stored. The shared link holds only a record number and a dataset.
 */
export function AddressCheck({
  data,
  onMatch,
}: {
  data: Data
  onMatch: (m: LookupMatch, dataset: string) => void
}) {
  const id = useId()
  const [q, setQ] = useState('')
  const [lang, setLang] = useState<Lang>('en')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  const [res, setRes] = useState<{ matches: LookupMatch[]; note: string } | null>(null)
  const [asked, setAsked] = useState('')
  const [shareNote, setShareNote] = useState('')
  const L = labels(lang)
  const dataset = data.datasets.find((d) => d.state && d.state !== 'PA')?.id ?? data.datasets[0]?.id ?? ''

  async function run(text: string, lg: Lang) {
    setBusy(true)
    setErr('')
    setShareNote('')
    try {
      const r = await lookupAddress(dataset, text, lg)
      setRes(r)
      setAsked(text)
      if (r.matches[0]) onMatch(r.matches[0], dataset)
    } catch (e) {
      setRes(null)
      setErr(e instanceof Error ? e.message : k.check.failed)
    } finally {
      setBusy(false)
    }
  }

  function submit(e: React.FormEvent) {
    e.preventDefault()
    if (q.trim().length < 3) {
      setErr(k.check.short)
      return
    }
    void run(q.trim(), lang)
  }

  // Changing the language asks the service again so every sentence of the result is in that language.
  useEffect(() => {
    if (asked) void run(asked, lang)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lang])

  const m = res?.matches[0] ?? null

  async function share() {
    if (!m?.line_id) return
    const url = `${window.location.origin}${window.location.pathname}#/?dataset=${encodeURIComponent(dataset)}&line=${encodeURIComponent(m.line_id)}`
    try {
      await navigator.clipboard.writeText(url)
      setShareNote(L.shareDone)
    } catch {
      setShareNote(`${k.check.shareFail} ${url}`)
    }
  }

  return (
    <section className="check" aria-labelledby={`${id}-h`}>
      <div className="check-top">
        <h2 id={`${id}-h`} className="sub">
          {L.heading}
        </h2>
        <fieldset className="lang">
          <legend className="sr-only">{k.check.lang}</legend>
          {(['en', 'es'] as const).map((lg) => (
            <label key={lg}>
              <input type="radio" name={`${id}-lang`} checked={lang === lg} onChange={() => setLang(lg)} /> {lg === 'en' ? 'EN' : 'ES'}
            </label>
          ))}
        </fieldset>
      </div>
      <p className="muted">{k.check.lede}</p>
      <form onSubmit={submit} role="search" className="check-form">
        <label htmlFor={id} className="sr-only">
          {k.check.label}
        </label>
        <input
          id={id}
          type="search"
          className="check-input"
          autoComplete="off"
          value={q}
          placeholder={k.check.placeholder}
          onChange={(e) => setQ(e.target.value)}
          disabled={!dataset}
        />
        <button className="btn" type="submit" disabled={!dataset || busy}>
          {k.check.button}
        </button>
      </form>
      {!dataset && <p className="muted">{k.check.noDataset}</p>}
      <p className="muted cite">{k.check.pa}</p>
      <div role="status">{busy && <Working label={k.check.working} />}</div>
      {err && <Message kind="error">{err}</Message>}

      {res && !m && (
        <div className="card empty">
          <p>{k.check.none}</p>
          {res.note && <p className="muted">{res.note}</p>}
        </div>
      )}

      {m && (
        <article className="card result" lang={lang} aria-label={m.address}>
          {res && res.matches.length > 1 && <p className="muted cite">{k.check.more(res.matches.length)}</p>}
          <h3>{m.address}</h3>
          <div className="verdict">
            <Icon name="info" size={26} />
            <div>
              <div className="eyebrow">{L.classification}</div>
              <div className="verdict-text">{m.classification || m.plainLanguage}</div>
            </div>
          </div>
          {m.plainLanguage && m.classification && <p>{m.plainLanguage}</p>}
          {m.risk && (
            <p className="muted">
              <strong>{L.risk}.</strong> {k.check.riskText(pct(m.risk.p_lead), pct(m.risk.p_low), pct(m.risk.p_high))}
            </p>
          )}
          {m.nextSteps.length > 0 && (
            <>
              <h4 className="mini-h">{L.steps}</h4>
              <ol>
                {m.nextSteps.map((s, i) => (
                  <li key={i}>
                    {s.text}
                    {s.url && (
                      <>
                        {' '}
                        <a href={s.url} target="_blank" rel="noreferrer">
                          {k.tabs.compliance.sourceLink}
                        </a>
                      </>
                    )}
                  </li>
                ))}
              </ol>
            </>
          )}
          <p className="note">{L.notWaterTest}</p>
          <p className="muted cite">
            {L.sourceLine(m.source || m.provenance, m.fetchedAt ? formatDateTime(m.fetchedAt) : '')}
          </p>
          <div className="btn-row">
            {m.line_id && (
              <button type="button" className="btn ghost" onClick={share}>
                {L.share}
              </button>
            )}
            <span role="status" className="muted">
              {shareNote}
            </span>
          </div>
          <LetterBox match={m} lang={lang} />
        </article>
      )}
    </section>
  )
}
