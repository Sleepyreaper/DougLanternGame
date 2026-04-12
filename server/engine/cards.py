"""
Card supply and dedication token management for Lanterns.

Lantern cards: 8 cards per color × 7 colors = 56 total
Cards removed for fewer players to maintain scarcity.

Dedication tokens: 3 types with diminishing VP values.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from .tiles import Color, ALL_COLORS


# ---------------------------------------------------------------------------
# Lantern Card Supply
# ---------------------------------------------------------------------------

CARDS_PER_COLOR = 8

# Cards to remove per color for fewer players (physical game rules)
CARDS_TO_REMOVE = {
    2: 3,  # Remove 3 of each color → 5 per color
    3: 1,  # Remove 1 of each color → 7 per color
    4: 0,  # Use all 8 per color
}


@dataclass
class CardSupply:
    """
    The shared supply of lantern cards (face-up piles by color).
    Players draw from here when they receive cards.
    """
    piles: dict[Color, int] = field(default_factory=dict)

    @classmethod
    def create(cls, num_players: int) -> "CardSupply":
        remove = CARDS_TO_REMOVE.get(num_players, 0)
        per_color = CARDS_PER_COLOR - remove
        return cls(piles={c: per_color for c in Color})

    def available(self, color: Color) -> int:
        return self.piles.get(color, 0)

    def take(self, color: Color) -> bool:
        """Take a card from supply. Returns True if successful."""
        if self.piles.get(color, 0) > 0:
            self.piles[color] -= 1
            return True
        return False

    def return_card(self, color: Color) -> None:
        """Return a card to the supply."""
        self.piles[color] = self.piles.get(color, 0) + 1

    def return_cards(self, colors: list[Color]) -> None:
        for c in colors:
            self.return_card(c)

    def to_dict(self) -> dict:
        return {c.value: count for c, count in self.piles.items()}


# ---------------------------------------------------------------------------
# Dedication Tokens (Victory Point scoring tiles)
# ---------------------------------------------------------------------------

# Three types of dedications with descending VP values.
# Full stacks (4 players), then remove dot-marked tokens for fewer players.
# Pattern: top, -1(4•), same, -1(3•), same, -1(3•), same, -1, -1
# 3 players: remove 4-dot token → 8 per stack
# 2 players: remove 4-dot + both 3-dot tokens → 6 per stack

# "Four of a Kind" — 4 cards of same color
FOUR_OF_A_KIND_VALUES = {
    4: [8, 7, 7, 6, 6, 5, 5, 4, 3],     # 4 players — all 9 tokens
    3: [8, 7, 6, 6, 5, 5, 4, 3],         # 3 players — remove 4-dot (first 7)
    2: [8, 7, 6, 5, 4, 3],               # 2 players — remove 4-dot + both 3-dot
}

# "Three Pairs" — 3 pairs of different colors (6 cards)
THREE_PAIRS_VALUES = {
    4: [9, 8, 8, 7, 7, 6, 6, 5, 4],     # 4 players — all 9 tokens
    3: [9, 8, 7, 7, 6, 6, 5, 4],         # 3 players — remove 4-dot (first 8)
    2: [9, 8, 7, 6, 5, 4],               # 2 players — remove 4-dot + both 3-dot
}

# "Seven Unique" — 1 of each of the 7 colors
SEVEN_UNIQUE_VALUES = {
    4: [10, 9, 9, 8, 8, 7, 7, 6, 5],    # 4 players — all 9 tokens
    3: [10, 9, 8, 8, 7, 7, 6, 5],        # 3 players — remove 4-dot (first 9)
    2: [10, 9, 8, 7, 6, 5],              # 2 players — remove 4-dot + both 3-dot
}

# Generic dedication tokens — worth 4 each, available when a stack is empty
GENERIC_VALUE = 4
GENERIC_COUNT = 3


class DedicationType(str):
    FOUR_OF_A_KIND = "four_of_a_kind"
    THREE_PAIRS = "three_pairs"
    SEVEN_UNIQUE = "seven_unique"


@dataclass
class DedicationStacks:
    """Manages the three stacks of dedication tokens."""
    four_of_a_kind: list[int] = field(default_factory=list)  # Top = index 0
    three_pairs: list[int] = field(default_factory=list)
    seven_unique: list[int] = field(default_factory=list)
    generic: int = GENERIC_COUNT

    @classmethod
    def create(cls, num_players: int) -> "DedicationStacks":
        np = min(max(num_players, 2), 4)
        return cls(
            four_of_a_kind=list(FOUR_OF_A_KIND_VALUES[np]),
            three_pairs=list(THREE_PAIRS_VALUES[np]),
            seven_unique=list(SEVEN_UNIQUE_VALUES[np]),
            generic=GENERIC_COUNT,
        )

    def peek(self, dedication_type: str) -> Optional[int]:
        """See the top value of a dedication stack without taking it."""
        stack = self._get_stack(dedication_type)
        return stack[0] if stack else None

    def take(self, dedication_type: str) -> Optional[int]:
        """Take the top dedication token. Returns VP value or None if empty."""
        stack = self._get_stack(dedication_type)
        if stack:
            return stack.pop(0)
        # If main stack empty, take from generic
        if self.generic > 0:
            self.generic -= 1
            return GENERIC_VALUE
        return None

    def is_empty(self, dedication_type: str) -> bool:
        return len(self._get_stack(dedication_type)) == 0

    def _get_stack(self, dedication_type: str) -> list[int]:
        if dedication_type == DedicationType.FOUR_OF_A_KIND:
            return self.four_of_a_kind
        elif dedication_type == DedicationType.THREE_PAIRS:
            return self.three_pairs
        elif dedication_type == DedicationType.SEVEN_UNIQUE:
            return self.seven_unique
        raise ValueError(f"Unknown dedication type: {dedication_type}")

    def to_dict(self) -> dict:
        return {
            "four_of_a_kind": list(self.four_of_a_kind),
            "three_pairs": list(self.three_pairs),
            "seven_unique": list(self.seven_unique),
            "generic_remaining": self.generic,
        }


# ---------------------------------------------------------------------------
# Player Hand (lantern cards + favor tokens + earned VP)
# ---------------------------------------------------------------------------

@dataclass
class PlayerHand:
    """A player's inventory of lantern cards, favor tokens, and VP."""
    cards: dict[Color, int] = field(default_factory=lambda: {c: 0 for c in Color})
    favor_tokens: int = 0
    dedications: list[int] = field(default_factory=list)  # VP values earned

    def add_card(self, color: Color) -> None:
        self.cards[color] = self.cards.get(color, 0) + 1

    def remove_card(self, color: Color) -> bool:
        if self.cards.get(color, 0) > 0:
            self.cards[color] -= 1
            return True
        return False

    def card_count(self, color: Optional[Color] = None) -> int:
        if color:
            return self.cards.get(color, 0)
        return sum(self.cards.values())

    def add_favor(self, count: int = 1) -> None:
        self.favor_tokens += count

    def spend_favors(self, count: int = 2) -> bool:
        if self.favor_tokens >= count:
            self.favor_tokens -= count
            return True
        return False

    @property
    def total_vp(self) -> int:
        return sum(self.dedications)

    def cards_to_dict(self) -> dict:
        return {c.value: count for c, count in self.cards.items()}

    def to_dict(self) -> dict:
        return {
            "cards": self.cards_to_dict(),
            "favor_tokens": self.favor_tokens,
            "dedications": list(self.dedications),
            "total_vp": self.total_vp,
        }
