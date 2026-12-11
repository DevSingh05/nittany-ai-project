import { Link } from 'react-router-dom'
import { content as c } from '../content'

export function Missing() {
  return (
    <div className="wrap page-head">
      <h1>{c.titles.missing}</h1>
      <p className="lede">{c.missing.body}</p>
      <Link className="btn" to="/">
        {c.missing.home}
      </Link>
    </div>
  )
}
