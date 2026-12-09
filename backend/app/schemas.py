from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.game.engine import Outcome, RoundStatus


class StartGameRequest(BaseModel):
    bet: int = Field(default=10, gt=0, le=10_000, description="Whole units wagered on this hand")


class CardOut(BaseModel):
    rank: str
    suit: str


class HandOut(BaseModel):
    cards: list[CardOut] = Field(description="Face-up cards only")
    hidden_cards: int = Field(default=0, description="Face-down cards (the dealer's hole card)")
    score: int = Field(description="Total of the face-up cards")
    soft: bool


class GameStateOut(BaseModel):
    status: RoundStatus
    bet: int
    player: HandOut
    dealer: HandOut
    outcome: Outcome | None = None
    score_delta: int | None = None
    balance: int = Field(description="Balance after this hand if finished, otherwise before it")


class TableStateOut(BaseModel):
    balance: int = Field(description="Current balance; before the hand if one is in progress")
    game: GameStateOut | None = Field(
        description="Round in progress, or the last one played since the server started"
    )


class GameRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    player_hand: list[str]
    dealer_hand: list[str]
    player_score: int
    dealer_score: int
    outcome: Outcome
    bet: int
    score_delta: int
    balance: int
    created_at: datetime
