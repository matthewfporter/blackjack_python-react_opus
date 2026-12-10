"""Player names: the only identity in this game (no passwords)."""

NAME_MAX_LENGTH = 30


def clean_name(name: str) -> str:
    """Trim and collapse inner whitespace: '  Alice   Smith ' -> 'Alice Smith'."""
    return " ".join(name.split())


def name_key(name: str) -> str:
    """Lookup key: names match regardless of case or spacing ('alice ' == 'Alice')."""
    return clean_name(name).casefold()


def validate_name(name: str) -> str:
    cleaned = clean_name(name)
    if not cleaned:
        raise ValueError("Name can't be empty")
    if len(cleaned) > NAME_MAX_LENGTH:
        raise ValueError(f"Name can be at most {NAME_MAX_LENGTH} characters")
    return cleaned
