"""Holds the table's current round and records every seat's hands when it finishes."""

import threading
import uuid
from collections.abc import Callable, Sequence
from dataclasses import dataclass

from app.game.cards import Card, Deck, hand_value
from app.game.engine import InvalidActionError, PlayerHand, Round
from app.models import GameRecord, Player
from app.players import clean_name
from app.repositories.game_records import GameRecordRepository
from app.repositories.players import PlayerRepository
from app.schemas import (
    CardOut,
    GameRecordOut,
    GameStateOut,
    HandOut,
    PlayerHandOut,
    PlayerOut,
    SeatOut,
    SeatRequest,
    TableStateOut,
)


class NoActiveRoundError(Exception):
    pass


class RoundInProgressError(Exception):
    pass


@dataclass(frozen=True)
class SeatPlayer:
    id: int
    name: str


def _hand(cards: Sequence[Card], hidden: int = 0) -> HandOut:
    value = hand_value(cards)
    return HandOut(
        cards=[CardOut(rank=c.rank, suit=c.suit.value) for c in cards],
        hidden_cards=hidden,
        score=value.total,
        soft=value.soft,
    )


def _player_hand(hand: PlayerHand) -> PlayerHandOut:
    return PlayerHandOut(
        **_hand(hand.cards).model_dump(),
        bet=hand.bet,
        outcome=hand.outcome,
        score_delta=hand.delta,
    )


def _view(rnd: Round, players: Sequence[SeatPlayer], balances: Sequence[int]) -> GameStateOut:
    """The round as the players may see it: the hole card stays hidden until it finishes."""
    finished = rnd.is_finished
    return GameStateOut(
        status=rnd.status,
        seats=[
            SeatOut(
                name=player.name,
                bet=seat.total_bet,
                balance=balance,
                hands=[_player_hand(hand) for hand in seat.hands],
                outcome=seat.outcome,
                score_delta=seat.delta,
            )
            for seat, player, balance in zip(rnd.seats, players, balances, strict=True)
        ],
        active_seat=rnd.active_seat,
        active_hand=rnd.active_hand,
        can_split=rnd.can_split,
        dealer=_hand(rnd.dealer) if finished else _hand(rnd.dealer[:1], hidden=len(rnd.dealer) - 1),
    )


class GameService:
    """One table on one screen, up to two seats taking turns.

    The round lives in memory; finished hands go to the database, one row per hand.
    """

    def __init__(
        self, starting_balance: int, deck_factory: Callable[[], Deck] = Deck.shuffled
    ) -> None:
        self._starting_balance = starting_balance
        self._deck_factory = deck_factory
        self._round: Round | None = None
        self._players: list[SeatPlayer] = []
        self._lock = threading.Lock()

    def start(
        self, seats: Sequence[SeatRequest], repo: GameRecordRepository, players: PlayerRepository
    ) -> GameStateOut:
        """Seats are already validated (names cleaned and unique) by StartGameRequest."""
        with self._lock:
            if self._round is not None and not self._round.is_finished:
                raise RoundInProgressError("Finish the current round before starting a new one")
            seat_players = [players.get_or_create(seat.name) for seat in seats]
            self._players = [SeatPlayer(id=p.id, name=p.name) for p in seat_players]
            self._round = Round(self._deck_factory(), [seat.bet for seat in seats])
            return self._after_action(repo)

    def hit(self, repo: GameRecordRepository) -> GameStateOut:
        with self._lock:
            self._active_round().hit()
            return self._after_action(repo)

    def stand(self, repo: GameRecordRepository) -> GameStateOut:
        with self._lock:
            self._active_round().stand()
            return self._after_action(repo)

    def split(self, repo: GameRecordRepository) -> GameStateOut:
        with self._lock:
            self._active_round().split()
            return self._after_action(repo)

    def state(self, repo: GameRecordRepository) -> TableStateOut:
        """The round in progress, or the last one played since startup."""
        with self._lock:
            if self._round is None:
                return TableStateOut(game=None)
            balances = [self._balance(repo, p.id) for p in self._players]
            return TableStateOut(game=_view(self._round, self._players, balances))

    def player(self, name: str, repo: GameRecordRepository, players: PlayerRepository) -> PlayerOut:
        found = players.get_by_name(name)
        if found is None:
            return PlayerOut(name=clean_name(name), balance=self._starting_balance, exists=False)
        return PlayerOut(name=found.name, balance=self._balance(repo, found.id), exists=True)

    def history(
        self,
        repo: GameRecordRepository,
        players: PlayerRepository,
        player_name: str | None,
        limit: int,
        offset: int,
    ) -> list[GameRecordOut]:
        player: Player | None = None
        if player_name is not None:
            player = players.get_by_name(player_name)
            if player is None:
                return []  # Never played: no history yet.
        records = repo.list_recent(player.id if player else None, limit, offset)
        return [GameRecordOut.model_validate(r) for r in records]

    def _active_round(self) -> Round:
        if self._round is None or self._round.is_finished:
            raise NoActiveRoundError("No round in progress; start one first")
        return self._round

    def _balance(self, repo: GameRecordRepository, player_id: int) -> int:
        latest = repo.latest_balance(player_id)
        return self._starting_balance if latest is None else latest

    def _after_action(self, repo: GameRecordRepository) -> GameStateOut:
        """Record the round if this action finished it, then describe it."""
        rnd = self._round
        assert rnd is not None
        balances = [self._balance(repo, p.id) for p in self._players]
        if rnd.is_finished:
            # One row per hand, seat by seat, each with that player's running balance.
            round_id = uuid.uuid4()
            dealer_codes = [c.code for c in rnd.dealer]
            dealer_score = hand_value(rnd.dealer).total
            records = []
            for index, (seat, player) in enumerate(zip(rnd.seats, self._players, strict=True)):
                for number, hand in enumerate(seat.hands, start=1):
                    assert hand.outcome is not None and hand.delta is not None
                    balances[index] += hand.delta
                    records.append(
                        GameRecord(
                            player_id=player.id,
                            player_hand=[c.code for c in hand.cards],
                            dealer_hand=dealer_codes,
                            player_score=hand_value(hand.cards).total,
                            dealer_score=dealer_score,
                            outcome=hand.outcome,
                            bet=hand.bet,
                            score_delta=hand.delta,
                            balance=balances[index],
                            round_id=round_id,
                            hand_number=number,
                        )
                    )
            repo.add_all(records)
        return _view(rnd, self._players, balances)


__all__ = ["GameService", "InvalidActionError", "NoActiveRoundError", "RoundInProgressError"]
