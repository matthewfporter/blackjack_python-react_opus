"""ORM models. Every model must be importable from here so init_db() creates its table."""

import uuid
from datetime import datetime

from sqlalchemy import JSON, DateTime, Enum, Integer, SmallInteger, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.game.engine import Outcome


class GameRecord(Base):
    """One completed hand. A split round is stored as two rows sharing a round_id."""

    __tablename__ = "game_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Cards are stored as short codes, e.g. ["AS", "10H"].
    player_hand: Mapped[list[str]] = mapped_column(JSON)
    dealer_hand: Mapped[list[str]] = mapped_column(JSON)
    player_score: Mapped[int] = mapped_column(Integer)
    dealer_score: Mapped[int] = mapped_column(Integer)
    outcome: Mapped[Outcome] = mapped_column(Enum(Outcome, name="game_outcome"))
    bet: Mapped[int] = mapped_column(Integer)
    score_delta: Mapped[int] = mapped_column(Integer)
    balance: Mapped[int] = mapped_column(Integer)
    # Null for unsplit rounds (and every row from before splitting existed).
    round_id: Mapped[uuid.UUID | None] = mapped_column(Uuid, default=None)
    hand_number: Mapped[int] = mapped_column(SmallInteger, default=1, server_default="1")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
