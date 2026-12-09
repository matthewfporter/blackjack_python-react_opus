import type { Hand } from '../api/types'
import { CardBack, PlayingCard } from './PlayingCard'

interface HandViewProps {
  title: string
  hand: Hand | null
}

function scoreText(hand: Hand): string {
  if (hand.hidden_cards > 0) return `${hand.score} + ?`
  return hand.soft && hand.score < 21 ? `Soft ${hand.score}` : String(hand.score)
}

export function HandView({ title, hand }: HandViewProps) {
  const bust = hand !== null && hand.hidden_cards === 0 && hand.score > 21

  return (
    <section className="hand" aria-label={`${title}'s hand`}>
      <header className="hand__header">
        <h2>{title}</h2>
        {hand && (
          <span className={`score-badge ${bust ? 'score-badge--bust' : ''}`} aria-live="polite">
            {bust ? `Bust (${hand.score})` : scoreText(hand)}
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
