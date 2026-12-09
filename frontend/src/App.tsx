import { useState } from 'react'
import './App.css'
import { BetControls } from './components/BetControls'
import { HandView } from './components/HandView'
import { HistoryPanel } from './components/HistoryPanel'
import { OutcomeBanner, SplitOutcomeBanner } from './components/OutcomeBanner'
import { formatAmount } from './format'
import { useBlackjack } from './hooks/useBlackjack'
import { useHistory } from './hooks/useHistory'

export default function App() {
  const history = useHistory()
  const { game, balance, pending, error, inPlay, canSplit, start, hit, stand, split } =
    useBlackjack(history.refresh)
  const [bet, setBet] = useState(10)

  const busy = pending !== null
  const hands = game?.player_hands ?? []
  const isSplit = hands.length > 1
  const finished = game?.status === 'FINISHED'

  return (
    <div className="app">
      <header className="topbar">
        <h1>
          <span aria-hidden="true">♠</span> Blackjack
        </h1>
        <div className="topbar__balance" aria-live="polite">
          <span>Balance</span>
          <strong>{balance === null ? '—' : formatAmount(balance)}</strong>
        </div>
      </header>

      <main className="layout">
        <section className="table" aria-label="Blackjack table">
          <HandView title="Dealer" hand={game?.dealer ?? null} />

          <div className="table__center">
            {finished && game.score_delta !== null && game.outcome ? (
              <OutcomeBanner outcome={game.outcome} delta={game.score_delta} />
            ) : finished && game.score_delta !== null ? (
              <SplitOutcomeBanner delta={game.score_delta} />
            ) : inPlay && game ? (
              <p className="table__hint">
                Bet {formatAmount(game.bet)}.{' '}
                {isSplit && game.active_hand !== null
                  ? `Playing hand ${game.active_hand + 1} of ${hands.length}. Hit or stand?`
                  : canSplit
                    ? 'Hit, stand or split?'
                    : 'Hit or stand?'}
              </p>
            ) : (
              <p className="table__hint">
                Dealer stands on 17 · Blackjack pays 3:2 · Split any pair of equal value
              </p>
            )}
          </div>

          {isSplit ? (
            <div className="player-hands">
              {hands.map((hand, i) => (
                <HandView
                  key={i}
                  title={`Hand ${i + 1}`}
                  hand={hand}
                  active={inPlay && game?.active_hand === i}
                  inactive={inPlay && game?.active_hand !== i}
                  result={
                    hand.outcome && hand.score_delta !== null
                      ? { outcome: hand.outcome, delta: hand.score_delta }
                      : undefined
                  }
                />
              ))}
            </div>
          ) : (
            <HandView title="You" hand={hands[0] ?? null} />
          )}

          {error && (
            <p className="table__error" role="alert">
              {error}
            </p>
          )}

          <div className="controls">
            <BetControls bet={bet} onChange={setBet} disabled={inPlay || busy} />
            <div className="actions">
              <button
                type="button"
                className="btn btn--hit"
                onClick={() => void hit()}
                disabled={!inPlay || busy}
              >
                {pending === 'hit' ? 'Hitting…' : 'Hit'}
              </button>
              <button
                type="button"
                className="btn btn--stand"
                onClick={() => void stand()}
                disabled={!inPlay || busy}
              >
                {pending === 'stand' ? 'Standing…' : 'Stand'}
              </button>
              <button
                type="button"
                className="btn btn--split"
                onClick={() => void split()}
                disabled={!canSplit || busy}
                title="Split your pair into two hands; places a second bet of the same size"
              >
                {pending === 'split' ? 'Splitting…' : 'Split'}
              </button>
              <button
                type="button"
                className="btn btn--deal"
                onClick={() => void start(bet)}
                disabled={inPlay || busy}
              >
                {pending === 'start' ? 'Dealing…' : 'New Hand'}
              </button>
            </div>
          </div>
        </section>

        <HistoryPanel
          records={history.records}
          balance={balance}
          loading={history.loading}
          error={history.error}
          onRefresh={history.refresh}
        />
      </main>
    </div>
  )
}
