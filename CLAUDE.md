# CLAUDE.md

Guidance for Claude Code when working in this repository.

## Project Overview

Single-user Blackjack game, organized as a monorepo:

| Directory   | Stack                                                                 |
|-------------|-----------------------------------------------------------------------|
| `backend/`  | Python 3.12+, FastAPI, uv, SQLAlchemy 2.0+, PostgreSQL                |
| `frontend/` | React 19+, TypeScript, Vite, functional components only               |

## Architecture Rules

- **The backend is the source of truth for all game logic.** Deck shuffling, dealing,
  hit/stand resolution, dealer play, scoring, and score persistence live in `backend/`.
- **The frontend is a thin client.** It renders state returned by the API and sends player
  actions. Never shuffle, deal, or calculate outcomes in the frontend.
- **REST endpoints live under `/api/game/**`:** `POST /start`, `POST /hit`, `POST /stand`,
  `POST /split` (split a starting pair of equal value into two hands),
  `GET /state` (balance plus the current or last round, so a reloaded page can resume) and
  `GET /history` (completed hands, newest first; the two hands of a split round are
  separate rows sharing a `round_id`). `/health` is the only route outside it.
- The dealer's hole card is never sent while a round is in play: the response carries
  `hidden_cards: 1` instead. Keep it that way in any new endpoint.
- The round in progress lives in memory in `GameService` (single user); only finished hands
  are written to the database. Restarting the backend drops an unfinished hand.
- Do not add endpoints outside this prefix without a clear reason.
- Use SQLAlchemy 2.0 style (`Mapped[...]`, `mapped_column`, `select()`), not the legacy 1.x Query API.
- There are no migrations: `init_db()` in `app/database.py` runs SQLAlchemy's
  `Base.metadata.create_all()` on startup, creating any missing tables. It never alters
  existing tables, so after changing a column on an existing model, drop that table (local
  dev only) and restart so it is recreated. New models must be imported in `app/models.py`.
- React: functional components and hooks only — no class components.

## Local Database

| Setting  | Value             |
|----------|-------------------|
| Host     | `localhost`       |
| Port     | `5432`            |
| Database | `blackjack_python` |
| Username | `blackjack_admin` |
| Password | `postgres`        |

Connection URL (local development only):

```
postgresql+psycopg://blackjack_admin:postgres@localhost:5432/blackjack_python
```

`backend/app/config.py` reads it from the `DATABASE_URL` environment variable or
`backend/.env` (not committed; copy `backend/.env.example`), with the value above as the
default. The same file holds `STARTING_BALANCE` (1000) and `CORS_ORIGINS`
(`["http://localhost:5173"]`).

One-time setup:

```bash
createuser -h localhost -p 5432 -P blackjack_admin   # enter password: postgres
createdb -h localhost -p 5432 -O blackjack_admin blackjack_python
```

## Backend (`backend/`)

Layout: `app/game/` (cards, scoring, round rules; no web or DB code), `app/models.py`,
`app/repositories/`, `app/services/`, `app/schemas.py` (Pydantic), `app/routers/game.py`,
`app/main.py` (app, CORS, startup). Tests live in `backend/tests/`.

Managed with [uv](https://docs.astral.sh/uv/). Run all commands from `backend/`.

```bash
cd backend

# Install / sync dependencies (creates .venv)
uv sync

# Run the dev server (http://localhost:8000, docs at /docs); creates missing tables on startup
uv run uvicorn app.main:app --reload --port 8000

# Run tests
uv run pytest
uv run pytest tests/test_engine.py -k "bust"     # single file / test

# Lint and format
uv run ruff check .
uv run ruff format .

# Type check
uv run mypy .
```

Add dependencies with `uv add <pkg>` (or `uv add --dev <pkg>` for dev tools); do not edit
`uv.lock` by hand.

## Frontend (`frontend/`)

React 19, Vite 8, TypeScript 7 (strict). Layout: `src/api/` (fetch client and types that
mirror `backend/app/schemas.py`), `src/hooks/` (`useBlackjack`, `useHistory`),
`src/components/`, `src/App.tsx`. Tests sit next to the code as `*.test.tsx`; shared
fixtures and setup are in `src/test/`.

Run all commands from `frontend/`.

```bash
cd frontend

# Install dependencies
npm install

# Run the dev server (http://localhost:5173)
npm run dev

# Type check and production build (outputs to dist/)
npm run build

# Preview the production build
npm run preview

# Run tests (Vitest + Testing Library, jsdom)
npm test                          # watch mode
npm test -- --run                 # single run
npm test -- --run src/App.test.tsx

# Lint (oxlint)
npm run lint
```

The frontend calls the backend directly (no Vite proxy) at `VITE_API_BASE_URL`, default
`http://localhost:8000` (see `frontend/.env.example`). This works because the backend's CORS
settings allow `http://localhost:5173`; if the frontend runs on another origin, add it to
`CORS_ORIGINS` in the backend.

## Running the Full App Locally

1. Make sure PostgreSQL is running on `localhost:5432` with the `blackjack_python` database.
2. Backend: `cd backend && uv sync && uv run uvicorn app.main:app --reload --port 8000`
3. Frontend (separate terminal): `cd frontend && npm install && npm run dev`
4. Open http://localhost:5173.

## Testing Expectations

- Game logic (shuffling, dealing, hand values including soft/hard aces, busts, blackjack,
  dealer rules, win/lose/push) must have backend unit tests. Make shuffling injectable or
  seedable so tests are deterministic.
- API route tests (`tests/test_game_api.py`) use FastAPI's `TestClient` with dependency
  overrides: an in-memory SQLite database and a `GameService` fed stacked decks
  (`tests/helpers.py`), so they never touch the real Postgres data. Only
  `tests/test_health.py` connects to Postgres, so it must be running for the full suite.
- Frontend tests cover rendering and user interaction with Testing Library; `App.test.tsx`
  mocks `gameApi` with `vi.mock`, so no backend is needed.
- Before considering a change complete, all of these must pass:
  - backend: `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy .`
  - frontend: `npm test -- --run`, `npm run lint`, `npm run build`
