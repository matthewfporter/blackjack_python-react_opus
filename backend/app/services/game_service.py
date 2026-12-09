"""Holds the single player's current round and records it when it finishes."""

import threading
import uuid
from collections.abc import Callable, Sequence

from app.game.cards import Card, Deck, hand_value
from app.game.engine import InvalidActionError, PlayerHand, Round
from app.models import GameRecord
from app.repositories.game_records import GameRecordRepository
from app.schemas import (
    CardOut,
    GameRecordOut,
    GameStateOut,
    HandOut,
    PlayerHandOut,
    TableStateOut,
)


class NoActiveRoundError(Exception):
    pass


class RoundInProgressError(Exception):
    pass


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


def _view(rnd: Round, balance: int) -> GameStateOut:
    """The round as the player may see it: the hole card stays hidden until it finishes."""
    finished = rnd.is_finished
    return GameStateOut(
        status=rnd.status,
        bet=rnd.total_bet,
        player_hands=[_player_hand(hand) for hand in rnd.hands],
        active_hand=rnd.active_index,
        can_split=rnd.can_split,
        dealer=_hand(rnd.dealer) if finished else _hand(rnd.dealer[:1], hidden=len(rnd.dealer) - 1),
        outcome=rnd.outcome,
        score_delta=rnd.delta,
        balance=balance,
    )


class GameService:
    """Single-user game state. The round lives in memory; finished hands go to the database."""

    def __init__(
        self, starting_balance: int, deck_factory: Callable[[], Deck] = Deck.shuffled
    ) -> None:
        self._starting_balance = starting_balance
        self._deck_factory = deck_factory
        self._round: Round | None = None
        self._lock = threading.Lock()

    def start(self, bet: int, repo: GameRecordRepository) -> GameStateOut:
        with self._lock:
            if self._round is not None and not self._round.is_finished:
                raise RoundInProgressError("Finish the current round before starting a new one")
            self._round = Round(self._deck_factory(), bet)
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
        """Current balance plus the round in progress, or the last one played since startup."""
        with self._lock:
            balance = self._balance(repo)
            game = None if self._round is None else _view(self._round, balance)
            return TableStateOut(balance=balance, game=game)

    def history(self, repo: GameRecordRepository, limit: int, offset: int) -> list[GameRecordOut]:
        return [GameRecordOut.model_validate(r) for r in repo.list_recent(limit, offset)]

    def _active_round(self) -> Round:
        if self._round is None or self._round.is_finished:
            raise NoActiveRoundError("No round in progress; start one first")
        return self._round

    def _balance(self, repo: GameRecordRepository) -> int:
        latest = repo.latest_balance()
        return self._starting_balance if latest is None else latest

    def _after_action(self, repo: GameRecordRepository) -> GameStateOut:
        """Record the round if this action finished it, then describe it."""
        rnd = self._round
        assert rnd is not None
        balance = self._balance(repo)
        if rnd.is_finished:
            # One row per hand, in order, each carrying the running balance after that hand.
            round_id = uuid.uuid4() if rnd.is_split else None
            dealer_codes = [c.code for c in rnd.dealer]
            dealer_score = hand_value(rnd.dealer).total
            records = []
            for number, hand in enumerate(rnd.hands, start=1):
                assert hand.outcome is not None and hand.delta is not None
                balance += hand.delta
                records.append(
                    GameRecord(
                        player_hand=[c.code for c in hand.cards],
                        dealer_hand=dealer_codes,
                        player_score=hand_value(hand.cards).total,
                        dealer_score=dealer_score,
                        outcome=hand.outcome,
                        bet=hand.bet,
                        score_delta=hand.delta,
                        balance=balance,
                        round_id=round_id,
                        hand_number=number,
                    )
                )
            balance = repo.add_all(records)[-1].balance
        return _view(rnd, balance)


__all__ = ["GameService", "InvalidActionError", "NoActiveRoundError", "RoundInProgressError"]
