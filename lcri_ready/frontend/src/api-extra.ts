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
  health_based?: number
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
  source_url: string | null
  caveat: string
  fetched_at: string
  totals: { systems: number; violations: number; health_based_violations: number; health_based_systems: number; population_served: number } | null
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
    source_url: typeof b.source_url === 'string' ? b.source_url : null,
    caveat: typeof b.caveat === 'string' ? b.caveat : '',
    totals: b.totals && typeof b.totals === 'object' ? b.totals : null,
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

export interface Figure {
  id: string
  value: number
  unit: string
  label: string
  source: string
  source_url: string
  as_of: string
  kind: string
  caveat: string
}

/** Headline figures. A figure that could not be fetched is left out by the service and named in `unavailable`. */
export async function getPaHeadline(): Promise<{ figures: Figure[]; unavailable: unknown[] }> {
  const res = await request('/pa/headline')
  const b = await res.json()
  return { figures: Array.isArray(b.figures) ? b.figures : [], unavailable: Array.isArray(b.unavailable) ? b.unavailable : [] }
}

export interface NextStep {
  text: string
  url: string | null
}
export interface LookupMatch {
  line_id: string | null
  address: string
  lat: number | null
  lon: number | null
  classification: string
  plainLanguage: string
  nextSteps: NextStep[]
  risk: { p_lead: number; p_low: number; p_high: number; tier: string } | null
  provenance: string
  source: string
  fetchedAt: string | null
  dataset: string | null
}

const str = (v: unknown): string => (typeof v === 'string' ? v : '')

function toStep(x: unknown): NextStep {
  if (typeof x === 'string') return { text: x, url: null }
  const o = (x ?? {}) as Record<string, unknown>
  return { text: str(o.text) || str(o.step) || str(o.title) || str(o.action), url: str(o.source_url) || str(o.url) || null }
}

/** Address lookup in a loaded public inventory. The text is written by the service in the chosen language. */
export async function lookupAddress(dataset: string, q: string, lang: 'en' | 'es'): Promise<{ matches: LookupMatch[]; note: string }> {
  const res = await request(`/lookup?dataset=${encodeURIComponent(dataset)}&q=${encodeURIComponent(q)}&lang=${lang}`)
  const b = await res.json()
  const rows = (Array.isArray(b.matches) ? b.matches : Array.isArray(b.results) ? b.results : []) as Record<string, unknown>[]
  return {
    note: str(b.note) || str(b.message),
    matches: rows.map((r) => {
      const risk = (r.risk ?? null) as Record<string, unknown> | null
      const prov = r.provenance
      return {
        line_id: str(r.line_id) || null,
        address: str(r.address),
        lat: typeof r.lat === 'number' ? r.lat : null,
        lon: typeof r.lon === 'number' ? r.lon : null,
        classification: typeof r.classification === 'string' ? r.classification : str((r.classification as Record<string, unknown> | undefined)?.label),
        plainLanguage: str(r.plain_language),
        nextSteps: (Array.isArray(r.next_steps) ? r.next_steps : []).map(toStep),
        risk:
          risk && typeof risk.p_lead === 'number'
            ? { p_lead: risk.p_lead, p_low: Number(risk.p_low ?? risk.p_lead), p_high: Number(risk.p_high ?? risk.p_lead), tier: str(risk.tier) }
            : null,
        provenance: typeof prov === 'string' ? prov : str((prov as Record<string, unknown> | undefined)?.label) || str((prov as Record<string, unknown> | undefined)?.kind),
        source: str(r.source) || str((prov as Record<string, unknown> | undefined)?.source),
        fetchedAt: str(r.fetched_at) || str((prov as Record<string, unknown> | undefined)?.fetched_at) || null,
        dataset: str(r.dataset) || null,
      }
    }),
  }
}

export interface Letter {
  subject: string
  body: string
  cites: string[]
}

export async function makeLetter(req: { address: string; utility_name?: string; requester_role: string; lang: 'en' | 'es' }): Promise<Letter> {
  const res = await request('/letter', json(req))
  const b = await res.json()
  const cites = (Array.isArray(b.cites) ? b.cites : []).map((c: unknown) => {
    if (typeof c === 'string') return c
    const o = (c ?? {}) as Record<string, unknown>
    return [str(o.title) || str(o.citation), str(o.source_url) || str(o.url)].filter(Boolean).join(' ')
  })
  return { subject: str(b.subject), body: str(b.body), cites }
}

/** Real data accuracy report for the ranking. Shape is read as a tree and shown as written. */
export async function getEvaluation(): Promise<Record<string, unknown>> {
  const res = await request('/evaluation')
  return (await res.json()) as Record<string, unknown>
}
