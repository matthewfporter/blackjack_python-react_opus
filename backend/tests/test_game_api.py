"""API tests against an in-memory SQLite database, so the real Postgres data isn't touched."""

from collections.abc import Iterator
from typing import Any, cast

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app import models  # noqa: F401  (registers tables with Base.metadata)
from app.database import Base, get_db
from app.game.cards import Deck
from app.main import app
from app.routers.game import get_game_service
from app.services.game_service import GameService
from tests.helpers import stacked_deck


@pytest.fixture
def decks() -> list[Deck]:
    """Decks the service will use, in order, one per round."""
    return []


@pytest.fixture
def client(decks: list[Deck]) -> Iterator[TestClient]:
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    session_factory = sessionmaker(bind=engine, expire_on_commit=False)

    def override_db() -> Iterator[Session]:
        with session_factory() as session:
            yield session

    def deck_factory() -> Deck:
        return decks.pop(0)

    service = GameService(starting_balance=1000, deck_factory=deck_factory)

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_game_service] = lambda: service
    # Not used as a context manager, so the lifespan (which touches Postgres) doesn't run.
    yield TestClient(app)
    app.dependency_overrides.clear()
    engine.dispose()


def start(client: TestClient, *seats: tuple[str, int]) -> dict[str, Any]:
    response = client.post(
        "/api/game/start", json={"seats": [{"name": n, "bet": b} for n, b in seats]}
    )
    assert response.status_code == 200, response.text
    return cast(dict[str, Any], response.json())


def history(client: TestClient, player: str | None = None) -> list[dict[str, Any]]:
    params = {"player": player} if player else {}
    return cast(list[dict[str, Any]], client.get("/api/game/history", params=params).json())


# --- One seat (same behaviour as before, now with a name) --------------------------------


def test_start_hides_dealer_hole_card(client: TestClient, decks: list[Deck]) -> None:
    decks.append(stacked_deck("10S", "9H", "6D", "7C"))
    body = start(client, ("Alice", 25))

    assert body["status"] == "PLAYER_TURN"
    assert len(body["seats"]) == 1
    seat = body["seats"][0]
    assert seat["name"] == "Alice"
    assert seat["bet"] == 25
    assert seat["balance"] == 1000
    assert seat["hands"][0]["score"] == 16
    assert seat["outcome"] is None
    assert (body["active_seat"], body["active_hand"]) == (0, 0)
    assert body["can_split"] is False
    assert body["dealer"]["cards"] == [{"rank": "9", "suit": "H"}]
    assert body["dealer"]["hidden_cards"] == 1
    assert body["dealer"]["score"] == 9


def test_full_round_is_recorded_in_history(client: TestClient, decks: list[Deck]) -> None:
    decks.append(stacked_deck("10S", "10H", "8D", "6C", "KS"))
    start(client, ("Alice", 50))
    body = client.post("/api/game/stand").json()

    assert body["status"] == "FINISHED"
    seat = body["seats"][0]
    assert seat["outcome"] == "WIN"
    assert seat["score_delta"] == 50
    assert seat["balance"] == 1050
    assert body["dealer"]["hidden_cards"] == 0
    assert len(body["dealer"]["cards"]) == 3

    rows = history(client, "Alice")
    assert len(rows) == 1
    assert rows[0]["player_name"] == "Alice"
    assert rows[0]["player_hand"] == ["10S", "8D"]
    assert rows[0]["dealer_hand"] == ["10H", "6C", "KS"]
    assert rows[0]["outcome"] == "WIN"
    assert rows[0]["balance"] == 1050
    assert rows[0]["round_id"] is not None
    assert rows[0]["hand_number"] == 1


def test_balance_carries_across_rounds(client: TestClient, decks: list[Deck]) -> None:
    decks.append(stacked_deck("AS", "10H", "KD", "7C"))  # blackjack: +15
    decks.append(stacked_deck("10S", "10H", "6D", "6C", "KS"))  # hit and bust: -10
    first = start(client, ("Alice", 10))
    assert first["seats"][0]["outcome"] == "BLACKJACK"

    start(client, ("Alice", 10))
    second = client.post("/api/game/hit").json()
    assert second["seats"][0]["outcome"] == "LOSS"
    assert second["seats"][0]["balance"] == 1005

    assert [h["outcome"] for h in history(client, "Alice")] == ["LOSS", "BLACKJACK"]


