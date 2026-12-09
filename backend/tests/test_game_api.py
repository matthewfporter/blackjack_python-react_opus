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
    assert body["player"]["score"] == 16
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
