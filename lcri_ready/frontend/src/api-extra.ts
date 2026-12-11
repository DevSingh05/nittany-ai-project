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
  /** The engine class key, for example lead or unknown. */
  classification: string
  /** The class written out in the chosen language, for example Lead or Material not known. */
  classificationLabel: string
  plainLanguage: string
  nextSteps: NextStep[]
  risk: { p_lead: number; p_low: number; p_high: number; tier: string; tierLabel: string } | null
}

export interface LookupResult {
  matches: LookupMatch[]
  note: string
  dataset: string | null
  /** Where the records come from, as written by the service. */
  source: { title: string; publisher: string; url: string | null; fetchedAt: string | null }
  /** Present for Spanish. Says the text is a machine draft that a native speaker has not reviewed. */
  translationNotice: string
}

const str = (v: unknown): string => (typeof v === 'string' ? v : '')

function toStep(x: unknown): NextStep {
  const o = (x ?? {}) as Record<string, unknown>
  return { text: str(o.text), url: str(o.source_url) || null }
}

/** Address lookup in a loaded public inventory. The text is written by the service in the chosen language. */
export async function lookupAddress(dataset: string, q: string, lang: 'en' | 'es'): Promise<LookupResult> {
  return readLookup(await request(`/lookup?dataset=${encodeURIComponent(dataset)}&q=${encodeURIComponent(q)}&lang=${lang}`))
}

/** One record by its number, for a shared link. */
export async function lookupLine(dataset: string, lineId: string, lang: 'en' | 'es'): Promise<LookupResult> {
  return readLookup(await request(`/lookup?dataset=${encodeURIComponent(dataset)}&line_id=${encodeURIComponent(lineId)}&lang=${lang}`))
}

async function readLookup(res: Response): Promise<LookupResult> {
  const b = await res.json()
  const rows = (Array.isArray(b.results) ? b.results : []) as Record<string, unknown>[]
  const prov = (b.provenance ?? {}) as Record<string, unknown>
  const tr = (b.translation ?? null) as Record<string, unknown> | null
  return {
    note: str(b.note),
    dataset: str(b.dataset) || null,
    source: {
      title: str(prov.dataset_title),
      publisher: str(prov.publisher),
      url: str(prov.source_url) || null,
      fetchedAt: str(prov.fetched_at) || null,
    },
    translationNotice: tr ? str(tr.notice) : '',
    matches: rows.map((r) => {
      const risk = (r.risk ?? null) as Record<string, unknown> | null
      return {
        line_id: str(r.line_id) || null,
        address: str(r.address),
        lat: typeof r.lat === 'number' ? r.lat : null,
        lon: typeof r.lon === 'number' ? r.lon : null,
        classification: str(r.classification),
        classificationLabel: str(r.classification_label) || str(r.classification),
        plainLanguage: str(r.plain_language),
        nextSteps: (Array.isArray(r.next_steps) ? r.next_steps : []).map(toStep),
        risk:
          risk && typeof risk.p_lead === 'number'
            ? {
                p_lead: risk.p_lead,
                p_low: Number(risk.p_low ?? risk.p_lead),
                p_high: Number(risk.p_high ?? risk.p_lead),
                tier: str(risk.tier),
                tierLabel: str(risk.tier_label),
              }
            : null,
      }
    }),
  }
}

export interface Letter {
  subject: string
  body: string
  cites: { text: string; url: string | null }[]
  translationNotice: string
}

export async function makeLetter(req: { address: string; utility_name?: string; requester_role: 'owner' | 'renter'; lang: 'en' | 'es' }): Promise<Letter> {
  const res = await request('/letter', json(req))
  const b = await res.json()
  const cites = (Array.isArray(b.cites) ? b.cites : []).map((c: unknown) => {
    const o = (c ?? {}) as Record<string, unknown>
    return { text: [str(o.citation), str(o.title)].filter(Boolean).join(', '), url: str(o.source_url) || null }
  })
  const tr = (b.translation ?? null) as Record<string, unknown> | null
  return { subject: str(b.subject), body: str(b.body), cites, translationNotice: tr ? str(tr.notice) : '' }
}

export interface EvalSplit {
  n_test: number
  n_lead_or_grr: number
  prevalence: number
  n_streets: number
  description: string
}
export interface Evaluation {
  basis: string
  n_lines: number
  n_known: number
  splits: Record<string, EvalSplit>
  /** metrics.model.<method>.<scope>.<measure> and metrics.<baseline>.<scope>.<measure> */
  metrics: Record<string, unknown>
  /** Same tree as metrics, with [low, high] intervals. */
  ci: Record<string, unknown>
  ci_method: string
  caveats: string[]
  as_of: string
}

/** Real data accuracy report for the ranking, computed by the service on recorded Norfolk materials. */
export async function getEvaluation(): Promise<Evaluation> {
  const res = await request('/evaluation')
  const b = await res.json()
  if (!b || typeof b.metrics !== 'object' || typeof b.splits !== 'object') throw new Error('The report has an unexpected shape.')
  return {
    basis: str(b.basis),
    n_lines: Number(b.n_lines ?? 0),
    n_known: Number(b.n_known ?? 0),
    splits: b.splits,
    metrics: b.metrics,
    ci: b.ci ?? {},
    ci_method: str(b.ci_method),
    caveats: Array.isArray(b.caveats) ? b.caveats.filter((c: unknown): c is string => typeof c === 'string') : [],
    as_of: str(b.as_of),
  }
}

export interface FairBand {
  band: string
  range: [number, number] | null
  n_lines: number
  n_unknown: number
  unknown_share: number | null
  unknown_share_ci: [number, number] | null
  n_top_tier: number
  top_tier_share_of_unknown: number | null
  top_tier_share_ci: [number, number] | null
  recorded_lead_share_of_known: number | null
  reported: boolean
}
export interface FairAxis {
  axis: string
  bands: FairBand[]
}
export interface Fairness {
  dataset_title: string
  source_url: string
  as_of: string
  method: string
  flag_rule: string
  demographic: { tested: boolean; reason: string }
  reading: string
  misuse: string[]
  axes: FairAxis[]
  flagged: string[]
  note: string
}

/** Area fairness check, computed by the service from the real Norfolk inventory. */
export async function getFairness(): Promise<Fairness> {
  const res = await request('/fairness')
  const b = await res.json()
  const strs = (v: unknown) => (Array.isArray(v) ? v.filter((x): x is string => typeof x === 'string') : [])
  const dg = (b.demographic_fairness ?? {}) as Record<string, unknown>
  return {
    dataset_title: str(b.dataset_title),
    source_url: str(b.source_url),
    as_of: str(b.as_of),
    method: str(b.method),
    flag_rule: str(b.flag_rule),
    demographic: { tested: dg.tested === true, reason: str(dg.reason) },
    reading: str(b.reading),
    misuse: strs(b.misuse_plan),
    axes: Array.isArray(b.axes) ? b.axes : [],
    flagged: strs(b.flagged),
    note: str(b.note),
  }
}

/** The CSV template header, read from the service so the column list is never retyped. */
export async function getTemplateColumns(): Promise<string[]> {
  const res = await request('/template.csv')
  const first = (await res.text()).split(/\r?\n/)[0] ?? ''
  return first.split(',').map((c) => c.trim()).filter(Boolean)
}
