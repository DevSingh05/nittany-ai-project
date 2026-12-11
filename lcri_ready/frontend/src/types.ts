// Mirrors lcri_ready/schemas.py. The API is the source of truth.
export type Material = 'lead' | 'galvanized_requiring_replacement' | 'non_lead' | 'unknown'
export type Provenance = 'synthetic' | 'system_supplied' | 'public_record'
export type RiskTier = 'tier_1_inspect_first' | 'tier_2_inspect_soon' | 'tier_3_standard_monitoring'
export type FindingStatus =
  | 'met'
  | 'due'
  | 'overdue'
  | 'not_applicable'
  | 'needs_info'
  | 'unverified_rule'

export interface WaterSystem {
  pws_id: string
  name: string
  county?: string | null
  population_served: number
  provenance: Provenance
}

export interface ServiceLine {
  line_id: string
  address: string
  utility_side: Material
  customer_side: Material
  year_built?: number | null
  install_year?: number | null
  verified: boolean
  is_school_or_childcare: boolean
  source?: string | null
}

export interface Inventory {
  system: WaterSystem
  lines: ServiceLine[]
}

export interface Factor {
  feature: string
  contribution: number
  note: string
}

export interface RiskScore {
  line_id: string
  p_lead: number
  p_low: number
  p_high: number
  tier: RiskTier
  top_factors: Factor[]
  caveat: string
}

export interface Finding {
  rule_id: string
  title: string
  status: FindingStatus
  due_date?: string | null
  detail: string
  citation: string
  source_url?: string | null
  verified: boolean
  action?: string | null
}

export interface ComplianceReport {
  pws_id: string
  as_of: string
  provenance: Provenance
  counts: Record<string, number>
  percent_unknown: number
  findings: Finding[]
  disclaimer: string
}

export interface Problem {
  row: number | null
  line_id: string | null
  message: string
}

export interface Summary {
  counts: Record<string, number>
  percent_unknown: number
}

/** What the app holds once data is loaded. Metadata is optional because older endpoints omit it. */
export interface Loaded {
  inventory: Inventory
  stub: boolean
  provenance: Provenance
  /** Short label for where the data came from, as reported by the API. */
  sourceLabel: string | null
  sourceUrl: string | null
  /** True when the service loaded only part of a larger inventory. */
  truncated: boolean
  totalLines: number | null
  /** ISO time the data was fetched or loaded. For a sample or upload this is the load time in this browser. */
  fetchedAt: string
  /** True when fetchedAt came from the API rather than from this browser. */
  fetchedAtFromApi: boolean
}

export interface DatasetInfo {
  id: string
  name: string
  description: string | null
  sourceUrl: string | null
  rowCount: number | null
  provenance: Provenance | null
}
