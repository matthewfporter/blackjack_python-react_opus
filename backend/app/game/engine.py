"""One round of Blackjack: dealing, hit, stand, dealer play and settlement."""

from collections.abc import Sequence
from enum import StrEnum

from app.game.cards import BLACKJACK, Card, Deck, hand_value, is_bust, is_natural_blackjack

DEALER_STANDS_AT = 17


class Outcome(StrEnum):
    """Result from the player's point of view."""

    WIN = "WIN"
    LOSS = "LOSS"
    PUSH = "PUSH"
    BLACKJACK = "BLACKJACK"


class RoundStatus(StrEnum):
    PLAYER_TURN = "PLAYER_TURN"
    FINISHED = "FINISHED"


class InvalidActionError(Exception):
    """Raised when an action isn't allowed in the round's current state."""


def dealer_should_hit(cards: Sequence[Card]) -> bool:
    """Dealer hits on 16 or less and stands on every 17, soft 17 included."""
    return hand_value(cards).total < DEALER_STANDS_AT


def play_dealer(cards: list[Card], deck: Deck) -> None:
    """Draw for the dealer, in place, until the rules say to stand."""
    while dealer_should_hit(cards):
        cards.append(deck.draw())


def determine_outcome(player: Sequence[Card], dealer: Sequence[Card]) -> Outcome:
    player_natural = is_natural_blackjack(player)
    dealer_natural = is_natural_blackjack(dealer)
    if player_natural and dealer_natural:
        return Outcome.PUSH
    if player_natural:
        return Outcome.BLACKJACK
    if dealer_natural:
        return Outcome.LOSS
    if is_bust(player):
        return Outcome.LOSS
    if is_bust(dealer):
        return Outcome.WIN

    player_total = hand_value(player).total
    dealer_total = hand_value(dealer).total
    if player_total > dealer_total:
        return Outcome.WIN
    if player_total < dealer_total:
        return Outcome.LOSS
    return Outcome.PUSH


def score_delta(outcome: Outcome, bet: int) -> int:
    """Change to the balance. Blackjack pays 3:2, rounded down to a whole unit."""
    match outcome:
        case Outcome.BLACKJACK:
            return bet * 3 // 2
        case Outcome.WIN:
            return bet
        case Outcome.LOSS:
            return -bet
        case Outcome.PUSH:
            return 0


class Round:
    def __init__(self, deck: Deck, bet: int) -> None:
        if bet <= 0:
            raise ValueError("Bet must be positive")
        self.deck = deck
        self.bet = bet
        self.player: list[Card] = []
        self.dealer: list[Card] = []
        self.status = RoundStatus.PLAYER_TURN
        self.outcome: Outcome | None = None

        for _ in range(2):
            self.player.append(deck.draw())
            self.dealer.append(deck.draw())

        # A natural on either side settles the round immediately; the dealer doesn't draw.
        if is_natural_blackjack(self.player) or is_natural_blackjack(self.dealer):
            self._finish()

    @property
    def is_finished(self) -> bool:
        return self.status is RoundStatus.FINISHED

    @property
    def delta(self) -> int | None:
        return None if self.outcome is None else score_delta(self.outcome, self.bet)

    def hit(self) -> None:
        self._require_player_turn()
        self.player.append(self.deck.draw())
        total = hand_value(self.player).total
        if total > BLACKJACK:
            self._finish()  # Player bust: dealer doesn't need to draw.
        elif total == BLACKJACK:
            self.stand()  # Nothing to gain by hitting on 21.

    def stand(self) -> None:
        self._require_player_turn()
        play_dealer(self.dealer, self.deck)
        self._finish()

    def _finish(self) -> None:
        self.status = RoundStatus.FINISHED
        self.outcome = determine_outcome(self.player, self.dealer)

    def _require_player_turn(self) -> None:
        if self.status is not RoundStatus.PLAYER_TURN:
            raise InvalidActionError("The round is already finished")
