"""
Tile definitions for Lanterns: The Harvest Festival.

Each tile has 4 sides (NORTH, EAST, SOUTH, WEST), each with a lantern color.
Some tiles also have a platform (bonus icon) in the center.

The 7 lantern colors match the physical game.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
import random


class Color(str, Enum):
    RED = "red"
    ORANGE = "orange"
    GREEN = "green"
    BLUE = "blue"
    PURPLE = "purple"
    WHITE = "white"
    BLACK = "black"


class Side(str, Enum):
    NORTH = "north"
    EAST = "east"
    SOUTH = "south"
    WEST = "west"


# Clockwise order for rotation
SIDE_ORDER = [Side.NORTH, Side.EAST, Side.SOUTH, Side.WEST]

# Opposite side mapping — used for edge matching
OPPOSITE = {
    Side.NORTH: Side.SOUTH,
    Side.SOUTH: Side.NORTH,
    Side.EAST: Side.WEST,
    Side.WEST: Side.EAST,
}

ALL_COLORS = list(Color)


@dataclass(frozen=True)
class TileDef:
    """Immutable tile definition — the blueprint for a tile."""
    id: int
    north: Color
    east: Color
    south: Color
    west: Color
    platform: bool = False

    def side(self, s: Side) -> Color:
        return getattr(self, s.value)

    def sides(self) -> dict[Side, Color]:
        return {s: self.side(s) for s in Side}


@dataclass
class PlacedTile:
    """A tile placed on the board at a position with a rotation."""
    tile_def: TileDef
    row: int
    col: int
    rotation: int = 0  # 0, 1, 2, 3 = number of 90° clockwise rotations

    def color_at(self, side: Side) -> Color:
        """Get the color at a side after rotation."""
        idx = SIDE_ORDER.index(side)
        # Rotate backwards to find the original side
        original_idx = (idx - self.rotation) % 4
        original_side = SIDE_ORDER[original_idx]
        return self.tile_def.side(original_side)

    def sides(self) -> dict[Side, Color]:
        return {s: self.color_at(s) for s in Side}


# ---------------------------------------------------------------------------
# Tile Definitions
# ---------------------------------------------------------------------------
# The physical game has 36 lake tiles + 1 starting tile.
# Each tile has 4 colored quadrants. Some have a platform (center bonus).
# These are based on the actual game's tile distribution.
#
# Color distribution across tiles is balanced to ensure each color appears
# roughly equally across all tile sides.
# ---------------------------------------------------------------------------

def _make_tile(id: int, n: Color, e: Color, s: Color, w: Color, platform: bool = False) -> TileDef:
    return TileDef(id=id, north=n, east=e, south=s, west=w, platform=platform)


C = Color  # shorthand

# Starting tile (special — always placed first, has the boat)
STARTING_TILE = _make_tile(0, C.RED, C.GREEN, C.BLUE, C.ORANGE, platform=False)

# 36 lake tiles — designed for balanced color distribution
# Each color should appear ~20-21 times across all 144 tile sides (36 tiles × 4 sides)
LAKE_TILES: list[TileDef] = [
    # Tiles 1-6: All four unique colors (no repeats on tile)
    _make_tile(1,  C.RED,    C.BLUE,   C.GREEN,  C.ORANGE),
    _make_tile(2,  C.RED,    C.PURPLE, C.GREEN,  C.WHITE),
    _make_tile(3,  C.RED,    C.BLACK,  C.BLUE,   C.WHITE),
    _make_tile(4,  C.ORANGE, C.PURPLE, C.BLACK,  C.GREEN),
    _make_tile(5,  C.ORANGE, C.WHITE,  C.PURPLE, C.BLUE),
    _make_tile(6,  C.BLACK,  C.GREEN,  C.WHITE,  C.PURPLE),

    # Tiles 7-12: Platform tiles (have bonus center icon)
    _make_tile(7,  C.RED,    C.ORANGE, C.BLUE,   C.PURPLE, platform=True),
    _make_tile(8,  C.GREEN,  C.WHITE,  C.RED,    C.BLACK,  platform=True),
    _make_tile(9,  C.BLUE,   C.ORANGE, C.BLACK,  C.WHITE,  platform=True),
    _make_tile(10, C.PURPLE, C.RED,    C.ORANGE, C.GREEN,  platform=True),
    _make_tile(11, C.WHITE,  C.BLACK,  C.GREEN,  C.BLUE,   platform=True),
    _make_tile(12, C.BLACK,  C.PURPLE, C.WHITE,  C.RED,    platform=True),

    # Tiles 13-18: Two colors repeated
    _make_tile(13, C.RED,    C.RED,    C.BLUE,   C.GREEN),
    _make_tile(14, C.BLUE,   C.BLUE,   C.ORANGE, C.WHITE),
    _make_tile(15, C.GREEN,  C.GREEN,  C.PURPLE, C.RED),
    _make_tile(16, C.ORANGE, C.ORANGE, C.BLACK,  C.BLUE),
    _make_tile(17, C.PURPLE, C.PURPLE, C.WHITE,  C.BLACK),
    _make_tile(18, C.WHITE,  C.WHITE,  C.RED,    C.ORANGE),

    # Tiles 19-24: Different two-repeat patterns
    _make_tile(19, C.BLACK,  C.RED,    C.BLACK,  C.GREEN),
    _make_tile(20, C.RED,    C.ORANGE, C.RED,    C.PURPLE),
    _make_tile(21, C.BLUE,   C.GREEN,  C.BLUE,   C.WHITE),
    _make_tile(22, C.ORANGE, C.PURPLE, C.ORANGE, C.BLACK),
    _make_tile(23, C.GREEN,  C.BLACK,  C.GREEN,  C.WHITE,  platform=True),
    _make_tile(24, C.PURPLE, C.BLUE,   C.PURPLE, C.RED,    platform=True),

    # Tiles 25-30: Various mixes
    _make_tile(25, C.WHITE,  C.ORANGE, C.BLACK,  C.RED),
    _make_tile(26, C.BLACK,  C.WHITE,  C.ORANGE, C.BLUE),
    _make_tile(27, C.RED,    C.GREEN,  C.PURPLE, C.BLACK),
    _make_tile(28, C.BLUE,   C.RED,    C.WHITE,  C.ORANGE, platform=True),
    _make_tile(29, C.GREEN,  C.PURPLE, C.RED,    C.BLUE),
    _make_tile(30, C.ORANGE, C.BLACK,  C.GREEN,  C.PURPLE),

    # Tiles 31-36: Final set
    _make_tile(31, C.PURPLE, C.ORANGE, C.BLUE,   C.WHITE),
    _make_tile(32, C.WHITE,  C.BLUE,   C.BLACK,  C.GREEN),
    _make_tile(33, C.BLACK,  C.RED,    C.ORANGE, C.PURPLE, platform=True),
    _make_tile(34, C.GREEN,  C.WHITE,  C.PURPLE, C.ORANGE),
    _make_tile(35, C.BLUE,   C.BLACK,  C.RED,    C.WHITE),
    _make_tile(36, C.ORANGE, C.GREEN,  C.BLACK,  C.BLUE,   platform=True),
]


def create_draw_pile(num_players: int, seed: int | None = None) -> list[TileDef]:
    """
    Create a shuffled draw pile appropriate for the player count.

    Physical game rules:
    - 2 players: 16 tiles used (20 removed)
    - 3 players: 18 tiles used (18 removed)
    - 4 players: 20 tiles used (16 removed)

    Each player gets 3 tiles for their starting hand.
    Remaining tiles after dealing form the draw pile.
    """
    tiles_per_player_count = {2: 16, 3: 18, 4: 20}
    num_tiles = tiles_per_player_count.get(num_players, 20)

    rng = random.Random(seed)
    shuffled = list(LAKE_TILES)
    rng.shuffle(shuffled)

    # Take only the number needed for this player count
    return shuffled[:num_tiles]


def get_adjacent_position(row: int, col: int, side: Side) -> tuple[int, int]:
    """Get the (row, col) of the position adjacent to (row, col) on the given side."""
    if side == Side.NORTH:
        return (row - 1, col)
    elif side == Side.SOUTH:
        return (row + 1, col)
    elif side == Side.EAST:
        return (row, col + 1)
    elif side == Side.WEST:
        return (row, col - 1)
