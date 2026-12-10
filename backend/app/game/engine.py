"""One round of Blackjack: dealing, hit, stand, dealer play and settlement."""

from collections.abc import Sequence
from dataclasses import dataclass, field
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


@dataclass
class Seat:
    """One player's place at the table: a base bet and one hand, or two after a split."""

    bet: int
    hands: list[PlayerHand] = field(default_factory=list)

    @property
    def is_split(self) -> bool:
        return len(self.hands) > 1

    @property
    def total_bet(self) -> int:
        return sum(hand.bet for hand in self.hands)

    @property
    def is_settled(self) -> bool:
        return all(hand.outcome is not None for hand in self.hands)

    @property
    def outcome(self) -> Outcome | None:
        """Outcome when not split; None while in play or when split (see each hand)."""
        return None if self.is_split else self.hands[0].outcome

    @property
    def delta(self) -> int | None:
        """Combined change to the balance across this seat's hands, once settled."""
        if not self.is_settled:
            return None
        return sum(hand.delta or 0 for hand in self.hands)

    @property
    def can_split(self) -> bool:
        return not self.is_split and is_splittable_pair(self.hands[0].cards)


class Round:
    """One deal at a table of one or more seats.

    Cards go one at a time to each seat in order, then the dealer, twice. Seats are played in
    order; each may split a starting pair once. The dealer plays once, after every seat.
    """

    def __init__(self, deck: Deck, bets: Sequence[int]) -> None:
        if not bets:
            raise ValueError("A round needs at least one seat")
        if any(bet <= 0 for bet in bets):
            raise ValueError("Bets must be positive")
        self.deck = deck
        self.seats = [Seat(bet=bet, hands=[PlayerHand(cards=[], bet=bet)]) for bet in bets]
        self.dealer: list[Card] = []
        self.status = RoundStatus.PLAYER_TURN
        self.active_seat: int | None = None
        self.active_hand: int | None = None

        for _ in range(2):
            for seat in self.seats:
                seat.hands[0].cards.append(deck.draw())
            self.dealer.append(deck.draw())

        if is_natural_blackjack(self.dealer):
            # Dealer natural: every seat is settled at once (naturals push, the rest lose).
            self._settle(dealer_draws=False)
            return
        for seat in self.seats:
            if is_natural_blackjack(seat.hands[0].cards):
                seat.hands[0].done = True  # A player natural needs no decisions.
        self._advance()

    @property
    def is_finished(self) -> bool:
        return self.status is RoundStatus.FINISHED

    @property
    def can_split(self) -> bool:
        """Whether the seat whose turn it is may split its starting pair."""
        if self.status is not RoundStatus.PLAYER_TURN or self.active_seat is None:
            return False
        return self.seats[self.active_seat].can_split

    def split(self) -> None:
        self._require_player_turn()
        if not self.can_split:
            raise InvalidActionError(
                "You can only split your first two cards, once, when they have the same value"
            )
        assert self.active_seat is not None
        seat = self.seats[self.active_seat]
        first = seat.hands[0]
        second_card = first.cards.pop()
        first.from_split = True
        seat.hands.append(PlayerHand(cards=[second_card], bet=first.bet, from_split=True))

        aces = second_card.rank == "A"
        for hand in seat.hands:
            hand.cards.append(self.deck.draw())
            # Split Aces get one card each and stand; any hand dealt to 21 stands too.
            if aces or hand_value(hand.cards).total == BLACKJACK:
                hand.done = True
        self._advance()

    def hit(self) -> None:
        hand = self._current_hand()
        hand.cards.append(self.deck.draw())
        # Bust ends the hand; so does 21, since there's nothing to gain by hitting on it.
        if hand_value(hand.cards).total >= BLACKJACK:
            hand.done = True
            self._advance()

    def stand(self) -> None:
        self._current_hand().done = True
        self._advance()

    def _current_hand(self) -> PlayerHand:
        self._require_player_turn()
        assert self.active_seat is not None and self.active_hand is not None
        return self.seats[self.active_seat].hands[self.active_hand]

    def _advance(self) -> None:
        """Move to the next unfinished hand (seat by seat), or settle when none are left."""
        for seat_index, seat in enumerate(self.seats):
            for hand_index, hand in enumerate(seat.hands):
                if not hand.done:
                    self.active_seat, self.active_hand = seat_index, hand_index
                    return
        # The dealer only draws if some hand still depends on the dealer's total: not bust,
        # and not an unsplit natural (which is already decided).
        live = any(
            not is_bust(hand.cards) and (hand.from_split or not is_natural_blackjack(hand.cards))
            for seat in self.seats
            for hand in seat.hands
        )
        self._settle(dealer_draws=live)

    def _settle(self, *, dealer_draws: bool) -> None:
        if dealer_draws:
            play_dealer(self.dealer, self.deck)
        for seat in self.seats:
            for hand in seat.hands:
                hand.done = True
                hand.outcome = determine_outcome(
                    hand.cards, self.dealer, split_hand=hand.from_split
                )
        self.status = RoundStatus.FINISHED
        self.active_seat = self.active_hand = None

    def _require_player_turn(self) -> None:
        if self.status is not RoundStatus.PLAYER_TURN:
            raise InvalidActionError("The round is already finished")
