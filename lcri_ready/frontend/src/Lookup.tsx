import { motion, useReducedMotion } from 'framer-motion'
import { useEffect, useId, useMemo, useState } from 'react'
import { content as c } from './content'
import type { Data } from './data'
import { DatasetPicker } from './DatasetPicker'
import { bucketOf, formatDateTime, searchLines } from './lib'
import type { Loaded, ServiceLine } from './types'
import { searchSystems, type SystemHit } from './api-extra'
import { Icon, Message, Reveal, Scene, Working } from './ui'
import { Link } from 'react-router-dom'

const SHOWN = 8

const matLabel = (m: string) =>
  m === 'lead'
    ? c.status.lead
    : m === 'galvanized_requiring_replacement'
      ? c.status.grr
      : m === 'non_lead'
        ? c.status.non_lead
        : c.status.unknown

function buildRequest(line: ServiceLine | null, query: string): { subject: string; body: string } {
  const r = c.request
  const head = line
    ? r.asking(line.address, c.status[bucketOf(line)])
    : r.notFoundIntro(query.trim())
  const ask = line ? `${r.ask1}\n\n${r.ask2}` : `${r.notFoundAsk}\n\n${r.ask2}`
  return { subject: r.subject, body: `${r.greeting}\n\n${head}\n\n${ask}\n\n${r.closing}\n` }
}

function Request({ line, query }: { line: ServiceLine | null; query: string }) {
  const base = useMemo(() => buildRequest(line, query), [line, query])
  const [text, setText] = useState(base.body)
  const [note, setNote] = useState('')
  const id = useId()
  useEffect(() => {
    setText(base.body)
    setNote('')
  }, [base])
  const mailto = `mailto:?subject=${encodeURIComponent(base.subject)}&body=${encodeURIComponent(text)}`
  async function copy() {
    try {
      await navigator.clipboard.writeText(text)
      setNote(c.request.copied)
    } catch {
      setNote(c.request.copyFailed)
    }
  }
  return (
    <section className="request" aria-labelledby={`${id}-h`}>
      <h3 id={`${id}-h`}>{c.request.heading}</h3>
      <p className="muted">{c.request.help}</p>
      <label htmlFor={id}>{c.request.label}</label>
      <textarea id={id} value={text} onChange={(e) => setText(e.target.value)} />
      <div className="btn-row" style={{ marginTop: '1rem' }}>
        <button type="button" className="btn" onClick={copy}>
          {c.request.copy}
        </button>
        <a className="btn ghost" href={mailto}>
          {c.request.mailto}
        </a>
        <span role="status" className="muted">
          {note}
        </span>
      </div>
    </section>
  )
}

function Record({ line, loaded }: { line: ServiceLine; loaded: Loaded }) {
  const h = c.hero
  const b = bucketOf(line)
  return (
    <div className="card">
      <p className="eyebrow">{loaded.inventory.system.name}</p>
      <h3>{line.address}</h3>
      {line.is_school_or_childcare && (
        <p>
          <span className="chip">
            <Icon name="info" size={14} /> {h.childcareBadge}
          </span>
        </p>
      )}
      <div className={`verdict ${b}`}>
        <Icon name={b} size={30} />
        <div className="verdict-text">{c.status[b]}</div>
      </div>
      <dl className="facts">
        <div>
          <dt>{h.utility}</dt>
          <dd>{matLabel(line.utility_side)}</dd>
        </div>
        <div>
          <dt>{h.customer}</dt>
          <dd>{matLabel(line.customer_side)}</dd>
        </div>
        <div>
          <dt>{h.builtLabel}</dt>
          <dd>{line.year_built ?? h.notRecorded}</dd>
        </div>
        <div>
          <dt>{h.installLabel}</dt>
          <dd>{line.install_year ?? h.notRecorded}</dd>
        </div>
        <div>
          <dt>{h.sourceLabel}</dt>
          <dd>{line.source ?? h.sourceNone}</dd>
        </div>
        <div>
          <dt>{h.timeLabel}</dt>
          <dd>
            {loaded.fetchedAtFromApi ? h.timeApi : h.timeBrowser} {formatDateTime(loaded.fetchedAt)}
          </dd>
        </div>
      </dl>
      <p>{line.verified ? h.verifiedYes : h.verifiedNo}.</p>
      <p className="note">{h.notAWaterTest}</p>
    </div>
  )
}

function SystemSearch() {
  const s = c.sysSearch
  const id = useId()
  const [q, setQ] = useState('')
  const [busy, setBusy] = useState(false)
  const [err, setErr] = useState('')
  const [res, setRes] = useState<{ hits: SystemHit[]; source: string; fetchedAt: string | null; note: string } | null>(null)
  async function go(e: React.FormEvent) {
    e.preventDefault()
    setErr('')
    setRes(null)
    if (q.trim().length < 3) {
      setErr(s.short)
      return
    }
    setBusy(true)
    try {
      setRes(await searchSystems(q.trim()))
    } catch (x) {
      setErr(x instanceof Error ? x.message : s.failed)
    } finally {
      setBusy(false)
    }
  }
  return (
    <section className="sys-search" aria-labelledby={`${id}-h`}>
      <h2 id={`${id}-h`} className="sub">
        {s.heading}
      </h2>
      <p className="muted">{s.help}</p>
      <form className="btn-row" onSubmit={go} role="search" aria-label={s.label}>
        <label htmlFor={id} className="sr-only">
          {s.label}
        </label>
        <input id={id} type="search" className="plain-input" value={q} placeholder={s.placeholder} onChange={(e) => setQ(e.target.value)} />
        <button type="submit" className="btn">
          {s.button}
        </button>
      </form>
      {busy && <Working label={s.working} />}
      {err && <Message kind="error">{err}</Message>}
      {res && (
        <div role="status">
          {res.hits.length === 0 ? (
            <p>{s.none}</p>
          ) : (
            <ul className="findings">
              {res.hits.map((h) => (
                <li key={h.pwsid} className="plain-row">
                  <strong>{h.name}</strong> <span className="muted">({h.pwsid})</span>
                  <p className="muted">
                    {[h.city, h.county, h.population !== null ? `${s.population} ${h.population.toLocaleString('en-US')}` : null]
                      .filter(Boolean)
                      .join(', ')}
                  </p>
                </li>
              ))}
            </ul>
          )}
          <p className="muted cite">
            {s.source}: {res.source || s.sourceUnknown}. {res.fetchedAt ? `${s.fetched} ${formatDateTime(res.fetchedAt)}.` : ''} {res.note}
          </p>
          <p>
            {s.next} <Link to="/system">{c.nav.system}</Link>
          </p>
        </div>
      )}
    </section>
  )
}

