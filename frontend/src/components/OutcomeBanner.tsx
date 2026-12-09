import type { Outcome } from '../api/types'
import { formatDelta } from '../format'

const MESSAGES: Record<Outcome, string> = {
  BLACKJACK: 'Blackjack!',
  WIN: 'You win',
  LOSS: 'Dealer wins',
  PUSH: 'Push',
}

export function OutcomeBanner({ outcome, delta }: { outcome: Outcome; delta: number }) {
  return (
    <div className={`outcome outcome--${outcome.toLowerCase()}`} role="status">
      <strong>{MESSAGES[outcome]}</strong>
      <span>{formatDelta(delta)}</span>
    </div>
  )
}

/** Result of a split round: each hand settles separately, so show the combined change. */
export function SplitOutcomeBanner({ delta }: { delta: number }) {
  const tone = delta > 0 ? 'win' : delta < 0 ? 'loss' : 'push'
  const message = delta > 0 ? 'Split: you come out ahead' : delta < 0 ? 'Split: dealer comes out ahead' : 'Split: even'
  return (
    <div className={`outcome outcome--${tone}`} role="status">
      <strong>{message}</strong>
      <span>{formatDelta(delta)}</span>
    </div>
  )
}
