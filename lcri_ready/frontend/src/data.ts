import { useCallback, useEffect, useState } from 'react'
import * as api from './api'
import { getPaHeadline, getPaViolations, type Figure, type PaViolations } from './api-extra'
import type { ComplianceReport, DatasetInfo, Loaded, RiskScore } from './types'

export const SAMPLE_ID = 'sample'

export interface Pa {
  status: 'working' | 'ready' | 'error'
  data: PaViolations | null
  error: string | null
}

export interface Analysis {
  status: 'idle' | 'working' | 'ready' | 'error'
  report: ComplianceReport | null
  scores: RiskScore[]
  stub: boolean
  error: string | null
  asOf: string
}
const idle: Analysis = { status: 'idle', report: null, scores: [], stub: false, error: null, asOf: '' }

/** Holds the one inventory the whole app is working with, and the datasets the service offers. */
export function useData() {
  const [loaded, setLoaded] = useState<Loaded | null>(null)
  const [datasetId, setDatasetId] = useState<string>(SAMPLE_ID)
  const [datasets, setDatasets] = useState<DatasetInfo[]>([])
  const [busy, setBusy] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [analysis, setAnalysis] = useState<Analysis>(idle)
  const [headline, setHeadline] = useState<{ status: 'working' | 'ready' | 'error'; figures: Figure[]; error: string | null }>({ status: 'working', figures: [], error: null })
  const [pa, setPa] = useState<Pa>({ status: 'working', data: null, error: null })

  const select = useCallback(async (id: string) => {
    setBusy(true)
    setError(null)
    try {
      const next = id === SAMPLE_ID ? await api.getSample() : await api.loadDataset(id)
      setLoaded(next)
      setDatasetId(id)
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Something went wrong.')
    } finally {
      setBusy(false)
    }
  }, [])

  useEffect(() => {
    void select(SAMPLE_ID)
    api
      .listDatasets()
      .then(setDatasets)
      .catch(() => setDatasets([]))
  }, [select])

  useEffect(() => {
    getPaHeadline()
      .then((h) => setHeadline({ status: 'ready', figures: h.figures, error: null }))
      .catch((e: unknown) =>
        setHeadline({ status: 'error', figures: [], error: e instanceof Error ? e.message : 'Something went wrong.' }),
      )
    getPaViolations()
      .then((data) => setPa({ status: 'ready', data, error: null }))
      .catch((e: unknown) =>
        setPa({ status: 'error', data: null, error: e instanceof Error ? e.message : 'Something went wrong.' }),
      )
  }, [])

  /** Use an inventory that arrived some other way, such as an upload. */
  const adopt = useCallback((next: Loaded) => {
    setLoaded(next)
    setDatasetId('upload')
    setError(null)
  }, [])

  // Whenever the inventory changes, ask the service for the rules report and the inspection ranking.
  useEffect(() => {
    if (!loaded) return
    let live = true
    const asOf = api.today()
    setAnalysis({ ...idle, status: 'working', asOf })
    Promise.all([api.getCompliance(loaded.inventory, asOf), api.getRisk(loaded.inventory)])
      .then(([c, r]) => {
        if (live)
          setAnalysis({ status: 'ready', report: c.report, scores: r.scores, stub: c.stub || r.stub, error: null, asOf })
      })
      .catch((e: unknown) => {
        if (live)
          setAnalysis({ ...idle, status: 'error', asOf, error: e instanceof Error ? e.message : 'Something went wrong.' })
      })
    return () => {
      live = false
    }
  }, [loaded])

  return { headline, pa, analysis, loaded, datasetId, datasets, busy, error, select, adopt }
}

export type Data = ReturnType<typeof useData>
