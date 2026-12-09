import { useState } from 'react'
import './App.css'
import { BetControls } from './components/BetControls'
import { HandView } from './components/HandView'
import { HistoryPanel } from './components/HistoryPanel'
import { OutcomeBanner } from './components/OutcomeBanner'
import { formatAmount } from './format'
import { useBlackjack } from './hooks/useBlackjack'
import { useHistory } from './hooks/useHistory'

export default function App() {
  const history = useHistory()
  const { game, balance, pending, error, inPlay, start, hit, stand } = useBlackjack(history.refresh)
  const [bet, setBet] = useState(10)

  const busy = pending !== null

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
            {game?.status === 'FINISHED' && game.outcome && game.score_delta !== null ? (
              <OutcomeBanner outcome={game.outcome} delta={game.score_delta} />
            ) : inPlay && game ? (
              <p className="table__hint">
                Bet {formatAmount(game.bet)}. Hit or stand?
              </p>
            ) : (
              <p className="table__hint">Dealer stands on 17 · Blackjack pays 3:2</p>
            )}
          </div>

          <HandView title="You" hand={game?.player ?? null} />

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