def test_actions_without_round_are_conflicts(client: TestClient) -> None:
    for action in ("hit", "stand", "split"):
        assert client.post(f"/api/game/{action}").status_code == 409


def test_cannot_start_while_round_in_progress(client: TestClient, decks: list[Deck]) -> None:
    decks.append(stacked_deck("10S", "9H", "6D", "7C"))
    start(client, ("Alice", 10))
    response = client.post("/api/game/start", json={"seats": [{"name": "Alice", "bet": 10}]})
    assert response.status_code == 409


@pytest.mark.parametrize("bet", [0, -5, 10_001])
def test_invalid_bet_rejected(client: TestClient, bet: int) -> None:
    response = client.post("/api/game/start", json={"seats": [{"name": "Alice", "bet": bet}]})
    assert response.status_code == 422


def test_cors_allows_frontend_origin(client: TestClient) -> None:
    response = client.options(
        "/api/game/start",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"},
    )
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_state_before_any_round(client: TestClient) -> None:
    assert client.get("/api/game/state").json() == {"game": None}


def test_state_during_round_hides_hole_card(client: TestClient, decks: list[Deck]) -> None:
    decks.append(stacked_deck("10S", "9H", "6D", "7C"))
    start(client, ("Alice", 10))
    game = client.get("/api/game/state").json()["game"]

    assert game["status"] == "PLAYER_TURN"
    assert game["seats"][0]["name"] == "Alice"
    assert game["dealer"]["cards"] == [{"rank": "9", "suit": "H"}]
    assert game["dealer"]["hidden_cards"] == 1


def test_state_after_round_shows_result_without_recording_again(
    client: TestClient, decks: list[Deck]
) -> None:
    decks.append(stacked_deck("10S", "10H", "8D", "6C", "KS"))
    start(client, ("Alice", 50))
    finished = client.post("/api/game/stand").json()

    first = client.get("/api/game/state").json()
    second = client.get("/api/game/state").json()
    assert first == second == {"game": finished}
    assert len(history(client)) == 1


# --- Names and players -------------------------------------------------------------------


@pytest.mark.parametrize("name", ["", "   ", "x" * 31])
def test_invalid_names_rejected(client: TestClient, name: str) -> None:
    response = client.post("/api/game/start", json={"seats": [{"name": name, "bet": 10}]})
    assert response.status_code == 422


@pytest.mark.parametrize(("first", "second"), [("Alice", "Alice"), ("Alice", " alice ")])
def test_two_players_cannot_share_a_name(client: TestClient, first: str, second: str) -> None:
    response = client.post(
        "/api/game/start",
        json={"seats": [{"name": first, "bet": 10}, {"name": second, "bet": 10}]},
    )
    assert response.status_code == 422
    assert "can't both be called" in response.text


def test_at_most_two_seats(client: TestClient) -> None:
    seats = [{"name": n, "bet": 10} for n in ("A", "B", "C")]
    assert client.post("/api/game/start", json={"seats": seats}).status_code == 422


def test_unknown_player_gets_starting_balance(client: TestClient) -> None:
    body = client.get("/api/game/players/  New   Player ").json()
    assert body == {"name": "New Player", "balance": 1000, "exists": False}
    assert history(client, "New Player") == []


def test_returning_player_matches_regardless_of_case(client: TestClient, decks: list[Deck]) -> None:
    decks.append(stacked_deck("10S", "10H", "8D", "6C", "KS"))  # win 50
    decks.append(stacked_deck("10S", "10H", "8D", "6C", "KS"))  # win 50 again
    start(client, ("Alice", 50))
    client.post("/api/game/stand")

    assert client.get("/api/game/players/ALICE").json() == {
        "name": "Alice",
        "balance": 1050,
        "exists": True,
    }
    body = start(client, ("alice", 50))
    assert body["seats"][0]["name"] == "Alice"  # stored spelling is kept
    assert body["seats"][0]["balance"] == 1050
    client.post("/api/game/stand")
    assert [h["balance"] for h in history(client, "aLiCe")] == [1100, 1050]


