import { useCallback, useMemo } from 'react'
import { useSearchParams } from 'react-router-dom'

/** Multi-value filter params; names match the API query parameters exactly. */
export const MULTI_FILTER_KEYS = [
  'project_ids',
  'program_ids',
  'employee_ids',
  'application_service_names',
  'business_units',
  'divisions',
  'regions',
  'cost_centers',
  'teams',
  'managers',
  'work_types',
  'sub_work_types',
  'emp_types',
  'employment_types',
  'task_names',
] as const

export type MultiFilterKey = (typeof MULTI_FILTER_KEYS)[number]

export const SINGLE_FILTER_KEYS = ['date_from', 'date_to'] as const
export type SingleFilterKey = (typeof SINGLE_FILTER_KEYS)[number]

const ALL_KEYS: string[] = [...MULTI_FILTER_KEYS, ...SINGLE_FILTER_KEYS]

export function filterParamsFrom(params: URLSearchParams): URLSearchParams {
  const out = new URLSearchParams()
  for (const key of ALL_KEYS) {
    for (const value of params.getAll(key)) {
      if (value !== '') out.append(key, value)
    }
  }
  return out
}

export function filterSearch(params: URLSearchParams): string {
  const query = filterParamsFrom(params).toString()
  return query ? `?${query}` : ''
}

export function withFilters(path: string, params: URLSearchParams): string {
  const query = filterParamsFrom(params).toString()
  if (!query) return path
  return `${path}${path.includes('?') ? '&' : '?'}${query}`
}

export interface FilterState {
  params: URLSearchParams
  /** Query string (with leading `?`) carrying only the active filters. */
  search: string
  values: (key: MultiFilterKey) => string[]
  single: (key: SingleFilterKey) => string
  setMulti: (key: MultiFilterKey, values: string[]) => void
  setSingle: (key: SingleFilterKey, value: string) => void
  clear: () => void
  activeCount: number
}

export function useFilters(): FilterState {
  const [searchParams, setSearchParams] = useSearchParams()

  const values = useCallback(
    (key: MultiFilterKey) => searchParams.getAll(key).filter((value) => value !== ''),
    [searchParams],
  )
  const single = useCallback(
    (key: SingleFilterKey) => searchParams.get(key) ?? '',
    [searchParams],
  )

  const setMulti = useCallback(
    (key: MultiFilterKey, next: string[]) => {
      const updated = new URLSearchParams(searchParams)
      updated.delete(key)
      for (const value of next) if (value !== '') updated.append(key, value)
      setSearchParams(updated, { replace: false })
    },
    [searchParams, setSearchParams],
  )

  const setSingle = useCallback(
    (key: SingleFilterKey, value: string) => {
      const updated = new URLSearchParams(searchParams)
      if (value) updated.set(key, value)
      else updated.delete(key)
      setSearchParams(updated, { replace: false })
    },
    [searchParams, setSearchParams],
  )

  const clear = useCallback(() => {
    const updated = new URLSearchParams(searchParams)
    for (const key of ALL_KEYS) updated.delete(key)
    setSearchParams(updated, { replace: false })
  }, [searchParams, setSearchParams])

  const activeCount = useMemo(() => {
    let count = 0
    for (const key of ALL_KEYS) count += searchParams.getAll(key).filter(Boolean).length
    return count
  }, [searchParams])

  return {
    params: searchParams,
    search: filterSearch(searchParams),
    values,
    single,
    setMulti,
    setSingle,
    clear,
    activeCount,
  }
}
