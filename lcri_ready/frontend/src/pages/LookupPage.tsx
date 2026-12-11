import { Lookup } from '../Lookup'
import { useData$ } from '../Layout'

export function LookupPage() {
  return <Lookup data={useData$()} />
}