# --- Two seats ---------------------------------------------------------------------------
# Deal order: seat 1, seat 2, dealer, seat 1, seat 2, dealer, then draws.


def test_two_players_take_turns_and_keep_separate_history(
    client: TestClient, decks: list[Deck]
) -> None:
    # Alice 10+9 = 19, Bob 9+5 = 14. Dealer 10+8 = 18.
    # Alice stands (win 10); Bob hits a K and busts (lose 25).
    decks.append(stacked_deck("10S", "9S", "10H", "9D", "5D", "8C", "KC"))
    body = start(client, ("Alice", 10), ("Bob", 25))
    assert [s["name"] for s in body["seats"]] == ["Alice", "Bob"]
    assert [s["bet"] for s in body["seats"]] == [10, 25]
    assert body["active_seat"] == 0

    body = client.post("/api/game/stand").json()
    assert body["status"] == "PLAYER_TURN"
    assert body["active_seat"] == 1
    assert body["dealer"]["hidden_cards"] == 1  # still hidden on the second player's turn

    body = client.post("/api/game/hit").json()
    assert body["status"] == "FINISHED"
    assert [s["outcome"] for s in body["seats"]] == ["WIN", "LOSS"]
    assert [s["score_delta"] for s in body["seats"]] == [10, -25]
    assert [s["balance"] for s in body["seats"]] == [1010, 975]

    alice, bob = history(client, "Alice"), history(client, "Bob")
    assert [(r["player_name"], r["balance"]) for r in alice] == [("Alice", 1010)]
    assert [(r["player_name"], r["balance"]) for r in bob] == [("Bob", 975)]
    assert alice[0]["round_id"] == bob[0]["round_id"]  # same deal
    assert len(history(client)) == 2


def test_balances_are_independent_per_player(client: TestClient, decks: list[Deck]) -> None:
    decks.append(stacked_deck("10S", "9S", "10H", "9D", "5D", "8C", "KC"))
    start(client, ("Alice", 10), ("Bob", 25))
    client.post("/api/game/stand")
    client.post("/api/game/hit")

    # Alice now plays alone; her balance continues from 1010, Bob's is untouched.
    decks.append(stacked_deck("10S", "10H", "8D", "6C", "KS"))
    assert start(client, ("Alice", 10))["seats"][0]["balance"] == 1010
    client.post("/api/game/stand")
    assert client.get("/api/game/players/Alice").json()["balance"] == 1020
    assert client.get("/api/game/players/Bob").json()["balance"] == 975


def test_second_player_can_split(client: TestClient, decks: list[Deck]) -> None:
    # Alice 10+7 = 17; Bob 8+8; dealer 9+7 = 16. Bob splits: 8+3, 8+10.
    # Bob stands on both; dealer draws 5 -> 21.
    decks.append(stacked_deck("10S", "8S", "9H", "7D", "8D", "7C", "3C", "10D", "5H"))
    body = start(client, ("Alice", 10), ("Bob", 25))
    assert body["can_split"] is False  # Alice's turn, no pair

    body = client.post("/api/game/stand").json()
    assert body["active_seat"] == 1
    assert body["can_split"] is True

    body = client.post("/api/game/split").json()
    assert body["seats"][1]["bet"] == 50
    assert [h["score"] for h in body["seats"][1]["hands"]] == [11, 18]

    client.post("/api/game/stand")
    body = client.post("/api/game/stand").json()
    assert body["status"] == "FINISHED"
    assert body["seats"][1]["outcome"] is None  # split: per-hand outcomes
    assert [h["outcome"] for h in body["seats"][1]["hands"]] == ["LOSS", "LOSS"]
    assert body["seats"][1]["score_delta"] == -50

    bob = history(client, "Bob")
    assert [r["hand_number"] for r in bob] == [2, 1]
    assert [r["balance"] for r in bob] == [950, 975]
    assert len({r["round_id"] for r in history(client)}) == 1


