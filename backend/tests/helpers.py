from app.game.cards import Card, Deck


def cards(*codes: str) -> list[Card]:
    return [Card.from_code(code) for code in codes]


def stacked_deck(*codes: str) -> Deck:
    """A deck that deals in the given order: player, dealer, player, dealer, then hits."""
    return Deck(cards(*codes))
