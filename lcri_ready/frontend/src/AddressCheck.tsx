import { useEffect, useId, useState } from 'react'
import { lookupAddress, lookupLine, makeLetter, type Letter, type LookupMatch, type LookupResult } from './api-extra'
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
  const [role, setRole] = useState<'owner' | 'renter'>('owner')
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
      <p className="muted">{L.letterHelp}</p>
      <div className="ctl">
        <label htmlFor={`${id}-role`}>{L.role}</label>
        <select id={`${id}-role`} value={role} onChange={(e) => setRole(e.target.value as 'owner' | 'renter')}>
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
      {busy && <Working label={L.working} />}
      {err && <Message kind="error">{err}</Message>}
      {letter && (
        <div style={{ marginTop: '1.5rem' }}>
          <h4 className="mini-h">{L.letterTitle}</h4>
          {letter.translationNotice && <p className="note">{letter.translationNotice}</p>}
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
                  <li key={i}>
                    {c.url ? (
                      <a href={c.url} target="_blank" rel="noreferrer">
                        {c.text}
                      </a>
                    ) : (
                      c.text
                    )}
                  </li>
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
  shared,
}: {
  data: Data
  onMatch: (m: LookupMatch, dataset: string) => void
  /** A record opened from a shared link. Holds only the dataset and the record number. */
  shared?: { dataset: string; line: string } | null
}) {
  const id = useId()
  const [q, setQ] = useState('')
  const [lang, setLang] = useState<Lang>('en')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  const [res, setRes] = useState<LookupResult | null>(null)
  const [asked, setAsked] = useState('')
  const [shareNote, setShareNote] = useState('')
  const [pick, setPick] = useState(0)
  const L = labels(lang)
  const dataset = data.datasets.find((d) => d.state && d.state !== 'PA')?.id ?? data.datasets[0]?.id ?? ''

  async function run(text: string, lg: Lang) {
    setBusy(true)
    setErr('')
    setShareNote('')
    try {
      const r = await lookupAddress(dataset, text, lg)
      setRes(r)
      setPick(0)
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

  // A shared link shows its record here, fetched by record number.
  useEffect(() => {
    if (!shared) return
    setBusy(true)
    lookupLine(shared.dataset, shared.line, 'en')
      .then((r) => {
        setRes(r)
        setPick(0)
        setAsked('')
        if (r.matches[0]) {
          setQ(r.matches[0].address)
          onMatch(r.matches[0], shared.dataset)
        }
        else setErr(k.check.sharedGone)
      })
      .catch((e: unknown) => setErr(e instanceof Error ? e.message : k.check.failed))
      .finally(() => setBusy(false))
  }, [shared])

  // Changing the language asks the service again so every sentence of the result is in that language.
  useEffect(() => {
    if (asked) void run(asked, lang)
    else if (shared && res?.matches[0]) void run(res.matches[0].address, lang)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [lang])

  const m = res?.matches[pick] ?? null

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
      <p className="muted">{L.lede}</p>
      <form onSubmit={submit} role="search" className="check-form">
        <label htmlFor={id} className="sr-only">
          {L.label}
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
          {L.button}
        </button>
      </form>
      {!dataset && <p className="muted">{k.check.noDataset}</p>}
      <p className="muted cite">{k.check.pa}</p>
      <div role="status">{busy && <Working label={L.working} />}</div>
      {err && <Message kind="error">{err}</Message>}

      {res && !m && (
        <div className="card empty">
          <p>{L.none}</p>
          {res.note && <p className="muted">{res.note}</p>}
        </div>
      )}

      {m && (
        <article className="card result" lang={lang} aria-label={m.address}>
          {res && res.matches.length > 1 && (
            <div className="ctl">
              <label htmlFor={`${id}-pick`}>{L.more(res.matches.length)}</label>
              <select
                id={`${id}-pick`}
                value={pick}
                onChange={(e) => {
                  const i = Number(e.target.value)
                  setPick(i)
                  setShareNote('')
                  onMatch(res.matches[i], dataset)
                }}
              >
                {res.matches.map((x, i) => (
                  <option key={x.line_id ?? i} value={i}>
                    {x.address}
                  </option>
                ))}
              </select>
            </div>
          )}
          {res?.translationNotice && <p className="note">{res.translationNotice}</p>}
          <h3>{m.address}</h3>
          <div className="verdict">
            <Icon name="info" size={26} />
            <div>
              <div className="eyebrow">{L.classification}</div>
              <div className="verdict-text">{m.classificationLabel || m.plainLanguage}</div>
            </div>
          </div>
          {m.plainLanguage && m.classification && <p>{m.plainLanguage}</p>}
          {m.risk && (
            <p className="muted">
              <strong>{L.risk}.</strong> {m.risk.tierLabel ? `${m.risk.tierLabel}. ` : ''}
              {k.check.riskText(pct(m.risk.p_lead), pct(m.risk.p_low), pct(m.risk.p_high))}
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
            {L.sourceLine(
              [res?.source.title, res?.source.publisher].filter(Boolean).join(', '),
              res?.source.fetchedAt ? formatDateTime(res.source.fetchedAt) : '',
            )}{' '}
            {res?.source.url && (
              <a href={res.source.url} target="_blank" rel="noreferrer">
                {k.tabs.compliance.sourceLink}
              </a>
            )}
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
