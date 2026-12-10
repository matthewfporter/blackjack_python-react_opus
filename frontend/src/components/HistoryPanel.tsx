import { useId } from 'react'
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

const deltaClass = (delta: number) =>
  `delta ${delta > 0 ? 'delta--up' : delta < 0 ? 'delta--down' : ''}`

/**
 * Records arrive newest first, for one player. Hands from the same deal share a round_id, so
 * a split shows up as two adjacent rows with the same round_id: gather them into one entry,
 * ordered hand 1 then hand 2.
 */
function groupRounds(records: GameRecord[]): GameRecord[][] {
  const rounds: GameRecord[][] = []
  for (const record of records) {
    const last = rounds.at(-1)
    if (record.round_id !== null && last && last[0].round_id === record.round_id) {
      last.push(record)
    } else {
      rounds.push([record])
    }
  }
  return rounds.map((round) => [...round].sort((a, b) => a.hand_number - b.hand_number))
}

interface HistoryPanelProps {
  title?: string
  records: GameRecord[]
  balance: number | null
  loading: boolean
  error: string | null
  onRefresh: () => void
}

export function HistoryPanel({
  title = 'Score History',
  records,
  balance,
  loading,
  error,
  onRefresh,
}: HistoryPanelProps) {
  const titleId = useId()
  const wins = records.filter((r) => r.outcome === 'WIN' || r.outcome === 'BLACKJACK').length

  return (
    <section className="history" aria-labelledby={titleId}>
      <header className="history__header">
        <h3 id={titleId}>{title}</h3>
        <button
          type="button"
          className="link-button"
          onClick={onRefresh}
          disabled={loading}
          aria-label={`Refresh ${title}`}
        >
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
          {groupRounds(records).map((round) => {
            const latest = round[round.length - 1]
            const split = round.length > 1
            const total = round.reduce((sum, r) => sum + r.score_delta, 0)
            return (
              <li key={round[0].id} className="history__item">
                <div className="history__item-top">
                  {split ? (
                    <span className="tag tag--split">Split</span>
                  ) : (
                    <span className={`tag tag--${latest.outcome.toLowerCase()}`}>
                      {OUTCOME_LABEL[latest.outcome]}
                    </span>
                  )}
                  <span className={deltaClass(total)}>{formatDelta(total)}</span>
                </div>
                <div className="history__hands">
                  {round.map((r) => (
                    <span key={r.id} title={split ? `Hand ${r.hand_number}` : 'Your hand'}>
                      {split ? `Hand ${r.hand_number} ` : 'You '}
                      {r.player_score}: {r.player_hand.map(shortCard).join(' ')}
                      {split && (
                        <>
                          {' '}
                          <span className={`tag tag--${r.outcome.toLowerCase()}`}>
                            {OUTCOME_LABEL[r.outcome]}
                          </span>{' '}
                          <span className={deltaClass(r.score_delta)}>
                            {formatDelta(r.score_delta)}
                          </span>
                        </>
                      )}
                    </span>
                  ))}
                  <span title="Dealer's hand">
                    Dealer {latest.dealer_score}: {latest.dealer_hand.map(shortCard).join(' ')}
                  </span>
                </div>
                <div className="history__meta">
                  <span>Bet {formatAmount(round.reduce((sum, r) => sum + r.bet, 0))}</span>
                  <span>Balance {formatAmount(latest.balance)}</span>
                  <time dateTime={latest.created_at}>{formatTime(latest.created_at)}</time>
                </div>
              </li>
            )
          })}
        </ol>
      )}
    </section>
  )
}