# --- Splitting (one seat) ----------------------------------------------------------------


def test_pair_can_be_split(client: TestClient, decks: list[Deck]) -> None:
    decks.append(stacked_deck("8S", "9H", "8D", "7C"))
    assert start(client, ("Alice", 10))["can_split"] is True


def test_mixed_ten_value_cards_can_be_split(client: TestClient, decks: list[Deck]) -> None:
    decks.append(stacked_deck("KS", "9H", "QD", "7C"))
    assert start(client, ("Alice", 10))["can_split"] is True


def test_split_plays_two_hands_and_records_both(client: TestClient, decks: list[Deck]) -> None:
    # Player 8-8 vs dealer 9 + 7 (16). Split: hand 1 gets 3 (11), hand 2 gets 10 (18).
    # Hand 1 hits a 9 -> 20 and stands; hand 2 stands; dealer 16 draws a 5 -> 21.
    decks.append(stacked_deck("8S", "9H", "8D", "7C", "3C", "10D", "9S", "5H"))
    start(client, ("Alice", 10))

    body = client.post("/api/game/split").json()
    seat = body["seats"][0]
    assert seat["bet"] == 20
    assert body["can_split"] is False
    assert body["active_hand"] == 0
    assert [h["score"] for h in seat["hands"]] == [11, 18]
    assert body["dealer"]["hidden_cards"] == 1

    client.post("/api/game/hit")
    body = client.post("/api/game/stand").json()
    assert body["active_hand"] == 1
    assert body["status"] == "PLAYER_TURN"

    body = client.post("/api/game/stand").json()
    seat = body["seats"][0]
    assert body["status"] == "FINISHED"
    assert body["active_hand"] is None
    assert seat["outcome"] is None
    assert [h["outcome"] for h in seat["hands"]] == ["LOSS", "LOSS"]
    assert seat["score_delta"] == -20
    assert seat["balance"] == 980

    rows = history(client, "Alice")
    assert [h["hand_number"] for h in rows] == [2, 1]
    assert rows[0]["round_id"] == rows[1]["round_id"] is not None
    assert rows[0]["player_hand"] == ["8D", "10D"]
    assert rows[1]["player_hand"] == ["8S", "3C", "9S"]
    assert [h["balance"] for h in rows] == [980, 990]


def test_split_hands_with_mixed_results(client: TestClient, decks: list[Deck]) -> None:
    # Player K-Q vs dealer 10 + 8 (18). Hand 1 gets 9 (19, win); hand 2 gets 7 (17, loss).
    decks.append(stacked_deck("KS", "10H", "QD", "8C", "9C", "7D"))
    start(client, ("Alice", 25))
    client.post("/api/game/split")
    client.post("/api/game/stand")
    seat = client.post("/api/game/stand").json()["seats"][0]

    assert [h["outcome"] for h in seat["hands"]] == ["WIN", "LOSS"]
    assert [h["score_delta"] for h in seat["hands"]] == [25, -25]
    assert seat["score_delta"] == 0
    assert seat["balance"] == 1000


@pytest.mark.parametrize(
    "codes",
    [
        ("9S", "9H", "8D", "7C"),  # 9-8: different values
        ("AS", "9H", "KD", "7C"),  # player natural: round already over
    ],
)
def test_split_rejected(client: TestClient, decks: list[Deck], codes: tuple[str, ...]) -> None:
    decks.append(stacked_deck(*codes))
    start(client, ("Alice", 10))
    assert client.post("/api/game/split").status_code == 409


def test_split_twice_rejected(client: TestClient, decks: list[Deck]) -> None:
    decks.append(stacked_deck("8S", "9H", "8D", "7C", "8C", "2D"))
    start(client, ("Alice", 10))
    client.post("/api/game/split")
    assert client.post("/api/game/split").status_code == 409
