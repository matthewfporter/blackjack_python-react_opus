"""API tests against an in-memory SQLite database, so the real Postgres data isn't touched."""

from collections.abc import Iterator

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


def test_start_hides_dealer_hole_card(client: TestClient, decks: list[Deck]) -> None:
    decks.append(stacked_deck("10S", "9H", "6D", "7C"))
    body = client.post("/api/game/start", json={"bet": 25}).json()

    assert body["status"] == "PLAYER_TURN"
    assert body["player_hands"][0]["score"] == 16
    assert body["active_hand"] == 0
    assert body["can_split"] is False
    assert body["dealer"]["cards"] == [{"rank": "9", "suit": "H"}]
    assert body["dealer"]["hidden_cards"] == 1
    assert body["dealer"]["score"] == 9
    assert body["outcome"] is None
    assert body["balance"] == 1000


def test_full_round_is_recorded_in_history(client: TestClient, decks: list[Deck]) -> None:
    decks.append(stacked_deck("10S", "10H", "8D", "6C", "KS"))
    client.post("/api/game/start", json={"bet": 50})
    body = client.post("/api/game/stand").json()

    assert body["status"] == "FINISHED"
    assert body["outcome"] == "WIN"
    assert body["dealer"]["hidden_cards"] == 0
    assert len(body["dealer"]["cards"]) == 3
    assert body["score_delta"] == 50
    assert body["balance"] == 1050

    history = client.get("/api/game/history").json()
    assert len(history) == 1
    assert history[0]["player_hand"] == ["10S", "8D"]
    assert history[0]["dealer_hand"] == ["10H", "6C", "KS"]
    assert history[0]["outcome"] == "WIN"
    assert history[0]["balance"] == 1050


def test_balance_carries_across_rounds(client: TestClient, decks: list[Deck]) -> None:
    decks.append(stacked_deck("AS", "10H", "KD", "7C"))  # blackjack: +15
    decks.append(stacked_deck("10S", "10H", "6D", "6C", "KS"))  # hit and bust: -10
    first = client.post("/api/game/start", json={"bet": 10}).json()
    assert first["outcome"] == "BLACKJACK"

    client.post("/api/game/start", json={"bet": 10})
    second = client.post("/api/game/hit").json()
    assert second["outcome"] == "LOSS"
    assert second["balance"] == 1005

    history = client.get("/api/game/history").json()
    assert [h["outcome"] for h in history] == ["LOSS", "BLACKJACK"]  # newest first


def test_hit_without_round_is_conflict(client: TestClient) -> None:
    assert client.post("/api/game/hit").status_code == 409
    assert client.post("/api/game/stand").status_code == 409


def test_cannot_start_while_round_in_progress(client: TestClient, decks: list[Deck]) -> None:
    decks.append(stacked_deck("10S", "9H", "6D", "7C"))
    client.post("/api/game/start", json={"bet": 10})
    assert client.post("/api/game/start", json={"bet": 10}).status_code == 409


@pytest.mark.parametrize("bet", [0, -5, 10_001])
def test_invalid_bet_rejected(client: TestClient, bet: int) -> None:
    assert client.post("/api/game/start", json={"bet": bet}).status_code == 422


def test_cors_allows_frontend_origin(client: TestClient) -> None:
    response = client.options(
        "/api/game/start",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"},
    )
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_state_before_any_round(client: TestClient) -> None:
    assert client.get("/api/game/state").json() == {"balance": 1000, "game": None}


def test_state_during_round_hides_hole_card(client: TestClient, decks: list[Deck]) -> None:
    decks.append(stacked_deck("10S", "9H", "6D", "7C"))
    client.post("/api/game/start", json={"bet": 10})
    body = client.get("/api/game/state").json()

    assert body["balance"] == 1000
    assert body["game"]["status"] == "PLAYER_TURN"
    assert body["game"]["dealer"]["cards"] == [{"rank": "9", "suit": "H"}]
    assert body["game"]["dealer"]["hidden_cards"] == 1


def test_state_after_round_shows_result_without_recording_again(
    client: TestClient, decks: list[Deck]
) -> None:
    decks.append(stacked_deck("10S", "10H", "8D", "6C", "KS"))
    client.post("/api/game/start", json={"bet": 50})
    finished = client.post("/api/game/stand").json()

    first = client.get("/api/game/state").json()
    second = client.get("/api/game/state").json()
    assert first == second == {"balance": 1050, "game": finished}
    assert len(client.get("/api/game/history").json()) == 1


