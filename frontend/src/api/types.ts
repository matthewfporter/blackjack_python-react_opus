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

export interface PlayerHand extends Hand {
  bet: number
  /** Set once the round finishes. */
  outcome: Outcome | null
  /** Set once the round finishes. */
  score_delta: number | null
}

export interface GameState {
  status: RoundStatus
  /** Total staked this round (doubles after a split). */
  bet: number
  /** One hand, or two after a split. */
  player_hands: PlayerHand[]
  /** Index into player_hands being played; null once finished. */
  active_hand: number | null
  /** True when the starting two cards have the same value and no split has happened yet. */
  can_split: boolean
  dealer: Hand
  /** Round outcome when not split; after a split see each hand's outcome. */
  outcome: Outcome | null
  /** Total across all hands. */
  score_delta: number | null
  /** Balance after the round once finished, otherwise before it. */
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
  /** Shared by the two hands of a split round; null otherwise. */
  round_id: string | null
  /** 1, or 2 for the second hand of a split. */
  hand_number: number
  created_at: string
}

export interface TableState {
  /** Current balance; before the hand if one is in progress. */
  balance: number
  /** Round in progress, or the last one played since the server started. */
  game: GameState | null
}
