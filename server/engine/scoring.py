"""
Scoring and dedication validation for Lanterns.

Three ways to dedicate (trade in) lantern cards for VP:
1. Seven Unique — 1 of each of the 7 colors
2. Three Pairs — 3 pairs, each pair a different color (6 cards total)
3. Four of a Kind — 4 cards of the same color
"""
from __future__ import annotations

from .tiles import Color, ALL_COLORS
from .cards import PlayerHand, DedicationType


def can_dedicate_seven_unique(hand: PlayerHand) -> bool:
    """Check if player has at least 1 of each of the 7 colors."""
    return all(hand.card_count(c) >= 1 for c in Color)


def can_dedicate_three_pairs(hand: PlayerHand) -> bool:
    """Check if player has at least 3 different colors with 2+ cards each."""
    pairs = sum(1 for c in Color if hand.card_count(c) >= 2)
    return pairs >= 3


def can_dedicate_four_of_a_kind(hand: PlayerHand) -> bool:
    """Check if player has 4+ cards of any single color."""
    return any(hand.card_count(c) >= 4 for c in Color)


def can_dedicate(hand: PlayerHand, dedication_type: str) -> bool:
    """Check if a dedication of the given type is possible."""
    if dedication_type == DedicationType.SEVEN_UNIQUE:
        return can_dedicate_seven_unique(hand)
    elif dedication_type == DedicationType.THREE_PAIRS:
        return can_dedicate_three_pairs(hand)
    elif dedication_type == DedicationType.FOUR_OF_A_KIND:
        return can_dedicate_four_of_a_kind(hand)
    return False


def available_dedications(hand: PlayerHand) -> list[str]:
    """Return list of dedication types the player can currently make."""
    result = []
    for dt in [DedicationType.SEVEN_UNIQUE, DedicationType.THREE_PAIRS, DedicationType.FOUR_OF_A_KIND]:
        if can_dedicate(hand, dt):
            result.append(dt)
    return result


def execute_dedication(hand: PlayerHand, dedication_type: str, colors: list[Color]) -> bool:
    """
    Execute a dedication, removing the specified cards from the player's hand.

    For Seven Unique: colors should be one of each (7 colors)
    For Three Pairs: colors should be 3 pairs (6 cards, colors can repeat in pairs)
    For Four of a Kind: colors should be 4 of one color

    Returns True if valid and executed, False otherwise.
    """
    if not _validate_dedication_cards(dedication_type, colors):
        return False

    # Check player actually has all the cards
    needed: dict[Color, int] = {}
    for c in colors:
        needed[c] = needed.get(c, 0) + 1

    for c, count in needed.items():
        if hand.card_count(c) < count:
            return False

    # Remove the cards
    for c in colors:
        hand.remove_card(c)

    return True


def _validate_dedication_cards(dedication_type: str, colors: list[Color]) -> bool:
    """Validate that the submitted cards match the dedication requirements."""
    if dedication_type == DedicationType.SEVEN_UNIQUE:
        if len(colors) != 7:
            return False
        return len(set(colors)) == 7

    elif dedication_type == DedicationType.THREE_PAIRS:
        if len(colors) != 6:
            return False
        counts: dict[Color, int] = {}
        for c in colors:
            counts[c] = counts.get(c, 0) + 1
        # Must be exactly 3 different colors, each with count 2
        return len(counts) == 3 and all(v == 2 for v in counts.values())

    elif dedication_type == DedicationType.FOUR_OF_A_KIND:
        if len(colors) != 4:
            return False
        return len(set(colors)) == 1

    return False


def must_dedicate(hand: PlayerHand) -> bool:
    """
    Player must dedicate if they hold more than 12 lantern cards.
    This is a forced rule to prevent hoarding.
    """
    return hand.card_count() > 12
