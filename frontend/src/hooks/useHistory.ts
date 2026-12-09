import { useCallback, useEffect, useState } from 'react'
import { ApiError, gameApi } from '../api/client'
import type { GameRecord } from '../api/types'

export function useHistory() {
  const [records, setRecords] = useState<GameRecord[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  // Bumping this re-runs the fetch effect.
  const [version, setVersion] = useState(0)

  useEffect(() => {
    let cancelled = false
    gameApi
      .history()
      .then(
        (data) => {
          if (cancelled) return
          setRecords(data)
          setError(null)
        },
        (err: unknown) => {
          if (!cancelled) setError(err instanceof ApiError ? err.message : 'Could not load history')
        },
      )
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [version])

  useEffect(() => {
    // Pick up changes made elsewhere (another tab, curl) when the window regains focus.
    const onFocus = () => setVersion((v) => v + 1)
    window.addEventListener('focus', onFocus)
    return () => window.removeEventListener('focus', onFocus)
  }, [])

  const refresh = useCallback(() => {
    setLoading(true)
    setVersion((v) => v + 1)
  }, [])

  return { records, loading, error, refresh }
}
