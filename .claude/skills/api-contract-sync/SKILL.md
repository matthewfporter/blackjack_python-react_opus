---
name: api-contract-sync
description: Keeps the FastAPI backend (backend/app/schemas.py, app/routers/game.py) and the React client (frontend/src/api/types.ts, client.ts) in sync. Use whenever an /api/game endpoint, request/response schema, enum (Outcome, RoundStatus, Suit), bet limit, CORS origin or API URL is added or changed on either side. Preloaded by both the python-backend-dev and react-frontend-dev agents.
---

# API contract sync

The backend defines the contract; the frontend mirrors it by hand (there is no code
generation). Any change on one side needs the matching change on the other, in the same
piece of work. `CLAUDE.md` is the source of truth if it disagrees with this file.

## Contract map

**Endpoints** (`backend/app/routers/game.py` ↔ `frontend/src/api/client.ts` `gameApi`)

| Endpoint | Request | Response | `gameApi` |
|----------|---------|----------|-----------|
| `POST /api/game/start` | `StartGameRequest {seats: [{name, bet}]}` (1–2 seats, names unique ignoring case) | `GameStateOut` | `start(seats)` |
| `POST /api/game/hit` | none | `GameStateOut` | `hit()` |
| `POST /api/game/stand` | none | `GameStateOut` | `stand()` |
| `POST /api/game/split` | none | `GameStateOut` (409 if the hand can't be split) | `split()` |
| `GET /api/game/state` | none | `TableStateOut` | `state()` |
| `GET /api/game/players/{name}` | name in the path | `PlayerOut` | `player(name)` |
| `GET /api/game/history?player=&limit=&offset=` | player name (all players if omitted), limit 1–200 (default 50), offset ≥ 0 | `list[GameRecordOut]` | `history(player, limit)` |

Errors: 409 `{detail: string}` for wrong-state actions (no round / round in progress),
422 `{detail: [{msg}, ...]}` for validation. `client.ts` `describeError` handles both, and
`useBlackjack` resyncs via `state()` on 409.

**Types** (`backend/app/schemas.py`, `backend/app/game/` ↔ `frontend/src/api/types.ts`)

| Backend | Frontend | Fields |
|---------|----------|--------|
| `CardOut` | `Card` | `rank: str`, `suit: "C" \| "D" \| "H" \| "S"` |
| `HandOut` | `Hand` | `cards`, `hidden_cards`, `score`, `soft` |
| `PlayerHandOut` | `PlayerHand` | `Hand` fields + `bet`, `outcome \| null`, `score_delta \| null` |
| `SeatRequest` | `SeatRequest` | `name` (1–30 chars after trimming), `bet` |
| `SeatOut` | `Seat` | `name`, `bet` (total), `balance`, `hands` (1 or 2), `outcome \| null` (null when split), `score_delta \| null` (total) |
| `GameStateOut` | `GameState` | `status`, `seats` (1 or 2), `active_seat \| null`, `active_hand \| null`, `can_split` (active seat), `dealer` |
| `TableStateOut` | `TableState` | `game: GameState \| null` |
| `PlayerOut` | `PlayerSummary` | `name`, `balance`, `exists` |
| `GameRecordOut` | `GameRecord` | `id`, `player_name`, `player_hand`, `dealer_hand` (card codes), `player_score`, `dealer_score`, `outcome`, `bet`, `score_delta`, `balance`, `round_id \| null` (UUID string, shared by every hand in one round), `hand_number`, `created_at` (ISO string) |
| `Outcome` (`engine.py`) | `Outcome` | `WIN`, `LOSS`, `PUSH`, `BLACKJACK` |
| `RoundStatus` (`engine.py`) | `RoundStatus` | `PLAYER_TURN`, `FINISHED` |
| `Suit` (`cards.py`) | `Suit` | `C`, `D`, `H`, `S` |

**Other shared values**

| Value | Backend | Frontend |
|-------|---------|----------|
| Bet limits 1–10,000 | `SeatRequest.bet` `gt=0, le=10_000` | `BetControls.tsx` `MIN_BET`, `MAX_BET` |
| Name rules (trim, 1–30 chars, match ignoring case) | `app/players.py` | `src/players.ts` |
| Seats per round (max 2) | `schemas.py` `MAX_SEATS` | `players.ts` `MAX_PLAYERS` |
| Backend URL | uvicorn on port 8000 | `VITE_API_BASE_URL`, default `http://localhost:8000` |
| Frontend origin | `CORS_ORIGINS` in `app/config.py` (`http://localhost:5173`) | Vite dev server port 5173 |
| Outcome labels | `Outcome` values | `OutcomeBanner.tsx` `MESSAGES`, `HistoryPanel.tsx` `OUTCOME_LABEL`, `.tag--*` / `.outcome--*` CSS |

## Invariants (never break)

- [ ] While `status == "PLAYER_TURN"`, `dealer.cards` holds only the up card and
      `dealer.hidden_cards == 1`. No field may leak the hole card.
- [ ] The frontend never computes outcomes, payouts or balances; `score` and `soft` come from
      the API.
- [ ] Field names stay snake_case on both sides (no aliasing).

## Checklist: changing the contract

Who does what: backend files are changed by the **python-backend-dev** agent; frontend files
by the **react-frontend-dev** agent. An agent that cannot finish the other side must say
exactly what is still needed, using the steps below, instead of reporting the change as done.

Backend (from `backend/`):
1. [ ] Change `app/schemas.py` and/or the route in `app/routers/game.py`; any response
       carrying a round goes through `_view()` in `app/services/game_service.py`.
2. [ ] Prefer additive changes (new optional fields with defaults) so older clients keep
       working; call out any breaking rename or removal.
3. [ ] Update `tests/test_game_api.py` for the new shape.
4. [ ] `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy .`.

Frontend (from `frontend/`):
5. [ ] Mirror every change in `src/api/types.ts` (optional backend field → `?:` or `| null`
       matching what the API sends).
6. [ ] Add or change the `gameApi` method in `src/api/client.ts`.
7. [ ] Update fixtures in `src/test/fixtures.ts`, the mocked `gameApi` in `src/App.test.tsx`
       (add new methods to the `vi.mock` factory), and affected component tests.
8. [ ] For a new `Outcome`: add it to `MESSAGES`, `OUTCOME_LABEL` and CSS classes;
       `Record<Outcome, string>` makes `tsc` fail until you do.
9. [ ] `npm test -- --run`, `npm run lint`, `npm run build`.

Both:
10. [ ] Update the endpoint list in `CLAUDE.md` if endpoints changed.
11. [ ] Optional live check with both servers running (read-only):
        `curl -s localhost:8000/api/game/state` and
        `curl -s localhost:8000/api/game/history?limit=1`, then compare against `types.ts`.
        Don't call `start`/`hit`/`stand` against the real server just to test; that writes
        real history.

## Checklist: auditing for drift

1. [ ] Compare each row of the type table field by field (`schemas.py` vs `types.ts`).
2. [ ] Compare enum members in `engine.py`/`cards.py` against `types.ts` unions.
3. [ ] Compare routes in `routers/game.py` against `gameApi` methods.
4. [ ] Compare bet limits and CORS origin/port as in the shared-values table.
5. [ ] Report every mismatch with file and line, and which side should change.
