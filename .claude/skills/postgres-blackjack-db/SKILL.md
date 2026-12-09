---
name: postgres-blackjack-db
description: Working with the local PostgreSQL database blackjack_python (localhost:5432, user blackjack_admin) - connecting, inspecting game_records, read-only query recipes, checking balance integrity, backups, and the safe procedure for schema changes and resets (there are no migrations; create_all never alters tables). Use for any database question, connection error, data check or table change. Preloaded by the postgres-dba agent.
---

# Postgres: blackjack_python

Local development database only. `CLAUDE.md` is the source of truth if it disagrees with
this file.

## Connection

| Setting | Value |
|---------|-------|
| Host / port | `localhost:5432` |
| Database | `blackjack_python` |
| User / password | `blackjack_admin` / `postgres` |
| App URL | `postgresql+psycopg://blackjack_admin:postgres@localhost:5432/blackjack_python` (`DATABASE_URL`, read by `backend/app/config.py`) |

```bash
pg_isready -h localhost -p 5432
export PGPASSWORD=postgres
psql -h localhost -p 5432 -U blackjack_admin -d blackjack_python
```

Use `psql -c "..."` for one-off commands. Never send these credentials to an external service.

## Schema (from `backend/app/models.py`; check the file for the current version)

Table `game_records`, one row per finished hand. A split round writes two rows, in order,
sharing a `round_id`. The hand in progress is never in the database; it lives in backend
memory.

| Column | Type | Notes |
|--------|------|-------|
| `id` | integer PK | insertion order |
| `player_hand`, `dealer_hand` | json | arrays of card codes, e.g. `["AS","10H"]` |
| `player_score`, `dealer_score` | integer | final totals |
| `outcome` | enum `game_outcome` | `WIN`, `LOSS`, `PUSH`, `BLACKJACK` |
| `bet` | integer | 1–10,000 |
| `score_delta` | integer | change from this hand |
| `balance` | integer | running balance after this hand |
| `round_id` | uuid, nullable | set only for split rounds; both hands share it |
| `hand_number` | smallint, not null, default 1 | 1, or 2 for the second hand of a split |
| `created_at` | timestamptz, default `now()` | indexed |

Tables are created by `init_db()` (`Base.metadata.create_all()`) when the backend starts.
There is no Alembic. `create_all()` creates missing tables and enums but **never alters**
existing ones.

## Read-only recipes

```sql
\d game_records
\dT+ game_outcome
SELECT balance FROM game_records ORDER BY id DESC LIMIT 1;           -- current balance
SELECT id, outcome, bet, score_delta, balance, created_at
  FROM game_records ORDER BY id DESC LIMIT 20;                         -- recent hands
SELECT outcome, count(*), sum(score_delta) FROM game_records GROUP BY outcome;
```

Balance integrity (should return no rows; the first row should equal
`STARTING_BALANCE` (1000) + its `score_delta`):

```sql
SELECT id, balance, score_delta, prev_balance
FROM (SELECT id, balance, score_delta,
             lag(balance) OVER (ORDER BY id) AS prev_balance
      FROM game_records) t
WHERE prev_balance IS NOT NULL AND balance <> prev_balance + score_delta;
```

Payout integrity (should return no rows):

```sql
SELECT id, outcome, bet, score_delta FROM game_records
WHERE score_delta <> CASE outcome WHEN 'WIN' THEN bet WHEN 'LOSS' THEN -bet
                                  WHEN 'PUSH' THEN 0 WHEN 'BLACKJACK' THEN (bet * 3) / 2 END;
```

## Hook: destructive statements are blocked for Claude

`.claude/hooks/guard-postgres-history.sh` (PreToolUse) rejects any Bash command or code edit
containing `DROP TABLE`/`TRUNCATE` on `game_records`, `DROP DATABASE`/`dropdb` on a
`blackjack*` database, or `metadata.drop_all(`. Even on an explicit request, Claude must not
work around it: give the user the exact command and have them run it themselves, e.g.
`! PGPASSWORD=postgres psql -h localhost -U blackjack_admin -d blackjack_python -c "..."`.
Read-only queries, `DELETE`/`UPDATE` and `ALTER` are not blocked by the hook, but still need
the checklist below.

## Checklist: before any change to data or schema

1. [ ] The user asked for this exact operation in this conversation. If not, stop and ask.
2. [ ] State the exact SQL and what it removes or changes (row counts from a `SELECT` first).
3. [ ] Take a backup:
       `pg_dump -h localhost -U blackjack_admin -d blackjack_python -t game_records > game_records_$(date +%Y%m%d%H%M%S).sql`
4. [ ] Run data changes inside `BEGIN; ... ` and check the result before `COMMIT;`.
5. [ ] Afterwards run the integrity queries above.

## Checklist: schema change (new or changed column, new Outcome value)

1. [ ] The model change goes in `backend/app/models.py` (and `app/game/engine.py` for a new
       `Outcome`). That is the python-backend-dev agent's job; the postgres-dba agent does not
       edit code, it supplies the plan and SQL.
2. [ ] Adding a whole new table: nothing to do in the database; restarting the backend creates it.
3. [ ] Changing an existing table, pick one and explain the trade-off to the user:
       - **Keep data**: hand-written SQL that matches the model exactly, e.g.
         `ALTER TABLE game_records ADD COLUMN ... ;` or
         `ALTER TYPE game_outcome ADD VALUE 'NEW_VALUE';`
       - **Discard data** (dev only): back up, `DROP TABLE game_records; DROP TYPE game_outcome;`,
         then restart the backend so `create_all()` recreates both. The hook blocks this for
         Claude; hand the commands to the user to run with `!`.
4. [ ] Run the pre-change checklist above before executing either option.
5. [ ] Verify with `\d game_records` / `\dT+ game_outcome` that the database matches the model,
       then start the backend and hit `GET /api/game/state`.
6. [ ] Backend API tests use in-memory SQLite and won't catch Postgres-only problems; the
       check in step 5 is what confirms the real database.

## Checklist: reset score history (dev only, destructive)

1. [ ] Explicit request from the user; pre-change checklist done (including backup).
2. [ ] The user runs `TRUNCATE game_records RESTART IDENTITY;` themselves (the hook blocks it
       for Claude); give them the full `! psql ... -c "..."` line.
3. [ ] Balance returns to `STARTING_BALANCE` on the next `GET /api/game/state`. An unfinished
       hand in backend memory is unaffected; restart the backend to clear it too.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---------|--------------|-----|
| `connection refused` | Postgres not running | Start it (e.g. `brew services start postgresql@<version>`) and recheck `pg_isready` |
| `password authentication failed` | Role missing or wrong password | `createuser -h localhost -p 5432 -P blackjack_admin` (password `postgres`) |
| `database "blackjack_python" does not exist` | Not created | `createdb -h localhost -p 5432 -O blackjack_admin blackjack_python` |
| `relation "game_records" does not exist` | Backend hasn't started since setup | Start the backend once; `init_db()` creates it |
| `/health` returns 500 | DB unreachable from the app | Check `DATABASE_URL` in `backend/.env`, then the rows above |
| New model column missing in DB | `create_all()` doesn't alter tables | Schema-change checklist |
