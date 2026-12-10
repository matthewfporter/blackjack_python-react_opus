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
    rnd = Round(stacked_deck("AS", "10H", "KD", "7C"), bets=[10])
    assert rnd.status is RoundStatus.FINISHED
    assert rnd.seats[0].outcome is Outcome.BLACKJACK
    assert rnd.seats[0].delta == 15  # 3:2


def test_both_naturals_push() -> None:
    rnd = Round(stacked_deck("AS", "AH", "KD", "QC"), bets=[10])
    assert rnd.seats[0].outcome is Outcome.PUSH
    assert rnd.seats[0].delta == 0


def test_dealer_natural_beats_player_immediately() -> None:
    rnd = Round(stacked_deck("10S", "AH", "9D", "KC"), bets=[10])
    assert rnd.is_finished
    assert rnd.seats[0].outcome is Outcome.LOSS


def test_player_bust_loses_and_dealer_does_not_draw() -> None:
    rnd = Round(stacked_deck("10S", "10H", "6D", "6C", "KS", "5H"), bets=[20])
    rnd.hit()
    assert rnd.seats[0].outcome is Outcome.LOSS
    assert rnd.seats[0].delta == -20
    assert len(rnd.dealer) == 2


def test_stand_dealer_busts_player_wins() -> None:
    # Player 18; dealer 16 draws a K and busts.
    rnd = Round(stacked_deck("10S", "10H", "8D", "6C", "KS"), bets=[10])
    rnd.stand()
    assert [c.code for c in rnd.dealer] == ["10H", "6C", "KS"]
    assert rnd.seats[0].outcome is Outcome.WIN
    assert rnd.seats[0].delta == 10


def test_stand_dealer_higher_wins() -> None:
    rnd = Round(stacked_deck("10S", "10H", "7D", "9C"), bets=[10])
    rnd.stand()
    assert rnd.seats[0].outcome is Outcome.LOSS


def test_stand_equal_totals_push() -> None:
    rnd = Round(stacked_deck("10S", "10H", "8D", "8C"), bets=[10])
    rnd.stand()
    assert rnd.seats[0].outcome is Outcome.PUSH


def test_hitting_to_21_stands_automatically() -> None:
    rnd = Round(stacked_deck("5S", "10H", "6D", "7C", "QS"), bets=[10])
    rnd.hit()
    assert rnd.is_finished
    assert rnd.seats[0].outcome is Outcome.WIN  # 21 vs dealer 17


def test_three_card_21_is_a_win_not_blackjack() -> None:
    assert determine_outcome(cards("AS", "5H", "5D"), cards("10S", "9H")) is Outcome.WIN


def test_actions_after_finish_are_rejected() -> None:
    rnd = Round(stacked_deck("AS", "10H", "KD", "7C"), bets=[10])
    with pytest.raises(InvalidActionError):
        rnd.hit()
    with pytest.raises(InvalidActionError):
        rnd.stand()


def test_bet_must_be_positive() -> None:
    with pytest.raises(ValueError):
        Round(stacked_deck("2S", "3H", "4D", "5C"), bets=[0])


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
    rnd = Round(stacked_deck(first, "9H", second, "7C"), bets=[10])
    assert rnd.can_split is allowed


def test_split_deals_one_card_to_each_hand_and_doubles_stake() -> None:
    rnd = Round(stacked_deck("8S", "9H", "8D", "7C", "3C", "10D"), bets=[10])
    rnd.split()

    assert rnd.seats[0].is_split
    assert [[c.code for c in h.cards] for h in rnd.seats[0].hands] == [["8S", "3C"], ["8D", "10D"]]
    assert rnd.seats[0].total_bet == 20
    assert rnd.active_hand == 0
    assert not rnd.can_split


def test_play_moves_from_first_hand_to_second() -> None:
    rnd = Round(stacked_deck("8S", "9H", "8D", "7C", "3C", "10D", "9S", "5H"), bets=[10])
    rnd.split()
    rnd.hit()  # 8+3+9 = 20, still first hand
    assert rnd.active_hand == 0
    rnd.stand()
    assert rnd.active_hand == 1
    assert rnd.status is RoundStatus.PLAYER_TURN
    rnd.stand()
    assert rnd.is_finished
    assert [c.code for c in rnd.dealer] == ["9H", "7C", "5H"]  # dealer drew once, after both


