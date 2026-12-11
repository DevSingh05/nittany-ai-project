import type { Inventory, Material, RiskScore, ServiceLine } from './types'

export type Bucket = 'lead' | 'grr' | 'non_lead' | 'unknown'

/** Same precedence the API uses for its counts: lead, then galvanized, then unknown, then not lead. */
export function bucketOf(line: Pick<ServiceLine, 'utility_side' | 'customer_side'>): Bucket {
  const sides: Material[] = [line.utility_side, line.customer_side]
  if (sides.includes('lead')) return 'lead'
  if (sides.includes('galvanized_requiring_replacement')) return 'grr'
  if (sides.includes('unknown')) return 'unknown'
  return 'non_lead'
}

/** Whole days from today to an ISO date, using local calendar days. Negative means past. */
export function daysUntil(iso: string, now = new Date()): number {
  const [y, m, d] = iso.split('-').map(Number)
  const due = Date.UTC(y, m - 1, d)
  const today = Date.UTC(now.getFullYear(), now.getMonth(), now.getDate())
  return Math.round((due - today) / 86_400_000)
}

export function formatDate(iso: string): string {
  const [y, m, d] = iso.split('-').map(Number)
  return new Intl.DateTimeFormat('en-US', { dateStyle: 'long', timeZone: 'UTC' }).format(new Date(Date.UTC(y, m - 1, d)))
}

export function formatDateTime(iso: string): string {
  const t = new Date(iso)
  if (Number.isNaN(t.getTime())) return iso
  return new Intl.DateTimeFormat('en-US', { dateStyle: 'medium', timeStyle: 'short' }).format(t)
}

export const pct = (p: number, digits = 0) => (p * 100).toFixed(digits)

/** Lowercase, drop punctuation, collapse spaces. Common street suffix spellings are folded together. */
export function normalize(s: string): string {
  return s
    .toLowerCase()
    .replace(/[.,#]/g, ' ')
    .replace(/\bstreet\b/g, 'st')
    .replace(/\bavenue\b/g, 'ave')
    .replace(/\broad\b/g, 'rd')
    .replace(/\bdrive\b/g, 'dr')
    .replace(/\blane\b/g, 'ln')
    .replace(/\s+/g, ' ')
    .trim()
}

export interface Match {
  line: ServiceLine
}

/** Every query word must appear in the address. Matches that start with the query rank first. */
export function searchLines(lines: ServiceLine[], query: string): ServiceLine[] {
  const q = normalize(query)
  if (q.length < 2) return []
  const words = q.split(' ')
  const hits: { line: ServiceLine; score: number }[] = []
  for (const line of lines) {
    const a = normalize(line.address)
    if (!words.every((w) => a.includes(w))) continue
    const score = a.startsWith(q) ? 0 : a.includes(q) ? 1 : 2
    hits.push({ line, score: line.is_school_or_childcare ? score - 0.5 : score })
  }
  hits.sort((x, y) => x.score - y.score || x.line.address.localeCompare(y.line.address, 'en', { numeric: true }))
  return hits.map((h) => h.line)
}

export function splitAddress(address: string): { number: number | null; street: string } {
  // Child care entries may read "Elm Elementary, 1 Elm St". Use the part after the last comma.
  const tail = address.includes(',') ? address.slice(address.lastIndexOf(',') + 1).trim() : address.trim()
  const m = tail.match(/^(\d+)[A-Za-z]?\s+(.+)$/)
  return m ? { number: Number(m[1]), street: m[2] } : { number: null, street: tail }
}

export interface StreetGroup {
  street: string
  lines: { line: ServiceLine; score?: RiskScore; above: boolean }[]
}

export function groupByStreet(inv: Inventory, scores: RiskScore[]): StreetGroup[] {
  const byId = new Map(scores.map((s) => [s.line_id, s]))
  const groups = new Map<string, StreetGroup>()
  for (const line of inv.lines) {
    const { number, street } = splitAddress(line.address)
    const g = groups.get(street) ?? { street, lines: [] }
    g.lines.push({ line, score: byId.get(line.line_id), above: number === null ? true : number % 2 === 1 })
    groups.set(street, g)
  }
  const out = [...groups.values()]
  for (const g of out) {
    g.lines.sort(
      (a, b) => (splitAddress(a.line.address).number ?? 0) - (splitAddress(b.line.address).number ?? 0),
    )
  }
  out.sort((a, b) => b.lines.length - a.lines.length || a.street.localeCompare(b.street))
  return out
}

export function download(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}
