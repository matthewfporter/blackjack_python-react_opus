import pytest

from app.game.engine import (
    InvalidActionError,
    Outcome,
    Round,
    RoundStatus,
    determine_outcome,
    score_delta,
)
from tests.helpers import cards, stacked_deck

# stacked_deck deals in order: player, dealer, player, dealer, then any extra draws.


def test_player_natural_wins_blackjack_immediately() -> None:
    rnd = Round(stacked_deck("AS", "10H", "KD", "7C"), bet=10)
    assert rnd.status is RoundStatus.FINISHED
    assert rnd.outcome is Outcome.BLACKJACK
    assert rnd.delta == 15  # 3:2


def test_both_naturals_push() -> None:
    rnd = Round(stacked_deck("AS", "AH", "KD", "QC"), bet=10)
    assert rnd.outcome is Outcome.PUSH
    assert rnd.delta == 0


def test_dealer_natural_beats_player_immediately() -> None:
    rnd = Round(stacked_deck("10S", "AH", "9D", "KC"), bet=10)
    assert rnd.is_finished
    assert rnd.outcome is Outcome.LOSS


def test_player_bust_loses_and_dealer_does_not_draw() -> None:
    rnd = Round(stacked_deck("10S", "10H", "6D", "6C", "KS", "5H"), bet=20)
    rnd.hit()
    assert rnd.outcome is Outcome.LOSS
    assert rnd.delta == -20
    assert len(rnd.dealer) == 2


def test_stand_dealer_busts_player_wins() -> None:
    # Player 18; dealer 16 draws a K and busts.
    rnd = Round(stacked_deck("10S", "10H", "8D", "6C", "KS"), bet=10)
    rnd.stand()
    assert [c.code for c in rnd.dealer] == ["10H", "6C", "KS"]
    assert rnd.outcome is Outcome.WIN
    assert rnd.delta == 10


def test_stand_dealer_higher_wins() -> None:
    rnd = Round(stacked_deck("10S", "10H", "7D", "9C"), bet=10)
    rnd.stand()
    assert rnd.outcome is Outcome.LOSS


def test_stand_equal_totals_push() -> None:
    rnd = Round(stacked_deck("10S", "10H", "8D", "8C"), bet=10)
    rnd.stand()
    assert rnd.outcome is Outcome.PUSH


def test_hitting_to_21_stands_automatically() -> None:
    rnd = Round(stacked_deck("5S", "10H", "6D", "7C", "QS"), bet=10)
    rnd.hit()
    assert rnd.is_finished
    assert rnd.outcome is Outcome.WIN  # 21 vs dealer 17


def test_three_card_21_is_a_win_not_blackjack() -> None:
    assert determine_outcome(cards("AS", "5H", "5D"), cards("10S", "9H")) is Outcome.WIN


def test_actions_after_finish_are_rejected() -> None:
    rnd = Round(stacked_deck("AS", "10H", "KD", "7C"), bet=10)
    with pytest.raises(InvalidActionError):
        rnd.hit()
    with pytest.raises(InvalidActionError):
        rnd.stand()


def test_bet_must_be_positive() -> None:
    with pytest.raises(ValueError):
        Round(stacked_deck("2S", "3H", "4D", "5C"), bet=0)


@pytest.mark.parametrize(
    ("outcome", "bet", "delta"),
    [
        (Outcome.WIN, 10, 10),
        (Outcome.LOSS, 10, -10),
        (Outcome.PUSH, 10, 0),
        (Outcome.BLACKJACK, 10, 15),
        (Outcome.BLACKJACK, 5, 7),  # 7.5 rounds down
    ],
)
def test_score_delta(outcome: Outcome, bet: int, delta: int) -> None:
    assert score_delta(outcome, bet) == delta