def test_bust_on_first_hand_moves_to_second() -> None:
    rnd = Round(stacked_deck("8S", "9H", "8D", "7C", "6C", "2D", "KS"), bets=[10])
    rnd.split()  # hands 8+6=14, 8+2=10
    rnd.hit()  # 14 + K = bust
    assert rnd.seats[0].hands[0].done
    assert rnd.active_hand == 1


def test_split_aces_get_one_card_each_and_stand() -> None:
    # Player A-A vs dealer 9 + 8 (17). Split hands get K and 5; round finishes immediately.
    rnd = Round(stacked_deck("AS", "9H", "AD", "8C", "KC", "5D"), bets=[10])
    rnd.split()
    assert rnd.is_finished
    assert [len(h.cards) for h in rnd.seats[0].hands] == [2, 2]
    with pytest.raises(InvalidActionError):
        rnd.hit()


def test_split_21_pays_as_win_not_blackjack() -> None:
    rnd = Round(stacked_deck("AS", "9H", "AD", "8C", "KC", "5D"), bets=[10])
    rnd.split()
    # A+K = 21 -> WIN (1:1), A+5 = 16 -> LOSS against 17.
    assert [h.outcome for h in rnd.seats[0].hands] == [Outcome.WIN, Outcome.LOSS]
    assert [h.delta for h in rnd.seats[0].hands] == [10, -10]
    assert rnd.seats[0].delta == 0
    assert rnd.seats[0].outcome is None  # no single outcome for a split round


def test_split_hand_dealt_21_stands_automatically() -> None:
    # K-Q split; first hand gets an Ace (21) and stands, play moves to the second hand.
    rnd = Round(stacked_deck("KS", "9H", "QD", "8C", "AC", "5D"), bets=[10])
    rnd.split()
    assert rnd.seats[0].hands[0].done
    assert rnd.active_hand == 1


def test_both_split_hands_bust_dealer_does_not_draw() -> None:
    rnd = Round(stacked_deck("8S", "10H", "8D", "6C", "6S", "7D", "KS", "QH", "5C"), bets=[10])
    rnd.split()  # 14 and 15
    rnd.hit()  # 14 + K = bust
    rnd.hit()  # 15 + Q = bust
    assert rnd.is_finished
    assert [h.outcome for h in rnd.seats[0].hands] == [Outcome.LOSS, Outcome.LOSS]
    assert len(rnd.dealer) == 2
    assert rnd.seats[0].delta == -20


def test_split_rejected_after_hitting() -> None:
    rnd = Round(stacked_deck("4S", "9H", "4D", "7C", "2C"), bets=[10])
    rnd.hit()
    with pytest.raises(InvalidActionError):
        rnd.split()


def test_split_rejected_twice() -> None:
    rnd = Round(stacked_deck("8S", "9H", "8D", "7C", "8C", "2D"), bets=[10])
    rnd.split()  # first hand is 8-8 again
    with pytest.raises(InvalidActionError):
        rnd.split()


def test_split_hand_scores_against_dealer_natural_rule() -> None:
    assert determine_outcome(cards("AS", "KH"), cards("10S", "9H"), split_hand=True) is Outcome.WIN
    assert determine_outcome(cards("AS", "KH"), cards("10S", "9H")) is Outcome.BLACKJACK


# --- Two seats ---------------------------------------------------------------------------
# Deal order with two seats: seat 1, seat 2, dealer, seat 1, seat 2, dealer, then draws.


def test_two_seats_are_dealt_in_turn() -> None:
    rnd = Round(stacked_deck("10S", "9S", "6H", "7D", "8D", "10C"), bets=[10, 25])
    assert [c.code for c in rnd.seats[0].hands[0].cards] == ["10S", "7D"]
    assert [c.code for c in rnd.seats[1].hands[0].cards] == ["9S", "8D"]
    assert [c.code for c in rnd.dealer] == ["6H", "10C"]
    assert (rnd.active_seat, rnd.active_hand) == (0, 0)


def test_play_passes_to_second_seat_then_dealer_plays_once() -> None:
    # Seat 1: 10+7 = 17, seat 2: 9+8 = 17, dealer 6+10 = 16 draws 3 -> 19.
    rnd = Round(stacked_deck("10S", "9S", "6H", "7D", "8D", "10C", "3C"), bets=[10, 25])
    rnd.stand()
    assert (rnd.active_seat, rnd.active_hand) == (1, 0)
    assert len(rnd.dealer) == 2
    rnd.stand()
    assert rnd.is_finished
    assert [c.code for c in rnd.dealer] == ["6H", "10C", "3C"]
    assert [s.outcome for s in rnd.seats] == [Outcome.LOSS, Outcome.LOSS]
    assert [s.delta for s in rnd.seats] == [-10, -25]


