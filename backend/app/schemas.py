import uuid
from datetime import datetime
from typing import Annotated, Self

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, model_validator

from app.game.engine import Outcome, RoundStatus
from app.players import NAME_MAX_LENGTH, name_key, validate_name

MAX_SEATS = 2

PlayerName = Annotated[
    str,
    Field(min_length=1, max_length=100, description=f"1-{NAME_MAX_LENGTH} characters"),
    AfterValidator(validate_name),
]


class SeatRequest(BaseModel):
    name: PlayerName
    bet: int = Field(default=10, gt=0, le=10_000, description="Whole units wagered on this hand")


class StartGameRequest(BaseModel):
    seats: list[SeatRequest] = Field(min_length=1, max_length=MAX_SEATS)

    @model_validator(mode="after")
    def names_are_unique(self) -> Self:
        seen: set[str] = set()
        for seat in self.seats:
            key = name_key(seat.name)
            if key in seen:
                raise ValueError(
                    f"Two players can't both be called '{seat.name}' in the same round"
                )
            seen.add(key)
        return self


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


class SeatOut(BaseModel):
    name: str
    bet: int = Field(description="Total staked by this player (doubles after a split)")
    balance: int = Field(description="After this round if finished, otherwise before it")
    hands: list[PlayerHandOut] = Field(description="One hand, or two after a split")
    outcome: Outcome | None = Field(
        default=None, description="Seat outcome when not split; per-hand outcomes otherwise"
    )
    score_delta: int | None = Field(default=None, description="Total across this seat's hands")


class GameStateOut(BaseModel):
    status: RoundStatus
    seats: list[SeatOut] = Field(description="Played in order")
    active_seat: int | None = Field(default=None, description="Whose turn; null once finished")
    active_hand: int | None = Field(
        default=None, description="Index into the active seat's hands; null once finished"
    )
    can_split: bool = Field(default=False, description="Whether the active seat may split")
    dealer: HandOut


class TableStateOut(BaseModel):
    game: GameStateOut | None = Field(
        description="Round in progress, or the last one played since the server started"
    )


class PlayerOut(BaseModel):
    name: str = Field(description="As stored, or as given if the player is new")
    balance: int
    exists: bool = Field(description="False for a name that has never played")


class GameRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    player_name: str
    player_hand: list[str]
    dealer_hand: list[str]
    player_score: int
    dealer_score: int
    outcome: Outcome
    bet: int
    score_delta: int
    balance: int
    round_id: uuid.UUID | None = Field(
        description="Shared by every hand dealt in one round; null on older rows"
    )
    hand_number: int = Field(description="1, or 2 for the second hand of a split")
    created_at: datetime
