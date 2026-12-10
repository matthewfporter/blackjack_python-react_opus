from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import GameRecord


class GameRecordRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, record: GameRecord) -> GameRecord:
        self._session.add(record)
        self._session.commit()
        self._session.refresh(record)
        return record

    def add_all(self, records: list[GameRecord]) -> list[GameRecord]:
        """Insert several rows in one transaction, in order (ids follow list order)."""
        for record in records:
            self._session.add(record)
            self._session.flush()  # assign ids in order so the balance chain stays sequential
        self._session.commit()
        for record in records:
            self._session.refresh(record)
        return records

    def latest_balance(self, player_id: int) -> int | None:
        stmt = (
            select(GameRecord.balance)
            .where(GameRecord.player_id == player_id)
            .order_by(GameRecord.id.desc())
            .limit(1)
        )
        return self._session.scalars(stmt).first()

    def list_recent(
        self, player_id: int | None = None, limit: int = 50, offset: int = 0
    ) -> list[GameRecord]:
        """Newest first; all players when player_id is None."""
        stmt = select(GameRecord).order_by(GameRecord.id.desc()).limit(limit).offset(offset)
        if player_id is not None:
            stmt = stmt.where(GameRecord.player_id == player_id)
        return list(self._session.scalars(stmt))
