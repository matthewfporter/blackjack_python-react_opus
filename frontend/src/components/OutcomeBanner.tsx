import type { Outcome, Seat } from '../api/types'
import { formatDelta } from '../format'

const MESSAGES: Record<Outcome, string> = {
  BLACKJACK: 'Blackjack!',
  WIN: 'Win',
  LOSS: 'Loss',
  PUSH: 'Push',
}

function label(seat: Seat): string {
  if (seat.outcome) return MESSAGES[seat.outcome]
  // Split: each hand settled separately (shown on the hands), so give the combined result.
  const delta = seat.score_delta ?? 0
  return delta > 0 ? 'Split: ahead' : delta < 0 ? 'Split: behind' : 'Split: even'
}

function tone(seat: Seat): string {
  if (seat.outcome === 'BLACKJACK') return 'blackjack'
  const delta = seat.score_delta ?? 0
  return delta > 0 ? 'win' : delta < 0 ? 'loss' : 'push'
}

/** A seat's result for the finished round, shown in the seat itself. */
export function SeatResult({ seat }: { seat: Seat }) {
  return (
    <span className={`seat-result outcome--${tone(seat)}`} role="status">
      <strong>{label(seat)}</strong> <span>{formatDelta(seat.score_delta ?? 0)}</span>
    </span>
  )
}
