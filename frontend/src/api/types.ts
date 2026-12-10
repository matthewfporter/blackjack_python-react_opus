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

/** One player's place at the table for a round. */
export interface Seat {
  name: string
  /** Total staked by this player (doubles after a split). */
  bet: number
  /** After this round if finished, otherwise before it. */
  balance: number
  /** One hand, or two after a split. */
  hands: PlayerHand[]
  /** Seat outcome when not split; after a split see each hand's outcome. */
  outcome: Outcome | null
  /** Total across this seat's hands, once finished. */
  score_delta: number | null
}

export interface GameState {
  status: RoundStatus
  /** Played in order: seat 0, then seat 1. */
  seats: Seat[]
  /** Whose turn; null once finished. */
  active_seat: number | null
  /** Index into the active seat's hands; null once finished. */
  active_hand: number | null
  /** Whether the seat whose turn it is may split its starting pair. */
  can_split: boolean
  dealer: Hand
}

/** GET /api/game/players/{name}. Names never played have exists: false and the starting balance. */
export interface PlayerSummary {
  name: string
  balance: number
  exists: boolean
}

export interface SeatRequest {
  name: string
  bet: number
}

export interface GameRecord {
  id: number
  player_name: string
  /** Card codes such as "AS" or "10H". */
  player_hand: string[]
  dealer_hand: string[]
  player_score: number
  dealer_score: number
  outcome: Outcome
  bet: number
  score_delta: number
  balance: number
  /** Shared by every hand dealt in one round; null on older rows. */
  round_id: string | null
  /** 1, or 2 for the second hand of a split. */
  hand_number: number
  created_at: string
}

export interface TableState {
  /** Round in progress, or the last one played since the server started. */
  game: GameState | null
}
