import { useCallback, useEffect, useState } from 'react'

import { api } from './api'

interface State<T> {
  data: T | null
  loading: boolean
  error: string | null
  reload: () => void
}

/** Minimal GET hook: refetches whenever the path changes (filters live in the path). */
export function useApi<T>(path: string | null): State<T> {
  const [data, setData] = useState<T | null>(null)
  const [loading, setLoading] = useState(path !== null)
  const [error, setError] = useState<string | null>(null)
  const [nonce, setNonce] = useState(0)

  const reload = useCallback(() => setNonce((value) => value + 1), [])

  useEffect(() => {
    if (path === null) {
      setData(null)
      setLoading(false)
      return
    }
    let cancelled = false
    setLoading(true)
    setError(null)
    api
      .get<T>(path)
      .then((result) => {
        if (!cancelled) setData(result)
      })
      .catch((err: Error) => {
        if (!cancelled) setError(err.message)
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [path, nonce])

  return { data, loading, error, reload }
}
