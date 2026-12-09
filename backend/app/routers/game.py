from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.repositories.game_records import GameRecordRepository
from app.schemas import GameRecordOut, GameStateOut, StartGameRequest, TableStateOut
from app.services.game_service import (
    GameService,
    InvalidActionError,
    NoActiveRoundError,
    RoundInProgressError,
)

router = APIRouter(prefix="/api/game", tags=["game"])


@lru_cache
def get_game_service() -> GameService:
    """One shared service: this is a single-user game."""
    return GameService(starting_balance=get_settings().starting_balance)


def get_repository(db: Annotated[Session, Depends(get_db)]) -> GameRecordRepository:
    return GameRecordRepository(db)


Service = Annotated[GameService, Depends(get_game_service)]
Repo = Annotated[GameRecordRepository, Depends(get_repository)]


def _conflict(exc: Exception) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))


@router.post("/start", response_model=GameStateOut)
def start(service: Service, repo: Repo, body: StartGameRequest | None = None) -> GameStateOut:
    try:
        return service.start((body or StartGameRequest()).bet, repo)
    except RoundInProgressError as exc:
        raise _conflict(exc) from exc


@router.post("/hit", response_model=GameStateOut)
def hit(service: Service, repo: Repo) -> GameStateOut:
    try:
        return service.hit(repo)
    except NoActiveRoundError as exc:
        raise _conflict(exc) from exc


@router.post("/stand", response_model=GameStateOut)
def stand(service: Service, repo: Repo) -> GameStateOut:
    try:
        return service.stand(repo)
    except NoActiveRoundError as exc:
        raise _conflict(exc) from exc


@router.post("/split", response_model=GameStateOut)
def split(service: Service, repo: Repo) -> GameStateOut:
    """Split a starting pair (two cards of the same value) into two hands. Doubles the stake."""
    try:
        return service.split(repo)
    except (NoActiveRoundError, InvalidActionError) as exc:
        raise _conflict(exc) from exc


@router.get("/state", response_model=TableStateOut)
def state(service: Service, repo: Repo) -> TableStateOut:
    return service.state(repo)


@router.get("/history", response_model=list[GameRecordOut])
def history(
    service: Service,
    repo: Repo,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[GameRecordOut]:
    return service.history(repo, limit, offset)
