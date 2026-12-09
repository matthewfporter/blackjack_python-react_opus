import uuid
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


class PlayerHandOut(HandOut):
    bet: int
    outcome: Outcome | None = Field(default=None, description="Set once the round finishes")
    score_delta: int | None = Field(default=None, description="Set once the round finishes")


class GameStateOut(BaseModel):
    status: RoundStatus
    bet: int = Field(description="Total staked this round (doubles after a split)")
    player_hands: list[PlayerHandOut] = Field(description="One hand, or two after a split")
    active_hand: int | None = Field(
        default=None, description="Index into player_hands being played; null once finished"
    )
    can_split: bool = False
    dealer: HandOut
    outcome: Outcome | None = Field(
        default=None, description="Round outcome when not split; per-hand outcomes otherwise"
    )
    score_delta: int | None = Field(default=None, description="Total across all hands")
    balance: int = Field(description="Balance after this round if finished, otherwise before it")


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
    round_id: uuid.UUID | None = Field(description="Shared by the hands of one split round")
    hand_number: int = Field(description="1, or 2 for the second hand of a split")
    created_at: datetime