def test_seats_settle_independently() -> None:
    # Seat 1: 10+9 = 19 (win), seat 2: 9+5 = 14 hits K (bust). Dealer 10+8 = 18.
    rnd = Round(stacked_deck("10S", "9S", "10H", "9D", "5D", "8C", "KC"), bets=[10, 20])
    rnd.stand()
    rnd.hit()
    assert rnd.is_finished
    assert [s.outcome for s in rnd.seats] == [Outcome.WIN, Outcome.LOSS]
    assert [s.delta for s in rnd.seats] == [10, -20]


def test_dealer_still_draws_when_only_one_seat_busts() -> None:
    # Seat 1 busts; seat 2 stands on 17; dealer 16 must still draw.
    rnd = Round(stacked_deck("10S", "10D", "6H", "6C", "7S", "10C", "KH", "9D"), bets=[10, 10])
    rnd.hit()  # 16 + K = bust, turn passes to seat 2
    assert rnd.active_seat == 1
    rnd.stand()
    assert [c.code for c in rnd.dealer] == ["6H", "10C", "9D"]  # dealer busts on 25
    assert [s.outcome for s in rnd.seats] == [Outcome.LOSS, Outcome.WIN]


def test_dealer_does_not_draw_when_every_seat_busts() -> None:
    rnd = Round(stacked_deck("10S", "10D", "6H", "6C", "6S", "10C", "KH", "QD"), bets=[10, 10])
    rnd.hit()
    rnd.hit()
    assert rnd.is_finished
    assert len(rnd.dealer) == 2


def test_natural_settles_only_its_own_seat() -> None:
    # Seat 1: A+K natural; seat 2: 9+7 = 16 still to play. Dealer 10+7.
    rnd = Round(stacked_deck("AS", "9S", "10H", "KD", "7D", "7C", "2C"), bets=[10, 10])
    assert not rnd.is_finished
    assert (rnd.active_seat, rnd.active_hand) == (1, 0)
    rnd.hit()  # 16 + 2 = 18
    rnd.stand()
    assert [s.outcome for s in rnd.seats] == [Outcome.BLACKJACK, Outcome.WIN]
    assert rnd.seats[0].delta == 15


def test_natural_is_not_a_live_hand_for_the_dealer() -> None:
    # Seat 1 natural, seat 2 busts: nothing depends on the dealer, so the dealer doesn't draw.
    rnd = Round(stacked_deck("AS", "10S", "10H", "KD", "6D", "6C", "KC"), bets=[10, 10])
    rnd.hit()  # 16 + K = bust
    assert rnd.is_finished
    assert len(rnd.dealer) == 2
    assert [s.outcome for s in rnd.seats] == [Outcome.BLACKJACK, Outcome.LOSS]


def test_every_seat_natural_ends_round_at_once() -> None:
    rnd = Round(stacked_deck("AS", "KS", "10H", "KD", "AD", "7C"), bets=[10, 10])
    assert rnd.is_finished
    assert [s.outcome for s in rnd.seats] == [Outcome.BLACKJACK, Outcome.BLACKJACK]
    assert len(rnd.dealer) == 2


def test_dealer_natural_settles_every_seat() -> None:
    rnd = Round(stacked_deck("AS", "9S", "AH", "KD", "7D", "KC"), bets=[10, 10])
    assert rnd.is_finished
    assert [s.outcome for s in rnd.seats] == [Outcome.PUSH, Outcome.LOSS]


def test_second_seat_can_split_on_its_turn() -> None:
    # Seat 1: 10+7; seat 2: 8+8; dealer 9+7. Seat 2 can split only once it's their turn.
    rnd = Round(stacked_deck("10S", "8S", "9H", "7D", "8D", "7C", "3C", "10D"), bets=[10, 25])
    assert not rnd.can_split
    rnd.stand()
    assert rnd.can_split
    rnd.split()
    assert rnd.seats[1].total_bet == 50
    assert (rnd.active_seat, rnd.active_hand) == (1, 0)
    assert [[c.code for c in h.cards] for h in rnd.seats[1].hands] == [["8S", "3C"], ["8D", "10D"]]


def test_round_needs_a_seat() -> None:
    with pytest.raises(ValueError):
        Round(stacked_deck("2S", "3H", "4D", "5C"), bets=[])
