import type { GameRecord, Outcome } from '../api/types'
import { formatAmount, formatDelta, formatTime } from '../format'

const OUTCOME_LABEL: Record<Outcome, string> = {
  BLACKJACK: 'Blackjack',
  WIN: 'Win',
  LOSS: 'Loss',
  PUSH: 'Push',
}

/** "10H" -> "10♥" */
const SUITS: Record<string, string> = { C: '♣', D: '♦', H: '♥', S: '♠' }
const shortCard = (code: string) => `${code.slice(0, -1)}${SUITS[code.slice(-1)] ?? ''}`

interface HistoryPanelProps {
  records: GameRecord[]
  balance: number | null
  loading: boolean
  error: string | null
  onRefresh: () => void
}

export function HistoryPanel({ records, balance, loading, error, onRefresh }: HistoryPanelProps) {
  const wins = records.filter((r) => r.outcome === 'WIN' || r.outcome === 'BLACKJACK').length

  return (
    <aside className="history" aria-labelledby="history-title">
      <header className="history__header">
        <h2 id="history-title">Score History</h2>
        <button type="button" className="link-button" onClick={onRefresh} disabled={loading}>
          {loading ? 'Loading…' : 'Refresh'}
        </button>
      </header>

      <dl className="history__stats">
        <div>
          <dt>Balance</dt>
          <dd className="history__balance">{balance === null ? '—' : formatAmount(balance)}</dd>
        </div>
        <div>
          <dt>Hands</dt>
          <dd>{records.length}</dd>
        </div>
        <div>
          <dt>Won</dt>
          <dd>{records.length ? `${Math.round((wins / records.length) * 100)}%` : '—'}</dd>
        </div>
      </dl>

      {error && (
        <p className="history__error" role="alert">
          {error}
        </p>
      )}

      {!error && records.length === 0 && !loading && (
        <p className="history__empty">No hands played yet.</p>
      )}

      {records.length > 0 && (
        <ol className="history__list">
          {records.map((r) => (
            <li key={r.id} className="history__item">
              <div className="history__item-top">
                <span className={`tag tag--${r.outcome.toLowerCase()}`}>
                  {OUTCOME_LABEL[r.outcome]}
                </span>
                <span
                  className={`delta ${r.score_delta > 0 ? 'delta--up' : r.score_delta < 0 ? 'delta--down' : ''}`}
                >
                  {formatDelta(r.score_delta)}
                </span>
              </div>
              <div className="history__hands">
                <span title="Your hand">
                  You {r.player_score}: {r.player_hand.map(shortCard).join(' ')}
                </span>
                <span title="Dealer's hand">
                  Dealer {r.dealer_score}: {r.dealer_hand.map(shortCard).join(' ')}
                </span>
              </div>
              <div className="history__meta">
                <span>Bet {formatAmount(r.bet)}</span>
                <span>Balance {formatAmount(r.balance)}</span>
                <time dateTime={r.created_at}>{formatTime(r.created_at)}</time>
              </div>
            </li>
          ))}
        </ol>
      )}
    </aside>
  )
}
