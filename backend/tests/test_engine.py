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


# --- Splitting -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("first", "second", "allowed"),
    [
        ("8S", "8D", True),  # same rank
        ("AS", "AD", True),
        ("KS", "QD", True),  # same value, different rank
        ("10S", "JD", True),
        ("9S", "8D", False),
        ("AS", "KD", False),  # natural; also different values
    ],
)
def test_can_split_on_equal_value(first: str, second: str, allowed: bool) -> None:
    # Dealer 9 + 7 so a player natural is the only way the round ends at the deal.
    rnd = Round(stacked_deck(first, "9H", second, "7C"), bet=10)
    assert rnd.can_split is allowed


def test_split_deals_one_card_to_each_hand_and_doubles_stake() -> None:
    rnd = Round(stacked_deck("8S", "9H", "8D", "7C", "3C", "10D"), bet=10)
    rnd.split()

    assert rnd.is_split
    assert [[c.code for c in h.cards] for h in rnd.hands] == [["8S", "3C"], ["8D", "10D"]]
    assert rnd.total_bet == 20
    assert rnd.active_index == 0
    assert not rnd.can_split


def test_play_moves_from_first_hand_to_second() -> None:
    rnd = Round(stacked_deck("8S", "9H", "8D", "7C", "3C", "10D", "9S", "5H"), bet=10)
    rnd.split()
    rnd.hit()  # 8+3+9 = 20, still first hand
    assert rnd.active_index == 0
    rnd.stand()
    assert rnd.active_index == 1
    assert rnd.status is RoundStatus.PLAYER_TURN
    rnd.stand()
    assert rnd.is_finished
    assert [c.code for c in rnd.dealer] == ["9H", "7C", "5H"]  # dealer drew once, after both


def test_bust_on_first_hand_moves_to_second() -> None:
    rnd = Round(stacked_deck("8S", "9H", "8D", "7C", "6C", "2D", "KS"), bet=10)
    rnd.split()  # hands 8+6=14, 8+2=10
    rnd.hit()  # 14 + K = bust
    assert rnd.hands[0].done
    assert rnd.active_index == 1


def test_split_aces_get_one_card_each_and_stand() -> None:
    # Player A-A vs dealer 9 + 8 (17). Split hands get K and 5; round finishes immediately.
    rnd = Round(stacked_deck("AS", "9H", "AD", "8C", "KC", "5D"), bet=10)
    rnd.split()
    assert rnd.is_finished
    assert [len(h.cards) for h in rnd.hands] == [2, 2]
    with pytest.raises(InvalidActionError):
        rnd.hit()


def test_split_21_pays_as_win_not_blackjack() -> None:
    rnd = Round(stacked_deck("AS", "9H", "AD", "8C", "KC", "5D"), bet=10)
    rnd.split()
    # A+K = 21 -> WIN (1:1), A+5 = 16 -> LOSS against 17.
    assert [h.outcome for h in rnd.hands] == [Outcome.WIN, Outcome.LOSS]
    assert [h.delta for h in rnd.hands] == [10, -10]
    assert rnd.delta == 0
    assert rnd.outcome is None  # no single outcome for a split round


def test_split_hand_dealt_21_stands_automatically() -> None:
    # K-Q split; first hand gets an Ace (21) and stands, play moves to the second hand.
    rnd = Round(stacked_deck("KS", "9H", "QD", "8C", "AC", "5D"), bet=10)
    rnd.split()
    assert rnd.hands[0].done
    assert rnd.active_index == 1


def test_both_split_hands_bust_dealer_does_not_draw() -> None:
    rnd = Round(stacked_deck("8S", "10H", "8D", "6C", "6S", "7D", "KS", "QH", "5C"), bet=10)
    rnd.split()  # 14 and 15
    rnd.hit()  # 14 + K = bust
    rnd.hit()  # 15 + Q = bust
    assert rnd.is_finished
    assert [h.outcome for h in rnd.hands] == [Outcome.LOSS, Outcome.LOSS]
    assert len(rnd.dealer) == 2
    assert rnd.delta == -20


def test_split_rejected_after_hitting() -> None:
    rnd = Round(stacked_deck("4S", "9H", "4D", "7C", "2C"), bet=10)
    rnd.hit()
    with pytest.raises(InvalidActionError):
        rnd.split()


def test_split_rejected_twice() -> None:
    rnd = Round(stacked_deck("8S", "9H", "8D", "7C", "8C", "2D"), bet=10)
    rnd.split()  # first hand is 8-8 again
    with pytest.raises(InvalidActionError):
        rnd.split()


def test_split_hand_scores_against_dealer_natural_rule() -> None:
    assert determine_outcome(cards("AS", "KH"), cards("10S", "9H"), split_hand=True) is Outcome.WIN
    assert determine_outcome(cards("AS", "KH"), cards("10S", "9H")) is Outcome.BLACKJACK
