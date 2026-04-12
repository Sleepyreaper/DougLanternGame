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

# Starting tile (special — always placed first, has a boat in the center)
# Red (south) faces the first player.
STARTING_TILE = _make_tile(0, C.BLACK, C.BLUE, C.RED, C.WHITE, platform=False)

# 36 lake tiles — canonical definitions from the physical game.
# DO NOT MODIFY tile colors or tower assignments.
LAKE_TILES: list[TileDef] = [
    # --- Tower tiles (11) ---
    # Orange towers (2)
    _make_tile(1,  C.RED,    C.BLACK,  C.RED,    C.ORANGE, platform=True),   # Orange Tower 1
    _make_tile(2,  C.GREEN,  C.WHITE,  C.GREEN,  C.ORANGE, platform=True),   # Orange Tower 2
    # Skeleton towers (3)
    _make_tile(3,  C.WHITE,  C.BLACK,  C.WHITE,  C.BLACK,  platform=True),   # Skeleton Tower 1
    _make_tile(4,  C.WHITE,  C.ORANGE, C.PURPLE, C.WHITE,  platform=True),   # Skeleton Tower 2
    _make_tile(5,  C.PURPLE, C.RED,    C.BLACK,  C.BLACK,  platform=True),   # Skeleton Tower 3
    # Dragon towers (3)
    _make_tile(6,  C.PURPLE, C.GREEN,  C.PURPLE, C.BLUE,   platform=True),   # Dragon Tower 1
    _make_tile(7,  C.GREEN,  C.PURPLE, C.PURPLE, C.RED,    platform=True),   # Dragon Tower 2
    _make_tile(8,  C.GREEN,  C.RED,    C.RED,    C.GREEN,  platform=True),   # Dragon Tower 3
    # Warp towers (3)
    _make_tile(9,  C.WHITE,  C.BLUE,   C.BLACK,  C.BLUE,   platform=True),   # Warp Tower 1
    _make_tile(10, C.ORANGE, C.BLUE,   C.WHITE,  C.ORANGE, platform=True),   # Warp Tower 2
    _make_tile(11, C.ORANGE, C.BLUE,   C.ORANGE, C.BLUE,   platform=True),   # Warp Tower 3

    # --- Non-tower tiles (24) ---
    _make_tile(12, C.BLUE,   C.RED,    C.WHITE,  C.BLACK),
    _make_tile(13, C.BLUE,   C.GREEN,  C.BLUE,   C.ORANGE),
    _make_tile(14, C.RED,    C.GREEN,  C.WHITE,  C.ORANGE),
    _make_tile(15, C.ORANGE, C.ORANGE, C.PURPLE, C.ORANGE),
    _make_tile(16, C.RED,    C.BLUE,   C.WHITE,  C.ORANGE),
    _make_tile(17, C.BLACK,  C.GREEN,  C.BLUE,   C.RED),
    _make_tile(18, C.BLUE,   C.BLACK,  C.ORANGE, C.GREEN),
    _make_tile(19, C.WHITE,  C.GREEN,  C.PURPLE, C.BLUE),
    _make_tile(20, C.PURPLE, C.GREEN,  C.WHITE,  C.BLUE),
    _make_tile(21, C.ORANGE, C.PURPLE, C.WHITE,  C.RED),
    _make_tile(22, C.GREEN,  C.RED,    C.GREEN,  C.GREEN),
    _make_tile(23, C.ORANGE, C.BLACK,  C.WHITE,  C.BLACK),
    _make_tile(24, C.WHITE,  C.GREEN,  C.BLUE,   C.BLACK),
    _make_tile(25, C.PURPLE, C.WHITE,  C.RED,    C.BLUE),
    _make_tile(26, C.ORANGE, C.BLACK,  C.PURPLE, C.RED),
    _make_tile(27, C.PURPLE, C.PURPLE, C.PURPLE, C.BLACK),
    _make_tile(28, C.PURPLE, C.BLACK,  C.BLUE,   C.BLUE),
    _make_tile(29, C.RED,    C.BLACK,  C.GREEN,  C.PURPLE),
    _make_tile(30, C.BLUE,   C.PURPLE, C.BLACK,  C.ORANGE),
    _make_tile(31, C.BLACK,  C.ORANGE, C.RED,    C.WHITE),
    _make_tile(32, C.PURPLE, C.BLUE,   C.GREEN,  C.RED),
    _make_tile(33, C.BLACK,  C.RED,    C.RED,    C.GREEN),
    _make_tile(34, C.GREEN,  C.WHITE,  C.WHITE,  C.RED),
    _make_tile(35, C.ORANGE, C.PURPLE, C.BLACK,  C.WHITE),
]


def create_draw_pile(num_players: int, seed: int | None = None) -> list[TileDef]:
    """
    Create a shuffled set of tiles appropriate for the player count.

    Physical game rules — total tiles used (dealt to hands + draw pile):
    - 2 players: 16 tiles (3 each = 6 in hands, 10 in draw pile)
    - 3 players: 18 tiles (3 each = 9 in hands, 9 in draw pile)
    - 4 players: 20 tiles (3 each = 12 in hands, 8 in draw pile)

    Remaining tiles from the full 35 are removed from the game.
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
