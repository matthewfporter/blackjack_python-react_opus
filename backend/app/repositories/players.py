from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Player
from app.players import clean_name, name_key


class PlayerRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_name(self, name: str) -> Player | None:
        stmt = select(Player).where(Player.name_key == name_key(name))
        return self._session.scalars(stmt).first()

    def get_or_create(self, name: str) -> Player:
        player = self.get_by_name(name)
        if player is None:
            player = Player(name=clean_name(name), name_key=name_key(name))
            self._session.add(player)
            self._session.commit()
            self._session.refresh(player)
        return player
