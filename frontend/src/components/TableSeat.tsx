import { useState } from 'react'
import type { Seat } from '../api/types'
import { formatAmount } from '../format'
import { usePlayer } from '../hooks/usePlayer'
import { BetControls } from './BetControls'
import { HandView } from './HandView'
import { NameForm } from './NameForm'
import { SeatResult } from './OutcomeBanner'

interface TableSeatProps {
  index: number
  /** The seated player's name. */
  name: string
  /** Other seated players' names, which this player can't switch to. */
  otherNames: string[]
  /** This player's seat in the round on the table, if they were in it. */
  roundSeat: Seat | null
  inPlay: boolean
  /** Index of the hand being played if it's this player's turn, otherwise null. */
  activeHand: number | null
  bet: number
  onBetChange: (bet: number) => void
  /** True while a round is in play or a request is pending. */
  locked: boolean
  /** Bumped after each round so the balance reloads. */
  refreshKey: number
  onRename: (name: string) => void
  onLeave?: () => void
}

/**
 * Everything one player needs while playing, in one place on the table: name, balance, bet,
 * whose turn it is, their cards and their result.
 */
export function TableSeat({
  index,
  name,
  otherNames,
  roundSeat,
  inPlay,
  activeHand,
  bet,
  onBetChange,
  locked,
  refreshKey,
  onRename,
  onLeave,
}: TableSeatProps) {
  const [renaming, setRenaming] = useState(false)
  const { player, error } = usePlayer(name, refreshKey)
  const displayName = player?.name ?? name
  // The round's figure is current the moment a round ends; the lookup catches up after.
  const balance = roundSeat?.balance ?? player?.balance ?? null
  const myTurn = inPlay && activeHand !== null
  const inRound = inPlay && roundSeat !== null
  const hands = roundSeat?.hands ?? []
  const split = hands.length > 1
  const finished = !inPlay && roundSeat !== null && roundSeat.score_delta !== null

  const classes = ['seat', myTurn && 'seat--active', inPlay && !myTurn && 'seat--waiting']
    .filter(Boolean)
    .join(' ')

  return (
    <section
      className={classes}
      aria-label={`Player ${index + 1}: ${displayName}`}
      aria-current={myTurn ? 'true' : undefined}
    >
      <header className="seat__header">
        <div className="seat__who">
          <h2 className="seat__name">{displayName}</h2>
          {myTurn && <span className="tag tag--turn">Turn</span>}
          {player && !player.exists && <span className="tag tag--new">New</span>}
          {finished && <SeatResult seat={roundSeat} />}
        </div>
        <div className="seat__money">
          <span className="seat__balance">
            <span className="seat__label">Balance</span>{' '}
            <strong>{balance === null ? '—' : formatAmount(balance)}</strong>
          </span>
          {inRound && (
            <span className="seat__bet">
              <span className="seat__label">Bet</span> {formatAmount(roundSeat.bet)}
            </span>
          )}
        </div>
      </header>

      {error && (
        <p className="seat__error" role="alert">
          {error}
        </p>
      )}

      {!inPlay &&
        (renaming && !locked ? (
          <NameForm
            label={`New name for player ${index + 1}`}
            initial={displayName}
            taken={otherNames}
            submitLabel="Switch"
            onSubmit={(next) => {
              setRenaming(false)
              onRename(next)
            }}
            onCancel={() => setRenaming(false)}
          />
        ) : (
          <div className="seat__controls">
            <BetControls
              bet={bet}
              onChange={onBetChange}
              disabled={locked}
              owner={displayName}
              compact
            />
            <div className="seat__links">
              <button
                type="button"
                className="link-button"
                onClick={() => setRenaming(true)}
                disabled={locked}
                aria-label={`Change name for player ${index + 1}`}
              >
                Rename
              </button>
              {onLeave && (
                <button
                  type="button"
                  className="link-button"
                  onClick={onLeave}
                  disabled={locked}
                  aria-label={`Remove player ${index + 1}`}
                >
                  Leave
                </button>
              )}
            </div>
          </div>
        ))}

      <div className={split ? 'seat__hands seat__hands--split' : 'seat__hands'}>
        {hands.length === 0 ? (
          <HandView title={displayName} hand={null} hideTitle />
        ) : (
          hands.map((hand, i) => (
            <HandView
              key={i}
              title={split ? `${displayName} hand ${i + 1}` : displayName}
              hideTitle={!split}
              hand={hand}
              active={split && myTurn && activeHand === i}
              inactive={split && inPlay && !(myTurn && activeHand === i)}
              result={
                split && hand.outcome && hand.score_delta !== null
                  ? { outcome: hand.outcome, delta: hand.score_delta }
                  : undefined
              }
            />
          ))
        )}
      </div>
    </section>
  )
}