# --- Splitting -------------------------------------------------------------------------


def test_pair_can_be_split(client: TestClient, decks: list[Deck]) -> None:
    decks.append(stacked_deck("8S", "9H", "8D", "7C"))
    assert client.post("/api/game/start", json={"bet": 10}).json()["can_split"] is True


def test_mixed_ten_value_cards_can_be_split(client: TestClient, decks: list[Deck]) -> None:
    decks.append(stacked_deck("KS", "9H", "QD", "7C"))
    assert client.post("/api/game/start", json={"bet": 10}).json()["can_split"] is True


def test_split_endpoint_plays_two_hands_and_records_both(
    client: TestClient, decks: list[Deck]
) -> None:
    # Player 8-8 vs dealer 9 + 7 (16). Split: hand 1 gets 3 (11), hand 2 gets 10 (18).
    # Hand 1 hits a 9 -> 20 and stands; hand 2 stands; dealer 16 draws a 5 -> 21.
    decks.append(stacked_deck("8S", "9H", "8D", "7C", "3C", "10D", "9S", "5H"))
    client.post("/api/game/start", json={"bet": 10})

    body = client.post("/api/game/split").json()
    assert body["bet"] == 20
    assert body["can_split"] is False
    assert body["active_hand"] == 0
    assert [h["score"] for h in body["player_hands"]] == [11, 18]
    assert body["dealer"]["hidden_cards"] == 1  # still hidden after a split

    client.post("/api/game/hit")
    body = client.post("/api/game/stand").json()
    assert body["active_hand"] == 1
    assert body["status"] == "PLAYER_TURN"
    assert body["dealer"]["hidden_cards"] == 1

    body = client.post("/api/game/stand").json()
    assert body["status"] == "FINISHED"
    assert body["active_hand"] is None
    assert body["outcome"] is None  # per-hand outcomes after a split
    assert [h["outcome"] for h in body["player_hands"]] == ["LOSS", "LOSS"]
    assert body["score_delta"] == -20
    assert body["balance"] == 980

    history = client.get("/api/game/history").json()
    assert [h["hand_number"] for h in history] == [2, 1]  # newest first
    assert history[0]["round_id"] == history[1]["round_id"] is not None
    assert history[0]["player_hand"] == ["8D", "10D"]
    assert history[1]["player_hand"] == ["8S", "3C", "9S"]
    assert [h["balance"] for h in history] == [980, 990]


def test_split_hands_with_mixed_results(client: TestClient, decks: list[Deck]) -> None:
    # Player K-Q vs dealer 10 + 8 (18). Hand 1 gets 9 (19, win); hand 2 gets 7 (17, loss).
    decks.append(stacked_deck("KS", "10H", "QD", "8C", "9C", "7D"))
    client.post("/api/game/start", json={"bet": 25})
    client.post("/api/game/split")
    client.post("/api/game/stand")
    body = client.post("/api/game/stand").json()

    assert [h["outcome"] for h in body["player_hands"]] == ["WIN", "LOSS"]
    assert [h["score_delta"] for h in body["player_hands"]] == [25, -25]
    assert body["score_delta"] == 0
    assert body["balance"] == 1000


def test_unsplit_rounds_have_no_round_id(client: TestClient, decks: list[Deck]) -> None:
    decks.append(stacked_deck("10S", "10H", "8D", "6C", "KS"))
    client.post("/api/game/start", json={"bet": 10})
    client.post("/api/game/stand")
    record = client.get("/api/game/history").json()[0]
    assert record["round_id"] is None
    assert record["hand_number"] == 1


@pytest.mark.parametrize(
    "codes",
    [
        ("9S", "9H", "8D", "7C"),  # 9-8: different values
        ("AS", "9H", "KD", "7C"),  # player natural: round already over
    ],
)
def test_split_rejected(client: TestClient, decks: list[Deck], codes: tuple[str, ...]) -> None:
    decks.append(stacked_deck(*codes))
    client.post("/api/game/start", json={"bet": 10})
    response = client.post("/api/game/split")
    assert response.status_code == 409


def test_split_twice_rejected(client: TestClient, decks: list[Deck]) -> None:
    decks.append(stacked_deck("8S", "9H", "8D", "7C", "8C", "2D"))
    client.post("/api/game/start", json={"bet": 10})
    client.post("/api/game/split")
    assert client.post("/api/game/split").status_code == 409


def test_split_without_round_is_conflict(client: TestClient) -> None:
    assert client.post("/api/game/split").status_code == 409