export function Lookup({ data }: { data: Data }) {
  const { loaded, busy, error } = data
  const [query, setQuery] = useState('')
  const [picked, setPicked] = useState<string | null>(null)
  const reduce = useReducedMotion()
  const inputId = useId()
  const hintId = useId()

  const matches = useMemo(() => (loaded ? searchLines(loaded.inventory.lines, query) : []), [loaded, query])
  const shown = matches.slice(0, SHOWN)
  const selected = shown.find((l) => l.line_id === picked) ?? shown[0] ?? null
  const searched = query.trim().length >= 2

  return (
    <>
      <section className="hero" aria-labelledby="hero-h">
        <div className="wrap">
          <div className="hero-grid single">
            <div>
              <p className="eyebrow">{c.hero.kicker}</p>
              <h1 id="hero-h">
                {reduce ? (
                  c.hero.title
                ) : (
                  <motion.span
                    initial={{ opacity: 0, y: 24 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.9, ease: [0.2, 0.7, 0.2, 1] }}
                    style={{ display: 'inline-block' }}
                  >
                    {c.hero.title}
                  </motion.span>
                )}
              </h1>
              <p className="lede">{c.hero.lede}</p>
            </div>

          </div>

          <form
            className="search"
            role="search"
            aria-label={c.hero.searchLabel}
            onSubmit={(e) => {
              e.preventDefault()
            }}
          >
            <label htmlFor={inputId}>{c.hero.searchLabel}</label>
            <div className="search-row">
              <input
                id={inputId}
                type="search"
                autoComplete="off"
                spellCheck={false}
                placeholder={c.hero.searchPlaceholder}
                value={query}
                onChange={(e) => {
                  setQuery(e.target.value)
                  setPicked(null)
                }}
                aria-describedby={hintId}
                disabled={!loaded}
              />
              <button type="submit" className="btn" disabled={!loaded}>
                {c.hero.searchButton}
              </button>
            </div>
            <p className="hint" id={hintId}>
              {c.hero.hint}
            </p>
            <div className="dataset-line">
              {loaded && (
                <span>
                  {loaded.inventory.system.name}, {loaded.inventory.lines.length.toLocaleString('en-US')} lines
                </span>
              )}
              <DatasetPicker data={data} />
            </div>
          </form>
        </div>
      </section>

      <div className="wrap">
        {busy && !loaded && <Working label={c.banner.loading} />}
        {error && <Message kind="error">{error}</Message>}

        <p role="status" className="sr-only">
          {searched && loaded
            ? matches.length
              ? c.hero.matchCount(matches.length, SHOWN)
              : c.hero.noMatchTitle
            : ''}
        </p>

        {loaded && !searched && query.trim().length > 0 && <p className="muted">{c.hero.tooShort}</p>}

        {loaded && searched && matches.length > 0 && (
          <Reveal className="results">
            <div>
              <h2>{c.hero.resultsHeading}</h2>
              <p className="muted">{c.hero.matchCount(matches.length, SHOWN)}</p>
              <ul className="rec-list">
                {shown.map((l) => (
                  <li key={l.line_id}>
                    <button
                      type="button"
                      aria-pressed={selected?.line_id === l.line_id}
                      onClick={() => setPicked(l.line_id)}
                    >
                      <span className="rec-addr">{l.address}</span>
                      <span className="rec-sub">{c.status[bucketOf(l)]}</span>
                    </button>
                  </li>
                ))}
              </ul>
            </div>
            <div>
              {selected ? (
                <>
                  <Record line={selected} loaded={loaded} />
                  <Request line={selected} query={query} />
                </>
              ) : (
                <div className="card empty">
                  <p>{c.hero.selectPrompt}</p>
                </div>
              )}
            </div>
          </Reveal>
        )}

        {loaded && searched && matches.length === 0 && (
          <Reveal className="results" >
            <div>
              <div className="card empty">
                <div className="not-found">
                  <Scene name="empty" caption={c.captions.empty} label={c.sceneNames.empty} />
                  <div>
                    <h3 style={{ fontSize: '1.6rem' }}>{c.hero.noMatchTitle}</h3>
                    <p>{c.hero.noMatchBody}</p>
                    {loaded.truncated && <p>{c.hero.partialNotFound}</p>}
                  </div>
                </div>
              </div>
            </div>
            <Request line={null} query={query} />
          </Reveal>
        )}

        <SystemSearch />
      </div>
    </>
  )
}
