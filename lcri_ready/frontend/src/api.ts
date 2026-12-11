import type {
  ComplianceReport,
  DatasetInfo,
  Inventory,
  Loaded,
  Problem,
  Provenance,
  RiskScore,
  Summary,
} from './types'

const BASE = '/api/lcri'

/** An error whose message is written for a person to read. */
export class ApiError extends Error {
  status: number
  constructor(message: string, status: number) {
    super(message)
    this.status = status
  }
}

export async function request(path: string, init?: RequestInit): Promise<Response> {
  let res: Response
  try {
    res = await fetch(BASE + path, init)
  } catch {
    throw new ApiError('Could not reach the LCRI-Ready service. Check that it is running.', 0)
  }
  if (!res.ok) {
    let detail = ''
    try {
      const body = await res.json()
      detail = typeof body?.detail === 'string' ? body.detail : ''
    } catch {
      /* body was not JSON */
    }
    if (res.status === 404) throw new ApiError(detail || 'This part of the service is not available yet.', 404)
    if (res.status === 503) throw new ApiError(detail || 'The service is not ready right now. Try again shortly.', 503)
    throw new ApiError(detail || `The service answered with an error (${res.status}).`, res.status)
  }
  return res
}

export const json = (body: unknown): RequestInit => ({
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(body),
})

function asProvenance(v: unknown, fallback: Provenance): Provenance {
  return v === 'synthetic' || v === 'system_supplied' || v === 'public_record' ? v : fallback
}

/** Normalise any inventory-bearing response into the shape the app uses. */
export function toLoaded(data: Record<string, unknown>, loadedAt = new Date()): Loaded {
  const inventory = data.inventory as Inventory
  const ds = (data.dataset ?? {}) as Record<string, unknown>
  const str = (v: unknown) => (typeof v === 'string' && v ? v : undefined)
  const apiTime = str(data.fetched_at) ?? str(ds.fetched_at)
  const title = str(ds.title) ?? str(ds.name)
  const publisher = str(ds.publisher)
  const total = typeof data.total_lines === 'number' ? data.total_lines : null
  return {
    inventory,
    stub: data.stub === true,
    provenance: asProvenance(data.provenance ?? ds.provenance, inventory.system.provenance),
    sourceLabel: title ? (publisher ? `${title}, ${publisher}` : title) : null,
    sourceUrl: str(ds.source_url) ?? null,
    fetchedAt: apiTime ?? loadedAt.toISOString(),
    fetchedAtFromApi: Boolean(apiTime),
    truncated: data.inventory_truncated === true,
    totalLines: total,
  }
}

export async function health(): Promise<boolean> {
  const res = await request('/health')
  const body = await res.json()
  return body?.ok === true
}

export async function getSample(n = 200): Promise<Loaded> {
  const res = await request(`/sample?n=${n}`)
  return toLoaded(await res.json())
}

/** Returns an empty list when the datasets endpoint is not there yet. */
export async function listDatasets(): Promise<DatasetInfo[]> {
  try {
    const res = await request('/datasets')
    const body = await res.json()
    const rows: unknown[] = Array.isArray(body) ? body : Array.isArray(body?.datasets) ? body.datasets : []
    return rows
      .map((r) => r as Record<string, unknown>)
      .filter((r) => typeof r.id === 'string')
      .map((r) => ({
        id: r.id as string,
        name: typeof r.title === 'string' ? r.title : typeof r.name === 'string' ? r.name : (r.id as string),
        description: typeof r.note === 'string' ? r.note : typeof r.description === 'string' ? r.description : null,
        sourceUrl: typeof r.source_url === 'string' ? r.source_url : null,
        pwsId: typeof r.pws_id === 'string' ? r.pws_id : null,
        state: typeof r.state === 'string' ? r.state : null,
        rowCount: typeof r.row_count === 'number' ? r.row_count : null,
        provenance:
          r.provenance === 'synthetic' || r.provenance === 'system_supplied' || r.provenance === 'public_record'
            ? (r.provenance as Provenance)
            : null,
      }))
  } catch (e) {
    if (e instanceof ApiError && (e.status === 404 || e.status === 503 || e.status === 405)) return []
    throw e
  }
}

export async function loadDataset(id: string): Promise<Loaded> {
  const res = await request(`/datasets/${encodeURIComponent(id)}/load`, { method: 'POST' })
  const body = await res.json()
  if (!body?.inventory) throw new ApiError('The dataset did not return an inventory.', 502)
  return toLoaded(body)
}

export interface ValidateResult {
  ok: boolean
  summary: Summary
  problems: Problem[]
  rowsRead: number
  rowsRejected: number
  loaded: Loaded
}

export async function validateCsv(text: string): Promise<ValidateResult> {
  const res = await request('/inventory/validate', {
    method: 'POST',
    headers: { 'Content-Type': 'text/csv' },
    body: text,
  })
  const body = await res.json()
  return {
    ok: body.ok === true,
    summary: body.summary,
    problems: body.problems ?? [],
    rowsRead: body.rows_read ?? body.inventory.lines.length,
    rowsRejected: body.rows_rejected ?? (body.problems ?? []).length,
    loaded: toLoaded({ ...body, stub: false }),
  }
}

export async function getRisk(inv: Inventory): Promise<{ scores: RiskScore[]; stub: boolean }> {
  const res = await request('/risk', json(inv))
  const body = await res.json()
  return { scores: body.scores, stub: body.stub === true }
}

export async function getCompliance(
  inv: Inventory,
  asOf: string,
): Promise<{ report: ComplianceReport; stub: boolean }> {
  const res = await request('/compliance', json({ inventory: inv, as_of: asOf }))
  const body = await res.json()
  return { report: body.report, stub: body.stub === true }
}

export async function downloadExport(
  kind: 'risk' | 'findings',
  inv: Inventory,
  asOf: string,
): Promise<{ blob: Blob; filename: string }> {
  const path = kind === 'risk' ? '/export/risk.csv' : '/export/findings.csv'
  const res = await request(path, json(kind === 'risk' ? inv : { inventory: inv, as_of: asOf }))
  return {
    blob: await res.blob(),
    filename: kind === 'risk' ? 'inspection_priority.csv' : 'compliance_checklist.csv',
  }
}

export const templateUrl = `${BASE}/template.csv`

/** Local calendar date as YYYY-MM-DD. */
export function today(): string {
  const d = new Date()
  const p = (n: number) => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`
}
