import { useEffect, useState } from 'react'
import { getDataPractices } from '../api-extra'
import { content as k } from '../content'
import { Icon, Reveal, Working } from '../ui'
import type { Practice } from '../types'

const l = k.legal

function Draft() {
  return (
    <div className="msg" role="note">
      <Icon name="info" />
      <p>
        <strong>{l.draftDate}.</strong> {l.draftNote}
      </p>
    </div>
  )
}

export function Terms() {
  return (
    <>
      <div className="wrap page-head">
        <p className="eyebrow">{k.footerNav.terms}</p>
        <h1>{l.termsTitle}</h1>
        <p className="lede">{l.termsLede}</p>
        <Draft />
      </div>
      <section className="wrap section legal">
        {l.terms.map((t) => (
          <Reveal key={t.h}>
            <h2 className="q">{t.h}</h2>
            <p>{t.p}</p>
          </Reveal>
        ))}
      </section>
    </>
  )
}

export function Privacy() {
  const [items, setItems] = useState<Practice[] | null>(null)
  const [scope, setScope] = useState('')
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    getDataPractices()
      .then((r) => {
        setItems(r.groups)
        setScope(r.scope)
      })
      .catch(() => setFailed(true))
  }, [])

  return (
    <>
      <div className="wrap page-head">
        <p className="eyebrow">{k.footerNav.privacy}</p>
        <h1>{l.privacyTitle}</h1>
        <p className="lede">{l.privacyLede}</p>
        <Draft />
      </div>
      <section className="wrap section legal">
        <h2 className="q">{l.inBrowserHeading}</h2>
        <ul>
          {l.inBrowser.map((t) => (
            <li key={t}>{t}</li>
          ))}
        </ul>
      </section>
      <section className="wrap section legal" aria-labelledby="svc-h">
        <h2 id="svc-h" className="q">
          {l.serviceHeading}
        </h2>
        <p className="muted">{l.serviceLede}</p>
        {!items && !failed && <Working label={k.banner.loading} />}
        {failed && (
          <div className="msg error" role="alert">
            <Icon name="alert" />
            <p>{l.serviceMissing}</p>
          </div>
        )}
        {scope && <p className="muted">{scope}</p>}
        {items?.map((p, i) => (
          <div key={i} className="practice">
            {p.topic && <h3 className="sub">{p.topic}</h3>}
            <ul>
              {p.facts.map((f, j) => (
                <li key={j}>{f}</li>
              ))}
            </ul>
          </div>
        ))}
      </section>
      <section className="wrap section legal">
        <h2 className="q">{l.publicHeading}</h2>
        <p>{l.publicBody}</p>
        <h2 className="q">{l.contactHeading}</h2>
        <p>{l.contactBody}</p>
      </section>
    </>
  )
}
