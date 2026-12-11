import { Component, type ReactNode } from 'react'
import { content as c } from './content'

/** Shows a plain message instead of a blank page if a screen fails to draw. */
export class Boundary extends Component<{ children: ReactNode }, { failed: boolean }> {
  state = { failed: false }
  static getDerivedStateFromError() {
    return { failed: true }
  }
  render() {
    if (!this.state.failed) return this.props.children
    return (
      <div className="wrap page-head" role="alert">
        <h1>{c.errors.crashedTitle}</h1>
        <p className="lede">{c.errors.crashedBody}</p>
        <button type="button" className="btn" onClick={() => window.location.reload()}>
          {c.errors.reload}
        </button>
      </div>
    )
  }
}
