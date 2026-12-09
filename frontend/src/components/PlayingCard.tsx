import type { Card, Suit } from '../api/types'

const SUIT_SYMBOL: Record<Suit, string> = { C: '♣', D: '♦', H: '♥', S: '♠' }
const SUIT_NAME: Record<Suit, string> = { C: 'Clubs', D: 'Diamonds', H: 'Hearts', S: 'Spades' }
const RANK_NAME: Record<string, string> = { A: 'Ace', K: 'King', Q: 'Queen', J: 'Jack' }

function cardLabel({ rank, suit }: Card): string {
  return `${RANK_NAME[rank] ?? rank} of ${SUIT_NAME[suit]}`
}

export function PlayingCard({ card, index = 0 }: { card: Card; index?: number }) {
  const red = card.suit === 'H' || card.suit === 'D'
  const symbol = SUIT_SYMBOL[card.suit]
  return (
    <div
      className={`card ${red ? 'card--red' : 'card--black'}`}
      style={{ animationDelay: `${index * 80}ms` }}
      role="img"
      aria-label={cardLabel(card)}
    >
      <span className="card__corner card__corner--top" aria-hidden="true">
        {card.rank}
        <br />
        {symbol}
      </span>
      <span className="card__pip" aria-hidden="true">
        {symbol}
      </span>
      <span className="card__corner card__corner--bottom" aria-hidden="true">
        {card.rank}
        <br />
        {symbol}
      </span>
    </div>
  )
}

export function CardBack({ index = 0 }: { index?: number }) {
  return (
    <div
      className="card card--back"
      style={{ animationDelay: `${index * 80}ms` }}
      role="img"
      aria-label="Face-down card"
    />
  )
}
