// Endpoints that were added after the first release of the service. Each one is read defensively
// because its exact shape may change. Callers show a plain message if the endpoint is missing.
import { json, request } from './api'
import type { Practice, RiskScore, Rule, ServiceLine, SweepPoint, WhatIf } from './types'

export interface WhatIfRequest {
  line: ServiceLine
  /** Street name for the street signal, taken from the address. */
  street: string | null
}

/** The service returns {score, sweep:{install_year:[...], year_built:[...]}}. Pick one sweep for the chart. */
export async function whatIf(req: WhatIfRequest, sweepKey: 'install_year' | 'year_built'): Promise<WhatIf> {
  const res = await request('/whatif', json({ line: req.line, context: req.street ? { street: req.street } : {} }))
  const body = await res.json()
  const sweeps = (body.sweep ?? {}) as Record<string, SweepPoint[]>
  return { score: body.score as RiskScore, sweep: Array.isArray(sweeps[sweepKey]) ? sweeps[sweepKey] : [] }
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
      text: ([r.text, r.rule_text, r.note, r.summary].find((x) => typeof x === 'string') as string | undefined) ?? null,
      verified: r.verified === true,
      source_url: typeof r.source_url === 'string' ? r.source_url : null,
    }))
}

export interface PaCounty {
  county: string
  systems: number
  violations: number
  population_served: number | null
}
export interface PaItem {
  pwsid: string
  name: string
  county: string | null
  population_served: number | null
  violation_code: string | null
  is_health_based: boolean | null
  begin_date: string | null
  status: string | null
}
export interface PaViolations {
  window_start: string
  window_end: string
  source: string
  fetched_at: string
  counties: PaCounty[]
  items: PaItem[]
}

/** Lead and Copper Rule violations in Pennsylvania in the last 365 days, from the service. */
export async function getPaViolations(): Promise<PaViolations> {
  const res = await request('/pa/violations')
  const b = await res.json()
  return {
    window_start: b.window_start ?? '',
    window_end: b.window_end ?? '',
    source: b.source ?? '',
    fetched_at: b.fetched_at ?? '',
    counties: Array.isArray(b.counties) ? b.counties : [],
    items: Array.isArray(b.items) ? b.items : [],
  }
}

export interface SystemHit {
  pwsid: string
  name: string
  county: string | null
  population: number | null
  type: string | null
  city: string | null
}

export async function searchSystems(q: string): Promise<{ hits: SystemHit[]; source: string; fetchedAt: string | null; note: string }> {
  const res = await request(`/systems?q=${encodeURIComponent(q)}&state=PA`)
  const b = await res.json()
  const rows = (Array.isArray(b.systems) ? b.systems : []) as Record<string, unknown>[]
  return {
    hits: rows.map((r) => ({
      pwsid: String(r.pwsid ?? r.pws_id ?? ''),
      name: String(r.pws_name ?? r.name ?? ''),
      county: typeof r.county_served === 'string' ? r.county_served : typeof r.county === 'string' ? r.county : null,
      population: typeof r.population_served_count === 'number' ? r.population_served_count : typeof r.population_served === 'number' ? r.population_served : null,
      type: typeof r.pws_type_code === 'string' ? r.pws_type_code : null,
      city: typeof r.city_name === 'string' ? r.city_name : null,
    })),
    source: typeof b.source === 'string' ? b.source : '',
    fetchedAt: typeof b.fetched_at === 'string' ? b.fetched_at : null,
    note: typeof b.note === 'string' ? b.note : '',
  }
}

/** The data practices endpoint returns {scope, facts:[{topic, fact, limit}]}. Each fact is shown as written. */
export async function getDataPractices(): Promise<{ scope: string; groups: Practice[] }> {
  const res = await request('/data-practices')
  const body = await res.json()
  const rows = (Array.isArray(body?.facts) ? body.facts : []) as Record<string, unknown>[]
  const groups = new Map<string, string[]>()
  for (const r of rows) {
    const topic = typeof r.topic === 'string' ? r.topic : ''
    const text = [r.fact, r.limit].filter((x): x is string => typeof x === 'string')
    groups.set(topic, [...(groups.get(topic) ?? []), ...text])
  }
  return {
    scope: typeof body?.scope === 'string' ? body.scope : '',
    groups: [...groups.entries()].map(([topic, facts]) => ({ topic, facts })),
  }
}
