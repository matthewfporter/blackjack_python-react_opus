import type { GameRecord, GameState, PlayerSummary, SeatRequest, TableState } from './types'

const API_ORIGIN = (import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000').replace(/\/$/, '')
const GAME_URL = `${API_ORIGIN}/api/game`

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

/** FastAPI errors are {detail: string} or, for validation errors, {detail: [{msg}, ...]}. */
function describeError(body: unknown, fallback: string): string {
  if (body && typeof body === 'object' && 'detail' in body) {
    const { detail } = body as { detail: unknown }
    if (typeof detail === 'string') return detail
    if (Array.isArray(detail)) {
      return detail
        .map((item) => (item && typeof item === 'object' && 'msg' in item ? String(item.msg) : ''))
        .filter(Boolean)
        .join('; ')
    }
  }
  return fallback
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(`${GAME_URL}${path}`, {
      ...init,
      headers: { 'Content-Type': 'application/json', ...init?.headers },
    })
  } catch {
    throw new ApiError(0, `Can't reach the game server at ${API_ORIGIN}. Is the backend running?`)
  }

  const body: unknown = await response.json().catch(() => null)
  if (!response.ok) {
    throw new ApiError(response.status, describeError(body, `Request failed (${response.status})`))
  }
  return body as T
}

export const gameApi = {
  state: () => request<TableState>('/state'),
  start: (seats: SeatRequest[]) =>
    request<GameState>('/start', { method: 'POST', body: JSON.stringify({ seats }) }),
  hit: () => request<GameState>('/hit', { method: 'POST' }),
  stand: () => request<GameState>('/stand', { method: 'POST' }),
  split: () => request<GameState>('/split', { method: 'POST' }),
  player: (name: string) => request<PlayerSummary>(`/players/${encodeURIComponent(name)}`),
  history: (player: string, limit = 50) =>
    request<GameRecord[]>(`/history?player=${encodeURIComponent(player)}&limit=${limit}`),
}
