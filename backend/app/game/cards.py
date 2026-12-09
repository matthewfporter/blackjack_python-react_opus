"""Cards, decks and hand scoring."""

import random
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from enum import StrEnum

RANKS: tuple[str, ...] = ("2", "3", "4", "5", "6", "7", "8", "9", "10", "J", "Q", "K", "A")
FACE_RANKS = frozenset({"J", "Q", "K"})
BLACKJACK = 21


class Suit(StrEnum):
    CLUBS = "C"
    DIAMONDS = "D"
    HEARTS = "H"
    SPADES = "S"


@dataclass(frozen=True, slots=True)
class Card:
    rank: str
    suit: Suit

    def __post_init__(self) -> None:
        if self.rank not in RANKS:
            raise ValueError(f"Invalid rank: {self.rank!r}")

    @property
    def value(self) -> int:
        """Base value: Aces count 11 here; hand_value() demotes them to 1 as needed."""
        if self.rank == "A":
            return 11
        if self.rank in FACE_RANKS:
            return 10
        return int(self.rank)

    @property
    def code(self) -> str:
        """Short form such as 'AS' or '10H', used for storage."""
        return f"{self.rank}{self.suit.value}"

    @classmethod
    def from_code(cls, code: str) -> "Card":
        return cls(rank=code[:-1], suit=Suit(code[-1]))


@dataclass(frozen=True, slots=True)
class HandValue:
    total: int
    soft: bool  # True when an Ace is still being counted as 11


def hand_value(cards: Iterable[Card]) -> HandValue:
    """Best total for a hand: each Ace counts 11 unless that would bust, then 1."""
    total = 0
    aces_as_eleven = 0
    for card in cards:
        total += card.value
        if card.rank == "A":
            aces_as_eleven += 1
    while total > BLACKJACK and aces_as_eleven:
        total -= 10
        aces_as_eleven -= 1
    return HandValue(total=total, soft=aces_as_eleven > 0)


def is_bust(cards: Iterable[Card]) -> bool:
    return hand_value(cards).total > BLACKJACK


def is_natural_blackjack(cards: Sequence[Card]) -> bool:
    """Exactly two cards totalling 21 (an Ace plus a ten-value card)."""
    return len(cards) == 2 and hand_value(cards).total == BLACKJACK


def standard_deck() -> list[Card]:
    return [Card(rank, suit) for suit in Suit for rank in RANKS]


class Deck:
    """Cards are drawn from the front of the list."""

    def __init__(self, cards: Iterable[Card]) -> None:
        self._cards = list(cards)

    @classmethod
    def shuffled(cls, num_decks: int = 1, rng: random.Random | None = None) -> "Deck":
        cards = standard_deck() * num_decks
        (rng or random.SystemRandom()).shuffle(cards)
        return cls(cards)

    def draw(self) -> Card:
        if not self._cards:
            raise RuntimeError("The deck is empty")
        return self._cards.pop(0)

    def __len__(self) -> int:
        return len(self._cards)
