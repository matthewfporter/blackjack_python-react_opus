import type { Card, GameRecord, GameState, Hand, PlayerHand } from '../api/types'

/** "10H" -> {rank: "10", suit: "H"} */
export const card = (code: string): Card => ({
  rank: code.slice(0, -1),
  suit: code.slice(-1) as Card['suit'],
})

export const hand = (codes: string[], score: number, extra: Partial<Hand> = {}): Hand => ({
  cards: codes.map(card),
  hidden_cards: 0,
  soft: false,
  score,
  ...extra,
})

export const playerHand = (
  codes: string[],
  score: number,
  extra: Partial<PlayerHand> = {},
): PlayerHand => ({
  ...hand(codes, score),
  bet: 10,
  outcome: null,
  score_delta: null,
  ...extra,
})

export const inPlayState = (overrides: Partial<GameState> = {}): GameState => ({
  status: 'PLAYER_TURN',
  bet: 10,
  player_hands: [playerHand(['10S', '6D'], 16)],
  active_hand: 0,
  can_split: false,
  dealer: hand(['9H'], 9, { hidden_cards: 1 }),
  outcome: null,
  score_delta: null,
  balance: 1000,
  ...overrides,
})

export const finishedState = (overrides: Partial<GameState> = {}): GameState => ({
  status: 'FINISHED',
  bet: 10,
  player_hands: [playerHand(['10S', '8D'], 18, { outcome: 'WIN', score_delta: 10 })],
  active_hand: null,
  can_split: false,
  dealer: hand(['10H', '6C', 'KS'], 26),
  outcome: 'WIN',
  score_delta: 10,
  balance: 1010,
  ...overrides,
})

export const record = (overrides: Partial<GameRecord> = {}): GameRecord => ({
  id: 1,
  player_hand: ['10S', '8D'],
  dealer_hand: ['10H', '6C', 'KS'],
  player_score: 18,
  dealer_score: 26,
  outcome: 'WIN',
  bet: 10,
  score_delta: 10,
  balance: 1010,
  round_id: null,
  hand_number: 1,
  created_at: '2026-12-09T12:00:00Z',
  ...overrides,
})
