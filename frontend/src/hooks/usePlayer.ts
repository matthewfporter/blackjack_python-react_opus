import { useEffect, useState } from 'react'
import { ApiError, gameApi } from '../api/client'
import type { PlayerSummary } from '../api/types'

interface Loaded {
  key: string
  player: PlayerSummary | null
  error: string | null
}

/** A player's stored name and balance. Reloads when the name or refreshKey changes. */
export function usePlayer(name: string, refreshKey: number = 0) {
  const [loaded, setLoaded] = useState<Loaded | null>(null)
  const requestKey = `${name}\u0000${refreshKey}`

  useEffect(() => {
    let cancelled = false
    gameApi.player(name).then(
      (player) => {
        if (!cancelled) setLoaded({ key: requestKey, player, error: null })
      },
      (err: unknown) => {
        if (cancelled) return
        const error = err instanceof ApiError ? err.message : 'Could not load player'
        setLoaded({ key: requestKey, player: null, error })
      },
    )
    return () => {
      cancelled = true
    }
  }, [name, requestKey])

  const forThisPlayer = loaded !== null && loaded.key.startsWith(`${name}\u0000`)
  return {
    player: forThisPlayer ? loaded.player : null,
    error: forThisPlayer ? loaded.error : null,
  }
}
