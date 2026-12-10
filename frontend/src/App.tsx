import { useCallback, useState } from 'react'
import './App.css'
import { HandView } from './components/HandView'
import { HistoryColumn } from './components/HistoryColumn'
import { NameForm } from './components/NameForm'
import { SetupScreen } from './components/SetupScreen'
import { TableSeat } from './components/TableSeat'
import { useBlackjack } from './hooks/useBlackjack'
import { MAX_PLAYERS, loadSavedNames, sameName, saveNames } from './players'

const DEFAULT_BET = 10

export default function App() {
  const [names, setNamesState] = useState<string[]>(loadSavedNames)
  const [bets, setBets] = useState<number[]>(() => Array(MAX_PLAYERS).fill(DEFAULT_BET))
  const [refreshKey, setRefreshKey] = useState(0)
  const [addingPlayer, setAddingPlayer] = useState(false)
  const [historyOpen, setHistoryOpen] = useState(false)

  const setNames = useCallback((next: string[]) => {
    setNamesState(next)
    saveNames(next)
  }, [])

  const { game, pending, error, inPlay, canSplit, start, hit, stand, split } = useBlackjack({
    onRoundFinished: useCallback(() => setRefreshKey((k) => k + 1), []),
    onRoundInProgress: setNames,
  })

  if (names.length === 0 && !inPlay) {
    return (
      <div className="app">
        <header className="topbar">
          <Title />
        </header>
        <SetupScreen onStart={setNames} />
      </div>
    )
  }

  const busy = pending !== null
  const activeSeat = inPlay && game?.active_seat != null ? game.seats[game.active_seat] : null
  const activeHand = game?.active_hand ?? 0
  const seatCount = names.length + (names.length < MAX_PLAYERS && !inPlay ? 1 : 0)

  return (
    <div className="app app--table">
      <header className="topbar">
        <Title />
        <button
          type="button"
          className="btn btn--small btn--ghost history-toggle"
          aria-expanded={historyOpen}
          aria-controls="history-column"
          onClick={() => setHistoryOpen((open) => !open)}
        >
          History
        </button>
      </header>

      <main className="layout">
        <section className="table" aria-label="Blackjack table">
          <HandView title="Dealer" hand={game?.dealer ?? null} />

          <div className="table__bar">
            <p className="table__hint" aria-live="polite">
              {activeSeat ? (
                <>
                  <strong>{activeSeat.name}'s turn</strong>
                  {activeSeat.hands.length > 1 &&
                    ` · hand ${activeHand + 1} of ${activeSeat.hands.length}`}
                  . {canSplit ? 'Hit, stand or split?' : 'Hit or stand?'}
                </>
              ) : game?.status === 'FINISHED' ? (
                'Round over. Set your bets and deal again.'
              ) : (
                'Dealer stands on 17 · Blackjack pays 3:2 · Split any pair of equal value'
              )}
            </p>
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
                onClick={() => void start(names.map((name, i) => ({ name, bet: bets[i] })))}
                disabled={inPlay || busy || addingPlayer}
              >
                {pending === 'start' ? 'Dealing…' : 'New Hand'}
              </button>
            </div>
            {error && (
              <p className="table__error" role="alert">
                {error}
              </p>
            )}
          </div>

          <div className={`seats seats--${seatCount}`}>
            {names.map((name, i) => (
              <TableSeat
                key={i}
                index={i}
                name={name}
                otherNames={names.filter((_, j) => j !== i)}
                roundSeat={game?.seats.find((s) => sameName(s.name, name)) ?? null}
                inPlay={inPlay}
                activeHand={inPlay && game?.active_seat === i ? game.active_hand : null}
                bet={bets[i]}
                onBetChange={(bet) => setBets((prev) => prev.map((b, j) => (j === i ? bet : b)))}
                locked={inPlay || busy}
                refreshKey={refreshKey}
                onRename={(next) => setNames(names.map((n, j) => (j === i ? next : n)))}
                onLeave={
                  names.length > 1
                    ? () => {
                        setNames(names.filter((_, j) => j !== i))
                        setBets((prev) => [...prev.filter((_, j) => j !== i), DEFAULT_BET])
                      }
                    : undefined
                }
              />
            ))}

            {names.length < MAX_PLAYERS && !inPlay && (
              <div className="seat seat--empty">
                {addingPlayer ? (
                  <NameForm
                    label={`Player ${names.length + 1} name`}
                    taken={names}
                    submitLabel="Join"
                    onSubmit={(name) => {
                      setNames([...names, name])
                      setAddingPlayer(false)
                    }}
                    onCancel={() => setAddingPlayer(false)}
                  />
                ) : (
                  <button
                    type="button"
                    className="btn btn--ghost"
                    onClick={() => setAddingPlayer(true)}
                    disabled={busy}
                  >
                    Add player {names.length + 1}
                  </button>
                )}
              </div>
            )}
          </div>
        </section>

        <HistoryColumn
          names={names}
          refreshKey={refreshKey}
          open={historyOpen}
          onClose={() => setHistoryOpen(false)}
        />
      </main>
    </div>
  )
}

function Title() {
  return (
    <h1>
      <span aria-hidden="true">♠</span> Blackjack
    </h1>
  )
}
