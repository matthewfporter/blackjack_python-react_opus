---
name: blackjack-rules
description: The Blackjack rules this project implements (scoring, soft Aces, naturals, dealer stands on all 17s, 3:2 payouts, balance) and a checklist for changing or debugging them. Use when touching backend/app/game/, adding a rule or variant (double down, split, surrender, soft-17 hits), investigating a wrong outcome or payout, or writing game-logic tests. Preloaded by the python-backend-dev agent.
---

# Blackjack rules

All rules live in the backend. `CLAUDE.md` is the source of truth if it disagrees with this
file. The frontend never applies these rules; it only displays what the API returns.

## Rules in force

| Rule | Behaviour | Code (`backend/app/game/`) |
|------|-----------|----------------------------|
| Deck | One 52-card deck, freshly shuffled each round (`random.SystemRandom`) | `cards.py` `Deck.shuffled` |
| Card values | 2–10 face value; J/Q/K = 10; Ace = 11 or 1 | `cards.py` `Card.value` |
| Hand total | Aces count 11, dropped to 1 one at a time while total > 21 | `cards.py` `hand_value` |
| Soft hand | At least one Ace still counted as 11 (`HandValue.soft`) | `cards.py` `hand_value` |
| Bust | Total > 21 | `cards.py` `is_bust` |
| Natural | Exactly two cards totalling 21; three-card 21 is not a natural | `cards.py` `is_natural_blackjack` |
| Seats | One or two seats per round (`Round(deck, bets=[...])`), each with its own bet and balance | `engine.py` `Seat`, `Round` |
| Deal order | One card to each seat in order, then the dealer; twice | `engine.py` `Round.__init__` |
| Turn order | Seat 1 plays all its hands, then seat 2; the dealer plays once at the end | `engine.py` `Round._advance` |
| Naturals | Checked right after the deal. Dealer natural settles every seat at once (a player natural pushes, the rest lose). A player natural settles only that seat as BLACKJACK; play continues for the others | `engine.py` `Round.__init__`, `determine_outcome` |
| Player bust | That hand is LOSS; play moves on | `engine.py` `Round.hit` |
| Dealer draws? | Only if some hand still depends on the dealer: not bust and not an unsplit natural. If every hand busts (or is a natural) the dealer doesn't draw | `engine.py` `Round._advance` |
| Hitting to 21 | Automatically stands | `engine.py` `Round.hit` |
| Dealer play | Hits on 16 or less, stands on every 17 **including soft 17** | `engine.py` `dealer_should_hit`, `play_dealer` |
| Comparison | Dealer bust → WIN; higher total wins; equal → PUSH | `engine.py` `determine_outcome` |
| Payouts | WIN +bet, LOSS −bet, PUSH 0, BLACKJACK +bet×3//2 (rounded down: bet 5 pays 7) | `engine.py` `score_delta` |
| Bets | Whole numbers, 1–10,000, per seat; validated by Pydantic | `app/schemas.py` `SeatRequest` |
| Balance | Per player (by name). Starts at `STARTING_BALANCE` (1000); each finished hand stores `balance = that player's previous + score_delta`; not checked against the bet, can go negative | `app/services/game_service.py` |
| Hole card | Hidden (`hidden_cards: 1`) until the round finishes, including after a split | `game_service.py` `_view` |
| Split: when | First two cards of the **same value** (8-8, A-A, and mixed ten-values such as K-Q or 10-J), on that seat's turn, once per seat per round | `engine.py` `is_splittable_pair`, `Seat.can_split`, `Round.can_split` |
| Split: how | Second card moves to a new hand with an equal bet (total stake doubles); each hand is dealt one card; hands are played in order | `engine.py` `Round.split`, `_advance` |
| Split Aces | One card each, then both stand automatically | `engine.py` `Round.split` |
| Split 21 | A two-card 21 on a split hand is a WIN (1:1), not BLACKJACK; a split hand dealt 21 stands automatically | `engine.py` `determine_outcome(split_hand=True)` |
| Split settlement | Dealer plays once after every seat; each hand gets its own outcome and is stored as its own row | `engine.py` `_settle`, `game_service.py` `_after_action` |

Not implemented: re-splitting, double down, insurance, surrender, multi-deck shoe, more than two
seats, separate devices.

## Checklist: changing or adding a rule

1. [ ] Confirm the user actually wants the rule changed; existing behaviour is deliberate.
2. [ ] Change pure logic in `app/game/` only. No FastAPI, SQLAlchemy or I/O imports there.
3. [ ] If the rule adds a player action (double, split, surrender): add a method on `Round`
       that calls `_require_player_turn()`, a `GameService` method under the lock, and a
       `POST /api/game/<action>` route that maps `NoActiveRoundError` to 409.
4. [ ] If it changes payouts or adds an `Outcome` value: update `score_delta` (the `match`
       must stay exhaustive for mypy). A new `Outcome` member changes the Postgres enum
       `game_outcome`, which `create_all()` will not alter; use the `postgres-blackjack-db`
       skill's schema-change checklist.
5. [ ] Keep the hole card hidden in every response while `status == PLAYER_TURN`.
6. [ ] Add or update tests, using `tests/helpers.py` (`cards()`, `stacked_deck()`; deal order
       player, dealer, player, dealer, then draws):
       - scoring → `tests/test_scoring.py`
       - dealer behaviour → `tests/test_dealer.py`
       - round flow, outcomes, payouts → `tests/test_engine.py`
       - endpoints and persistence → `tests/test_game_api.py`
7. [ ] If the response shape or `Outcome`/`RoundStatus` values change, follow the
       `api-contract-sync` skill.
8. [ ] Update rule text shown to the player: `frontend/src/App.tsx` hint ("Dealer stands on
       17 · Blackjack pays 3:2") and `frontend/src/components/OutcomeBanner.tsx` messages.
       That is frontend work: hand it to the react-frontend-dev agent or list it as follow-up.
9. [ ] Update the rules table above and any rule wording in `CLAUDE.md` and
       `.claude/agents/python-backend-dev.md`.
10. [ ] From `backend/`: `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`,
        `uv run mypy .` all pass.

## Checklist: debugging a wrong outcome

1. [ ] Get the exact cards (from `/api/game/history`: `player_hand`, `dealer_hand` codes).
2. [ ] Reproduce with a failing test using `stacked_deck(...)` in the dealt order.
3. [ ] Check, in order: Ace demotion in `hand_value`, natural detection (two cards only),
       `dealer_should_hit` at 16/17/soft 17, `determine_outcome` order of checks, `score_delta`.
4. [ ] Fix, keep the test, run the four backend checks.
