// Endpoints that were added after the first release of the service. Each one is read defensively
// because its exact shape may change. Callers show a plain message if the endpoint is missing.
import { json, request } from './api'
import type { Inventory, Practice, RiskScore, Rule, ServiceLine, SweepPoint, WhatIf } from './types'

export interface WhatIfRequest {
  inventory: Inventory
  line: ServiceLine
  sweep: 'install_year' | 'year_built'
}

/** The what-if endpoint returns a RiskScore and a sweep. Accept the score nested or at the top level. */
export async function whatIf(req: WhatIfRequest): Promise<WhatIf> {
  const res = await request('/whatif', json(req))
  const body = await res.json()
  const score = (body.score ?? body) as RiskScore
  const sweep = Array.isArray(body.sweep) ? (body.sweep as SweepPoint[]) : []
  return { score, sweep }
}

export async function getRules(): Promise<Rule[]> {
  const res = await request('/rules')
  const body = await res.json()
  const rows: unknown[] = Array.isArray(body) ? body : Array.isArray(body?.rules) ? body.rules : []
  return rows
    .map((r) => r as Record<string, unknown>)
    .filter((r) => typeof r.rule_id === 'string')
    .map((r) => ({
      rule_id: r.rule_id as string,
      title: typeof r.title === 'string' ? r.title : (r.rule_id as string),
      citation: typeof r.citation === 'string' ? r.citation : '',
      text: ([r.text, r.rule_text, r.summary].find((x) => typeof x === 'string') as string | undefined) ?? null,
      verified: r.verified === true,
      source_url: typeof r.source_url === 'string' ? r.source_url : null,
    }))
}

function flatten(v: unknown): string[] {
  if (typeof v === 'string') return [v]
  if (typeof v === 'number' || typeof v === 'boolean') return [String(v)]
  if (Array.isArray(v)) return v.flatMap(flatten)
  if (v && typeof v === 'object')
    return Object.entries(v as Record<string, unknown>).flatMap(([k, x]) => {
      const inner = flatten(x)
      return inner.length === 1 && typeof x !== 'object' ? [`${k.replace(/_/g, ' ')}: ${inner[0]}`] : inner
    })
  return []
}

/** The data practices endpoint lists verified facts. Whatever its exact shape, each fact is shown as text. */
export async function getDataPractices(): Promise<Practice[]> {
  const res = await request('/data-practices')
  const body = await res.json()
  const root = (body && typeof body === 'object' && !Array.isArray(body) && body.practices) || body
  if (Array.isArray(root)) {
    return root.map((item) => {
      if (item && typeof item === 'object') {
        const o = item as Record<string, unknown>
        const named = ['topic', 'title', 'area', 'name']
        const topic = [o.topic, o.title, o.area, o.name].find((x) => typeof x === 'string') as string | undefined
        const rest = Object.fromEntries(Object.entries(o).filter(([k]) => !named.includes(k)))
        return { topic: topic ?? '', facts: flatten(rest) }
      }
      return { topic: '', facts: flatten(item) }
    })
  }
  if (root && typeof root === 'object')
    return Object.entries(root as Record<string, unknown>).map(([k, v]) => ({
      topic: k.replace(/_/g, ' '),
      facts: flatten(v),
    }))
  return []
}
