import pytest

from app.game.engine import dealer_should_hit, play_dealer
from tests.helpers import cards, stacked_deck


@pytest.mark.parametrize(
    ("codes", "should_hit"),
    [
        (("10S", "6H"), True),  # hard 16: hit
        (("10S", "7H"), False),  # hard 17: stand
        (("AS", "5H"), True),  # soft 16: hit
        (("AS", "6H"), False),  # soft 17: stand
        (("2S", "3H"), True),
        (("10S", "8H"), False),
        (("10S", "QH"), False),
        (("10S", "6H", "KD"), False),  # bust: nothing left to do
    ],
)
def test_dealer_hits_on_16_stands_on_17(codes: tuple[str, ...], should_hit: bool) -> None:
    assert dealer_should_hit(cards(*codes)) is should_hit


def test_dealer_draws_until_reaching_17() -> None:
    hand = cards("2S", "3H")
    deck = stacked_deck("4D", "5C", "3S", "9H")
    play_dealer(hand, deck)
    assert [c.code for c in hand] == ["2S", "3H", "4D", "5C", "3S"]  # 17
    assert len(deck) == 1  # the 9H was never drawn


def test_dealer_stops_after_busting() -> None:
    hand = cards("10S", "6H")
    deck = stacked_deck("QD", "2C")
    play_dealer(hand, deck)
    assert [c.code for c in hand] == ["10S", "6H", "QD"]


def test_dealer_stands_on_soft_17_without_drawing() -> None:
    hand = cards("AS", "6H")
    deck = stacked_deck("2C")
    play_dealer(hand, deck)
    assert len(hand) == 2
    assert len(deck) == 1


def test_soft_hand_that_turns_hard_keeps_drawing() -> None:
    # A+5 (soft 16) draws a 10 -> hard 16, must draw again -> 21.
    hand = cards("AS", "5H")
    play_dealer(hand, stacked_deck("10D", "5C"))
    assert [c.code for c in hand] == ["AS", "5H", "10D", "5C"]
