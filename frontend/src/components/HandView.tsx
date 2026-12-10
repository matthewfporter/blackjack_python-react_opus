import type { CSSProperties } from 'react'
import type { Hand, Outcome } from '../api/types'
import { formatDelta } from '../format'
import { CardBack, PlayingCard } from './PlayingCard'

const RESULT_LABEL: Record<Outcome, string> = {
  BLACKJACK: 'Blackjack',
  WIN: 'Win',
  LOSS: 'Loss',
  PUSH: 'Push',
}

interface HandViewProps {
  title: string
  hand: Hand | null
  /** Highlights the hand being played after a split. */
  active?: boolean
  /** Dims a split hand that is waiting or already done. */
  inactive?: boolean
  /** Per-hand result, shown for split hands once the round finishes. */
  result?: { outcome: Outcome; delta: number }
  /** Keep the title for screen readers only (the seat header already shows the name). */
  hideTitle?: boolean
}

/** Overlap cards more as a hand grows, so it always stays on one row. */
function overlapFor(count: number): number {
  if (count <= 2) return -0.25
  if (count === 3) return -0.4
  if (count <= 5) return -0.55
  return -0.68
}

function scoreText(hand: Hand): string {
  if (hand.hidden_cards > 0) return `${hand.score} + ?`
  return hand.soft && hand.score < 21 ? `Soft ${hand.score}` : String(hand.score)
}

export function HandView({
  title,
  hand,
  active = false,
  inactive = false,
  result,
  hideTitle = false,
}: HandViewProps) {
  const cardCount = (hand?.cards.length ?? 0) + (hand?.hidden_cards ?? 0)
  const bust = hand !== null && hand.hidden_cards === 0 && hand.score > 21
  const classes = ['hand', active && 'hand--active', inactive && 'hand--inactive']
    .filter(Boolean)
    .join(' ')

  return (
    <section
      className={classes}
      aria-label={`${title}'s hand`}
      aria-current={active ? 'step' : undefined}
      style={
        {
          '--overlap': overlapFor(cardCount),
          '--count': Math.max(cardCount, 2),
          // Ideal width in card widths: one card plus the visible part of each card after it.
          '--span': 1 + (Math.max(cardCount, 2) - 1) * (1 + overlapFor(cardCount)),
        } as CSSProperties
      }
    >
      <header className="hand__header">
        <h2 className={hideTitle ? 'visually-hidden' : undefined}>{title}</h2>
        {hand && (
          <span className={`score-badge ${bust ? 'score-badge--bust' : ''}`} aria-live="polite">
            {bust ? `Bust (${hand.score})` : scoreText(hand)}
          </span>
        )}
        {result && (
          <span className={`tag tag--${result.outcome.toLowerCase()}`}>
            {RESULT_LABEL[result.outcome]} {formatDelta(result.delta)}
          </span>
        )}
      </header>
      <div className="hand__cards">
        {hand ? (
          <>
            {hand.cards.map((card, i) => (
              <PlayingCard key={`${card.rank}${card.suit}-${i}`} card={card} index={i} />
            ))}
            {Array.from({ length: hand.hidden_cards }, (_, i) => (
              <CardBack key={`hidden-${i}`} index={hand.cards.length + i} />
            ))}
          </>
        ) : (
          <>
            <div className="card card--placeholder" aria-hidden="true" />
            <div className="card card--placeholder" aria-hidden="true" />
          </>
        )}
      </div>
    </section>
  )
}
