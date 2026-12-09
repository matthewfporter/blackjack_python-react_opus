// Mirrors the Pydantic schemas in backend/app/schemas.py.

export type Suit = 'C' | 'D' | 'H' | 'S'
export type Outcome = 'WIN' | 'LOSS' | 'PUSH' | 'BLACKJACK'
export type RoundStatus = 'PLAYER_TURN' | 'FINISHED'

export interface Card {
  rank: string
  suit: Suit
}

export interface Hand {
  /** Face-up cards only. */
  cards: Card[]
  /** Face-down cards (the dealer's hole card while the round is in play). */
  hidden_cards: number
  /** Total of the face-up cards. */
  score: number
  soft: boolean
}

export interface GameState {
  status: RoundStatus
  bet: number
  player: Hand
  dealer: Hand
  outcome: Outcome | null
  score_delta: number | null
  /** Balance after the hand once finished, otherwise before it. */
  balance: number
}

export interface GameRecord {
  id: number
  /** Card codes such as "AS" or "10H". */
  player_hand: string[]
  dealer_hand: string[]
  player_score: number
  dealer_score: number
  outcome: Outcome
  bet: number
  score_delta: number
  balance: number
  created_at: string
}

export interface TableState {
  /** Current balance; before the hand if one is in progress. */
  balance: number
  /** Round in progress, or the last one played since the server started. */
  game: GameState | null
}
