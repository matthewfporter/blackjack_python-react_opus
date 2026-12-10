import { useCallback, useEffect, useState } from 'react'
import { ApiError, gameApi } from '../api/client'
import type { GameRecord } from '../api/types'

interface Loaded {
  key: string
  records: GameRecord[]
  error: string | null
}

/**
 * One player's history. Reloads when the name changes, when refreshKey changes (e.g. after a
 * round), when the window regains focus, and on refresh().
 */
export function useHistory(player: string, refreshKey: number = 0) {
  const [version, setVersion] = useState(0)
  const [loaded, setLoaded] = useState<Loaded | null>(null)
  const requestKey = `${player}\u0000${refreshKey}\u0000${version}`

  useEffect(() => {
    let cancelled = false
    gameApi.history(player).then(
      (records) => {
        if (!cancelled) setLoaded({ key: requestKey, records, error: null })
      },
      (err: unknown) => {
        if (cancelled) return
        const error = err instanceof ApiError ? err.message : 'Could not load history'
        setLoaded((prev) => ({ key: requestKey, records: prev?.records ?? [], error }))
      },
    )
    return () => {
      cancelled = true
    }
  }, [player, requestKey])

  useEffect(() => {
    const onFocus = () => setVersion((v) => v + 1)
    window.addEventListener('focus', onFocus)
    return () => window.removeEventListener('focus', onFocus)
  }, [])

  const refresh = useCallback(() => setVersion((v) => v + 1), [])

  // Never show another player's records while a new name is loading.
  const forThisPlayer = loaded !== null && loaded.key.startsWith(`${player}\u0000`)
  return {
    records: forThisPlayer ? loaded.records : [],
    error: forThisPlayer ? loaded.error : null,
    loading: loaded?.key !== requestKey,
    refresh,
  }
}
