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
