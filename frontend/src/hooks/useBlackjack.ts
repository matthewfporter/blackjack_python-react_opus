import { useCallback, useEffect, useState } from 'react'
import { ApiError, gameApi } from '../api/client'
import type { GameState } from '../api/types'

type Action = 'start' | 'hit' | 'stand' | 'split'

const messageOf = (err: unknown) => (err instanceof ApiError ? err.message : 'Something went wrong')

/**
 * Game state as reported by the backend. The browser never deals or scores:
 * it sends actions and renders whatever the server returns.
 */
export function useBlackjack(onRoundFinished: () => void) {
  const [game, setGame] = useState<GameState | null>(null)
  const [balance, setBalance] = useState<number | null>(null)
  const [pending, setPending] = useState<Action | null>(null)
  const [error, setError] = useState<string | null>(null)

  const applyTableState = useCallback(async () => {
    const table = await gameApi.state()
    setGame(table.game)
    setBalance(table.balance)
  }, [])

  // Restore the server's table on load, including a hand left in progress.
  useEffect(() => {
    let cancelled = false
    gameApi.state().then(
      (table) => {
        if (cancelled) return
        setGame(table.game)
        setBalance(table.balance)
      },
      (err: unknown) => {
        if (!cancelled) setError(messageOf(err))
      },
    )
    return () => {
      cancelled = true
    }
  }, [])

  const run = useCallback(
    async (action: Action, call: () => Promise<GameState>) => {
      setPending(action)
      setError(null)
      try {
        const next = await call()
        setGame(next)
        setBalance(next.balance)
        if (next.status === 'FINISHED') onRoundFinished()
      } catch (err) {
        setError(messageOf(err))
        // 409: the server's round differs from what this page shows (e.g. another tab). Resync.
        if (err instanceof ApiError && err.status === 409) {
          await applyTableState().catch(() => undefined)
        }
      } finally {
        setPending(null)
      }
    },
    [onRoundFinished, applyTableState],
  )

  return {
    game,
    balance,
    pending,
    error,
    inPlay: game?.status === 'PLAYER_TURN',
    canSplit: game?.status === 'PLAYER_TURN' && game.can_split,
    start: (bet: number) => run('start', () => gameApi.start(bet)),
    hit: () => run('hit', gameApi.hit),
    stand: () => run('stand', gameApi.stand),
    split: () => run('split', gameApi.split),
  }
}
