"""ORM models. Every model must be importable from here so init_db() creates its table."""

import uuid
from datetime import datetime

from sqlalchemy import (
    JSON,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.game.engine import Outcome
from app.players import NAME_MAX_LENGTH


class Player(Base):
    """A player is just a name. Names are unique regardless of case or spacing (name_key)."""

    __tablename__ = "players"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(NAME_MAX_LENGTH))  # as first typed, cleaned
    name_key: Mapped[str] = mapped_column(String(NAME_MAX_LENGTH), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class GameRecord(Base):
    """One completed hand for one player.

    Every hand dealt in the same round shares a round_id (null on rows from before two-player
    support). A player who split has two rows in that round, hand_number 1 and 2.
    """

    __tablename__ = "game_records"
    __table_args__ = (Index("ix_game_records_player_id_id", "player_id", "id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    player_id: Mapped[int] = mapped_column(ForeignKey("players.id"))
    # Cards are stored as short codes, e.g. ["AS", "10H"].
    player_hand: Mapped[list[str]] = mapped_column(JSON)
    dealer_hand: Mapped[list[str]] = mapped_column(JSON)
    player_score: Mapped[int] = mapped_column(Integer)
    dealer_score: Mapped[int] = mapped_column(Integer)
    outcome: Mapped[Outcome] = mapped_column(Enum(Outcome, name="game_outcome"))
    bet: Mapped[int] = mapped_column(Integer)
    score_delta: Mapped[int] = mapped_column(Integer)
    balance: Mapped[int] = mapped_column(Integer)
    round_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, default=None)
    hand_number: Mapped[int] = mapped_column(SmallInteger, default=1, server_default="1")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )

    player: Mapped[Player] = relationship(lazy="joined")

    @property
    def player_name(self) -> str:
        return self.player.name
