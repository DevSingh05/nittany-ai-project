import { AnimatePresence, motion, useReducedMotion } from 'framer-motion'
import { useEffect, useRef } from 'react'
import { Link, NavLink, useLocation, useOutlet, useOutletContext } from 'react-router-dom'
import { Banner } from './Banner'
import { content as c } from './content'
import type { Data } from './data'
import { Art } from './ui'

const links = [
  { to: '/', label: c.nav.home, end: true },
  { to: '/lookup', label: c.nav.lookup },
  { to: '/system', label: c.nav.system },
  { to: '/map', label: c.nav.map },
  { to: '/playground', label: c.nav.playground },
  { to: '/timeline', label: c.nav.timeline },
  { to: '/how-it-works', label: c.nav.how },
  { to: '/about', label: c.nav.about },
]

const titleFor: Record<string, string> = {
  '/': c.titles.home,
  '/lookup': c.titles.lookup,
  '/system': c.titles.system,
  '/map': c.titles.map,
  '/playground': c.titles.playground,
  '/terms': c.titles.terms,
  '/privacy': c.titles.privacy,
  '/timeline': c.titles.timeline,
  '/how-it-works': c.titles.how,
  '/about': c.titles.about,
  '/upload': c.titles.upload,
}

export const useData$ = () => useOutletContext<Data>()

export function Layout({ data }: { data: Data }) {
  const loc = useLocation()
  const outlet = useOutlet(data)
  const reduce = useReducedMotion()
  const main = useRef<HTMLElement>(null)
  const first = useRef(true)

  // On each page change: update the title, return to the top and move focus to the main region.
  useEffect(() => {
    const t = titleFor[loc.pathname] ?? c.titles.missing
    document.title = loc.pathname === '/' ? `${c.brand}` : `${t} | ${c.brand}`
    window.scrollTo(0, 0)
    if (first.current) {
      first.current = false
      return
    }
    main.current?.focus({ preventScroll: true })
  }, [loc.pathname])

  const banner = data.loaded && data.analysis.stub ? { ...data.loaded, stub: true } : data.loaded

  return (
    <>
      <a className="skip" href="#main" onClick={(e) => { e.preventDefault(); main.current?.focus(); main.current?.scrollIntoView() }}>
        {c.skip}
      </a>
      <Banner loaded={banner} busy={data.busy} />
      <header className="masthead">
        <div className="wrap">
          <Link to="/" className="brand" style={{ textDecoration: 'none' }}>
            <Art name="drop" />
            <span>{c.brand}</span>
          </Link>
          <nav className="nav" aria-label={c.nav.label}>
            {links.map((l) => (
              <NavLink key={l.to} to={l.to} end={l.end}>
                {l.label}
              </NavLink>
            ))}
          </nav>
        </div>
      </header>

      <main id="main" tabIndex={-1} ref={main} className="page-main">
        <AnimatePresence mode="wait" initial={false}>
          <motion.div
            key={loc.pathname}
            initial={reduce ? false : { opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            exit={reduce ? { opacity: 1 } : { opacity: 0, y: -8 }}
            transition={{ duration: reduce ? 0 : 0.28, ease: [0.2, 0.7, 0.2, 1] }}
          >
            {outlet}
          </motion.div>
        </AnimatePresence>
      </main>

      <footer>
        <div className="wrap foot-grid">
          <div>
            <p className="foot-brand">{c.footerNav.product}</p>
            <p>{c.footerNav.disclaimer}</p>
            <p>{c.footer.line2}</p>
          </div>
          <nav aria-label="Footer">
            <ul className="foot-links">
              <li><Link to="/terms">{c.footerNav.terms}</Link></li>
              <li><Link to="/privacy">{c.footerNav.privacy}</Link></li>
              <li><Link to="/how-it-works">{c.footerNav.how}</Link></li>
              <li><Link to="/about">{c.footerNav.about}</Link></li>
              <li><Link to="/about">{c.footerNav.sources}</Link></li>
              <li><Link to="/upload">{c.nav.upload}</Link></li>
            </ul>
          </nav>
        </div>
      </footer>
    </>
  )
}
