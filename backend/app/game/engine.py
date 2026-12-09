"""One round of Blackjack: dealing, hit, stand, dealer play and settlement."""

from collections.abc import Sequence
from dataclasses import dataclass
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


def determine_outcome(
    player: Sequence[Card], dealer: Sequence[Card], *, split_hand: bool = False
) -> Outcome:
    """Result of one player hand. A two-card 21 on a split hand is a plain WIN, not BLACKJACK."""
    player_natural = not split_hand and is_natural_blackjack(player)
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


def is_splittable_pair(cards: Sequence[Card]) -> bool:
    """Two cards of the same value: 8-8, A-A, and also mixed ten-value cards such as K-Q."""
    return len(cards) == 2 and cards[0].value == cards[1].value


@dataclass
class PlayerHand:
    cards: list[Card]
    bet: int
    from_split: bool = False
    done: bool = False
    outcome: Outcome | None = None

    @property
    def delta(self) -> int | None:
        return None if self.outcome is None else score_delta(self.outcome, self.bet)


class Round:
    """One deal. The player may split a starting pair once, giving two hands played in order."""

    def __init__(self, deck: Deck, bet: int) -> None:
        if bet <= 0:
            raise ValueError("Bet must be positive")
        self.deck = deck
        self.bet = bet  # Per hand; a split places a second bet of the same size.
        self.hands: list[PlayerHand] = [PlayerHand(cards=[], bet=bet)]
        self.dealer: list[Card] = []
        self.status = RoundStatus.PLAYER_TURN
        self.active_index: int | None = 0

        for _ in range(2):
            self.hands[0].cards.append(deck.draw())
            self.dealer.append(deck.draw())

        # A natural on either side settles the round immediately; the dealer doesn't draw.
        if is_natural_blackjack(self.hands[0].cards) or is_natural_blackjack(self.dealer):
            self._settle(dealer_draws=False)

    @property
    def is_finished(self) -> bool:
        return self.status is RoundStatus.FINISHED

    @property
    def is_split(self) -> bool:
        return len(self.hands) > 1

    @property
    def player(self) -> list[Card]:
        """The first (and, without a split, only) player hand."""
        return self.hands[0].cards

    @property
    def total_bet(self) -> int:
        return sum(hand.bet for hand in self.hands)

    @property
    def outcome(self) -> Outcome | None:
        """Outcome of an unsplit round; None while in play or when split (see each hand)."""
        return None if self.is_split else self.hands[0].outcome

    @property
    def delta(self) -> int | None:
        """Combined change to the balance across all hands, once finished."""
        if not self.is_finished:
            return None
        return sum(hand.delta or 0 for hand in self.hands)

    @property
    def can_split(self) -> bool:
        return (
            self.status is RoundStatus.PLAYER_TURN
            and not self.is_split
            and is_splittable_pair(self.hands[0].cards)
        )

    def split(self) -> None:
        self._require_player_turn()
        if not self.can_split:
            raise InvalidActionError(
                "You can only split your first two cards, once, when they have the same value"
            )
        first = self.hands[0]
        second_card = first.cards.pop()
        first.from_split = True
        second = PlayerHand(cards=[second_card], bet=first.bet, from_split=True)
        self.hands.append(second)

        aces = second_card.rank == "A"
        for hand in self.hands:
            hand.cards.append(self.deck.draw())
            # Split Aces get one card each and stand; any hand dealt to 21 stands too.
            if aces or hand_value(hand.cards).total == BLACKJACK:
                hand.done = True
        self._advance()

    def hit(self) -> None:
        hand = self._active_hand()
        hand.cards.append(self.deck.draw())
        # Bust ends the hand; so does 21, since there's nothing to gain by hitting on it.
        if hand_value(hand.cards).total >= BLACKJACK:
            hand.done = True
            self._advance()

    def stand(self) -> None:
        self._active_hand().done = True
        self._advance()

    def _active_hand(self) -> PlayerHand:
        self._require_player_turn()
        assert self.active_index is not None
        return self.hands[self.active_index]

    def _advance(self) -> None:
        """Move to the next unfinished hand, or let the dealer play when none are left."""
        for index, hand in enumerate(self.hands):
            if not hand.done:
                self.active_index = index
                return
        # The dealer only draws if at least one hand is still alive.
        self._settle(dealer_draws=any(not is_bust(hand.cards) for hand in self.hands))

    def _settle(self, *, dealer_draws: bool) -> None:
        if dealer_draws:
            play_dealer(self.dealer, self.deck)
        for hand in self.hands:
            hand.done = True
            hand.outcome = determine_outcome(hand.cards, self.dealer, split_hand=hand.from_split)
        self.status = RoundStatus.FINISHED
        self.active_index = None

    def _require_player_turn(self) -> None:
        if self.status is not RoundStatus.PLAYER_TURN:
            raise InvalidActionError("The round is already finished")
