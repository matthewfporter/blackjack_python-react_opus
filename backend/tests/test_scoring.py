import pytest

from app.game.cards import (
    Card,
    Deck,
    HandValue,
    hand_value,
    is_bust,
    is_natural_blackjack,
    standard_deck,
)
from tests.helpers import cards


@pytest.mark.parametrize(
    ("codes", "total", "soft"),
    [
        (("2H", "3D"), 5, False),
        (("10S", "7C"), 17, False),
        (("KH", "QD"), 20, False),
        (("JS", "9C", "2D"), 21, False),
    ],
)
def test_hard_totals(codes: tuple[str, ...], total: int, soft: bool) -> None:
    assert hand_value(cards(*codes)) == HandValue(total, soft)


@pytest.mark.parametrize(
    ("codes", "total", "soft"),
    [
        (("AS", "6H"), 17, True),  # soft 17
        (("AS", "6H", "10D"), 17, False),  # Ace drops to 1 to avoid busting
        (("AS", "AH"), 12, True),  # two Aces: 11 + 1
        (("AS", "AH", "9D"), 21, True),
        (("AS", "AH", "AD", "AC"), 14, True),
        (("AS", "AH", "AD", "AC", "7S"), 21, True),
        (("AS", "AH", "AD", "AC", "8S"), 12, False),
        (("AS", "5H", "5D"), 21, True),
        (("AS", "9H", "5D"), 15, False),
    ],
)
def test_soft_aces(codes: tuple[str, ...], total: int, soft: bool) -> None:
    value = hand_value(cards(*codes))
    assert (value.total, value.soft) == (total, soft)


@pytest.mark.parametrize(
    ("codes", "bust"),
    [
        (("10S", "9H", "2D"), False),  # exactly 21
        (("10S", "9H", "3D"), True),
        (("KS", "QH", "2D"), True),
        (("AS", "KH", "QD"), False),  # Ace counts 1: 21
        (("AS", "AH", "KD", "QC"), True),  # 22 even with both Aces as 1
    ],
)
def test_busts(codes: tuple[str, ...], bust: bool) -> None:
    assert is_bust(cards(*codes)) is bust


@pytest.mark.parametrize("ten_card", ["10H", "JH", "QH", "KH"])
def test_ace_and_ten_value_card_is_natural(ten_card: str) -> None:
    assert is_natural_blackjack(cards("AS", ten_card))
    assert is_natural_blackjack(cards(ten_card, "AS"))


@pytest.mark.parametrize(
    "codes",
    [
        ("AS", "5H", "5D"),  # 21 with three cards is not a natural
        ("7S", "7H", "7D"),
        ("AS", "9H"),  # 20
        ("KS", "QH"),
    ],
)
def test_not_natural(codes: tuple[str, ...]) -> None:
    assert not is_natural_blackjack(cards(*codes))


def test_empty_hand_scores_zero() -> None:
    assert hand_value([]).total == 0


def test_card_codes_round_trip() -> None:
    for card in standard_deck():
        assert Card.from_code(card.code) == card


def test_invalid_rank_rejected() -> None:
    with pytest.raises(ValueError):
        Card.from_code("1S")


def test_shuffled_deck_has_52_unique_cards() -> None:
    deck = Deck.shuffled()
    drawn = [deck.draw() for _ in range(52)]
    assert len(set(drawn)) == 52
    with pytest.raises(RuntimeError):
        deck.draw()
