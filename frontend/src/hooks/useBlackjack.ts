import { useCallback, useEffect, useState } from 'react'
import { ApiError, gameApi } from '../api/client'
import type { GameState, SeatRequest } from '../api/types'

type Action = 'start' | 'hit' | 'stand' | 'split'

const messageOf = (err: unknown) => (err instanceof ApiError ? err.message : 'Something went wrong')

interface Callbacks {
  /** A round just finished: balances and histories should reload. */
  onRoundFinished: () => void
  /** The server has a round in progress (e.g. after a reload): seat these players. */
  onRoundInProgress: (names: string[]) => void
}

/**
 * Table state as reported by the backend. The browser never deals or scores:
 * it sends actions and renders whatever the server returns.
 */
export function useBlackjack({ onRoundFinished, onRoundInProgress }: Callbacks) {
  const [game, setGame] = useState<GameState | null>(null)
  const [pending, setPending] = useState<Action | null>(null)
  const [error, setError] = useState<string | null>(null)

  const applyGame = useCallback(
    (next: GameState | null) => {
      setGame(next)
      if (next?.status === 'PLAYER_TURN') onRoundInProgress(next.seats.map((s) => s.name))
    },
    [onRoundInProgress],
  )

  // Restore the server's table on load, including a round left in progress.
  useEffect(() => {
    let cancelled = false
    gameApi.state().then(
      (table) => {
        if (!cancelled) applyGame(table.game)
      },
      (err: unknown) => {
        if (!cancelled) setError(messageOf(err))
      },
    )
    return () => {
      cancelled = true
    }
  }, [applyGame])

  const run = useCallback(
    async (action: Action, call: () => Promise<GameState>) => {
      setPending(action)
      setError(null)
      try {
        const next = await call()
        setGame(next)
        if (next.status === 'FINISHED') onRoundFinished()
      } catch (err) {
        setError(messageOf(err))
        // 409: the server's round differs from what this page shows (e.g. another tab). Resync.
        if (err instanceof ApiError && err.status === 409) {
          await gameApi
            .state()
            .then((table) => applyGame(table.game))
            .catch(() => undefined)
        }
      } finally {
        setPending(null)
      }
    },
    [onRoundFinished, applyGame],
  )

  const inPlay = game?.status === 'PLAYER_TURN'
  return {
    game,
    pending,
    error,
    inPlay,
    canSplit: inPlay && game.can_split,
    start: (seats: SeatRequest[]) => run('start', () => gameApi.start(seats)),
    hit: () => run('hit', gameApi.hit),
    stand: () => run('stand', gameApi.stand),
    split: () => run('split', gameApi.split),
  }
}
