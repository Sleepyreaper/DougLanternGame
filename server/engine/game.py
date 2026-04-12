"""
Core game state machine for Lanterns.

This is the heart of the game. All game logic is here:
- Game setup (deal tiles, initial card distribution)
- Turn phases (exchange, dedicate, place tile)
- Card distribution when tiles are placed
- Edge matching for bonus cards
- Platform matching for favor tokens
- Game end detection and scoring

ALL state mutations go through this module. Server and UI are just I/O.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional
import random

from .tiles import (
    Color, Side, SIDE_ORDER, OPPOSITE, ALL_COLORS,
    TileDef, PlacedTile, STARTING_TILE, LAKE_TILES,
    create_draw_pile, get_adjacent_position,
)
from .cards import CardSupply, DedicationStacks, PlayerHand, DedicationType
from .scoring import (
    can_dedicate, available_dedications, execute_dedication, must_dedicate,
)


class GamePhase(str, Enum):
    WAITING = "waiting"          # Waiting for players to join
    PLAYING = "playing"          # Game in progress
    GAME_OVER = "game_over"      # Game finished


class TurnPhase(str, Enum):
    EXCHANGE = "exchange"        # Optional: spend 2 favors to swap a card
    DEDICATE = "dedicate"        # Optional: turn in cards for VP
    PLACE_TILE = "place_tile"    # Required: place a tile from hand
    FINAL_ACTIONS = "final"      # End-of-game: exchange + dedicate only (no tile placement)


@dataclass
class Player:
    id: str
    name: str
    seat: int  # 0-3, determines which tile side faces them
    hand: PlayerHand = field(default_factory=PlayerHand)
    tiles: list[TileDef] = field(default_factory=list)  # Tiles in hand (up to 3)
    connected: bool = True

    def to_dict(self, reveal_tiles: bool = False) -> dict:
        d = {
            "id": self.id,
            "name": self.name,
            "seat": self.seat,
            "hand": self.hand.to_dict(),
            "tile_count": len(self.tiles),
            "connected": self.connected,
        }
        if reveal_tiles:
            d["tiles"] = [
                {"id": t.id, "north": t.north.value, "east": t.east.value,
                 "south": t.south.value, "west": t.west.value, "platform": t.platform}
                for t in self.tiles
            ]
        return d


# Maps seat positions to the side of the tile they face.
# Seat 0 = SOUTH side (bottom of board), Seat 1 = WEST, Seat 2 = NORTH, Seat 3 = EAST
SEAT_FACING: dict[int, Side] = {
    0: Side.SOUTH,
    1: Side.WEST,
    2: Side.NORTH,
    3: Side.EAST,
}


@dataclass
class GameState:
    """Complete game state — everything needed to reconstruct the game."""
    game_id: str
    phase: GamePhase = GamePhase.WAITING
    turn_phase: TurnPhase = TurnPhase.EXCHANGE
    players: list[Player] = field(default_factory=list)
    current_player_idx: int = 0
    board: dict[tuple[int, int], PlacedTile] = field(default_factory=dict)
    card_supply: CardSupply = field(default_factory=CardSupply)
    dedications: DedicationStacks = field(default_factory=DedicationStacks)
    draw_pile: list[TileDef] = field(default_factory=list)
    turn_number: int = 0
    log: list[dict] = field(default_factory=list)
    seed: int | None = None
    # Track if current player has done optional actions this turn
    exchanged_this_turn: bool = False
    dedicated_this_turn: bool = False
    # Track final round — which players have had their final turn
    final_round_started: bool = False
    final_round_first_player_idx: int = -1  # who starts the final round
    favor_token_pool: int = 20  # shared pool of favor tokens

    @property
    def current_player(self) -> Player:
        return self.players[self.current_player_idx]

    @property
    def num_players(self) -> int:
        return len(self.players)

    def get_player(self, player_id: str) -> Optional[Player]:
        for p in self.players:
            if p.id == player_id:
                return p
        return None

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------

    def add_player(self, player_id: str, name: str) -> Optional[Player]:
        """Add a player to the game. Returns the Player or None if full."""
        if self.phase != GamePhase.WAITING:
            return None
        if len(self.players) >= 4:
            return None
        if any(p.id == player_id for p in self.players):
            return None

        seat = len(self.players)
        player = Player(id=player_id, name=name, seat=seat)
        self.players.append(player)
        return player

    def start_game(self) -> bool:
        """Initialize and start the game. Returns False if can't start."""
        if self.phase != GamePhase.WAITING:
            return False
        if len(self.players) < 2:
            return False

        num = self.num_players

        # Initialize card supply and dedication stacks
        self.card_supply = CardSupply.create(num)
        self.dedications = DedicationStacks.create(num)

        # Place starting tile at (0, 0)
        starting = PlacedTile(tile_def=STARTING_TILE, row=0, col=0, rotation=0)
        self.board[(0, 0)] = starting

        # Create and shuffle draw pile
        all_tiles = create_draw_pile(num, seed=self.seed)

        # Deal 3 tiles to each player
        for player in self.players:
            for _ in range(3):
                if all_tiles:
                    player.tiles.append(all_tiles.pop(0))

        self.draw_pile = all_tiles

        # Give each player 1 lantern card matching the color facing them
        # on the starting tile
        for player in self.players:
            facing_side = SEAT_FACING[player.seat]
            color = starting.color_at(facing_side)
            if self.card_supply.take(color):
                player.hand.add_card(color)

        # Determine first player — whoever faces RED on starting tile
        first_idx = 0
        for player in self.players:
            facing_side = SEAT_FACING[player.seat]
            if starting.color_at(facing_side) == Color.RED:
                first_idx = player.seat
                break
        self.current_player_idx = first_idx

        self.phase = GamePhase.PLAYING
        self.turn_phase = TurnPhase.EXCHANGE
        self.turn_number = 1

        self._log("game_started", {
            "num_players": num,
            "first_player": self.current_player.name,
        })

        return True

    # ------------------------------------------------------------------
    # Turn Actions
    # ------------------------------------------------------------------

    def exchange(self, player_id: str, give_color: Color, take_color: Color) -> dict:
        """
        Phase 1: Exchange — spend 2 favor tokens to swap 1 lantern card.
        Returns {"ok": True} or {"error": "reason"}.
        """
        err = self._check_turn(player_id, [TurnPhase.EXCHANGE])
        if err:
            return err

        if self.exchanged_this_turn:
            return {"error": "Already exchanged this turn"}

        if give_color == take_color:
            return {"error": "Must exchange for a different color"}

        player = self.current_player

        if not player.hand.spend_favors(2):
            return {"error": "Not enough favor tokens (need 2)"}

        # Return spent favors to pool
        self.favor_token_pool += 2

        if not player.hand.remove_card(give_color):
            player.hand.add_favor(2)  # Refund
            self.favor_token_pool -= 2  # Refund pool too
            return {"error": f"You don't have a {give_color.value} card to give"}

        if not self.card_supply.take(take_color):
            # Refund everything
            player.hand.add_card(give_color)
            player.hand.add_favor(2)
            self.favor_token_pool -= 2  # Refund pool too
            return {"error": f"No {take_color.value} cards in supply"}

        # Add the taken card to player's hand
        player.hand.add_card(take_color)

        # Return the given card to supply
        self.card_supply.return_card(give_color)

        self.exchanged_this_turn = True
        self._log("exchange", {
            "player": player.name,
            "gave": give_color.value,
            "took": take_color.value,
        })

        return {"ok": True}

    def dedicate(self, player_id: str, dedication_type: str, colors: list[Color]) -> dict:
        """
        Phase 2: Dedicate — turn in a set of lantern cards for VP.
        Returns {"ok": True, "vp": N} or {"error": "reason"}.
        """
        err = self._check_turn(player_id, [TurnPhase.DEDICATE, TurnPhase.FINAL_ACTIONS])
        if err:
            return err

        if self.dedicated_this_turn:
            return {"error": "Already dedicated this turn"}

        player = self.current_player

        # Validate and execute the dedication
        if not can_dedicate(player.hand, dedication_type):
            return {"error": f"Cannot make a {dedication_type} dedication with current cards"}

        if not execute_dedication(player.hand, dedication_type, colors):
            return {"error": "Invalid card combination for this dedication"}

        # Take VP token from stack
        vp = self.dedications.take(dedication_type)
        if vp is None:
            # This shouldn't happen if stacks are managed correctly,
            # but handle gracefully
            vp = 0

        player.hand.dedications.append(vp)

        # Return used cards to supply
        self.card_supply.return_cards(colors)

        self.dedicated_this_turn = True

        # Advance turn phase
        if self.turn_phase in (TurnPhase.EXCHANGE, TurnPhase.DEDICATE):
            self.turn_phase = TurnPhase.PLACE_TILE

        self._log("dedication", {
            "player": player.name,
            "type": dedication_type,
            "vp": vp,
            "colors": [c.value for c in colors],
        })

        return {"ok": True, "vp": vp}

    def skip_exchange(self, player_id: str) -> dict:
        """Skip the exchange phase."""
        err = self._check_turn(player_id, [TurnPhase.EXCHANGE])
        if err:
            return err
        self.turn_phase = TurnPhase.DEDICATE
        return {"ok": True}

    def skip_dedicate(self, player_id: str) -> dict:
        """Skip the dedicate phase."""
        err = self._check_turn(player_id, [TurnPhase.DEDICATE, TurnPhase.FINAL_ACTIONS])
        if err:
            return err

        # Check forced dedication
        if must_dedicate(self.current_player.hand):
            return {"error": "You must make a dedication (holding >12 cards)"}

        if self.turn_phase == TurnPhase.FINAL_ACTIONS:
            # In final actions, skipping dedicate ends your turn
            return self._end_turn()

        self.turn_phase = TurnPhase.PLACE_TILE
        return {"ok": True}

    def place_tile(self, player_id: str, tile_id: int, row: int, col: int, rotation: int) -> dict:
        """
        Phase 3: Place a tile on the board.
        This triggers card distribution to ALL players.
        Returns {"ok": True, "cards_given": {...}} or {"error": "reason"}.
        """
        err = self._check_turn(player_id, [TurnPhase.PLACE_TILE])
        if err:
            return err

        # Enforce 12-card limit — must dedicate before placing
        if must_dedicate(self.current_player.hand):
            return {"error": "Must make a dedication first (holding >12 cards)"}

        if self.turn_phase == TurnPhase.FINAL_ACTIONS:
            return {"error": "No tile placement in final round"}

        player = self.current_player
        rotation = rotation % 4

        # Find the tile in player's hand
        tile_def = None
        for i, t in enumerate(player.tiles):
            if t.id == tile_id:
                tile_def = player.tiles.pop(i)
                break

        if tile_def is None:
            return {"error": f"Tile {tile_id} not in your hand"}

        # Validate placement
        if (row, col) in self.board:
            player.tiles.append(tile_def)
            return {"error": "Position already occupied"}

        if not self._has_adjacent_tile(row, col):
            player.tiles.append(tile_def)
            return {"error": "Tile must be placed adjacent to an existing tile"}

        # Place the tile
        placed = PlacedTile(tile_def=tile_def, row=row, col=col, rotation=rotation)
        self.board[(row, col)] = placed

        # --- Card Distribution ---
        cards_given = self._distribute_cards(placed, player)

        # --- Matching Bonuses (active player only) ---
        bonus_cards = self._check_matching_bonuses(placed, player)
        cards_given["bonus"] = bonus_cards

        # --- Platform Bonus (favor tokens) ---
        favor_earned = self._check_platform_bonus(placed, player)
        cards_given["favor_tokens"] = favor_earned

        # --- Draw a new tile ---
        if self.draw_pile:
            player.tiles.append(self.draw_pile.pop(0))

        self._log("place_tile", {
            "player": player.name,
            "tile_id": tile_id,
            "position": [row, col],
            "rotation": rotation,
            "cards_given": cards_given,
        })

        # End turn
        return self._end_turn(cards_given)

    # ------------------------------------------------------------------
    # Internal Logic
    # ------------------------------------------------------------------

    def _check_turn(self, player_id: str, allowed_phases: list[TurnPhase]) -> Optional[dict]:
        """Validate it's the right player and phase. Returns error dict or None."""
        if self.phase != GamePhase.PLAYING:
            return {"error": "Game is not in progress"}
        if self.current_player.id != player_id:
            return {"error": "Not your turn"}
        if self.turn_phase not in allowed_phases:
            return {"error": f"Not in the right phase (current: {self.turn_phase.value})"}
        return None

    def _has_adjacent_tile(self, row: int, col: int) -> bool:
        """Check if there's at least one tile adjacent to this position."""
        for side in Side:
            adj = get_adjacent_position(row, col, side)
            if adj in self.board:
                return True
        return False

    def _distribute_cards(self, placed: PlacedTile, active_player: Player) -> dict:
        """
        Give each player a lantern card based on which color faces them.
        Returns a record of cards given.
        """
        cards_given: dict[str, str | None] = {}

        # Starting from active player, go around
        for player in self._turn_order():
            facing_side = SEAT_FACING[player.seat]
            color = placed.color_at(facing_side)

            if self.card_supply.take(color):
                player.hand.add_card(color)
                cards_given[player.name] = color.value
            else:
                cards_given[player.name] = None  # Supply exhausted

        return cards_given

    def _check_matching_bonuses(self, placed: PlacedTile, active_player: Player) -> list[str]:
        """
        If the placed tile matches colors on adjacent edges,
        the active player gets bonus cards of those matched colors.
        """
        bonus_colors: list[str] = []

        for side in Side:
            adj_pos = get_adjacent_position(placed.row, placed.col, side)
            if adj_pos in self.board:
                adj_tile = self.board[adj_pos]
                # The color on our side
                our_color = placed.color_at(side)
                # The color on their facing side (opposite direction)
                their_color = adj_tile.color_at(OPPOSITE[side])

                if our_color == their_color:
                    if self.card_supply.take(our_color):
                        active_player.hand.add_card(our_color)
                        bonus_colors.append(our_color.value)

        return bonus_colors

    def _check_platform_bonus(self, placed: PlacedTile, active_player: Player) -> int:
        """
        For each matching edge, if ANY of the matching tiles (placed or adjacent)
        have a platform, the active player receives 1 favor token per platform
        on the matching tiles. Limited by the shared favor token pool (20 total).
        """
        favor = 0

        for side in Side:
            adj_pos = get_adjacent_position(placed.row, placed.col, side)
            if adj_pos not in self.board:
                continue

            adj_tile = self.board[adj_pos]
            our_color = placed.color_at(side)
            their_color = adj_tile.color_at(OPPOSITE[side])

            if our_color != their_color:
                continue

            # Colors match — count platforms on both tiles involved in this match
            if placed.tile_def.platform:
                favor += 1
            if adj_tile.tile_def.platform:
                favor += 1

        # Cap by available pool
        favor = min(favor, self.favor_token_pool)
        if favor > 0:
            self.favor_token_pool -= favor
            active_player.hand.add_favor(favor)

        return favor

    def _turn_order(self) -> list[Player]:
        """Get players in turn order starting from current player."""
        n = self.num_players
        return [self.players[(self.current_player_idx + i) % n] for i in range(n)]

    def _end_turn(self, extra: dict | None = None) -> dict:
        """Advance to the next player's turn. Check for game end."""
        result = extra or {}
        result["ok"] = True

        # Check if we're entering or continuing the final round
        all_tiles_placed = all(len(p.tiles) == 0 for p in self.players) and not self.draw_pile

        # Advance to next player
        next_idx = (self.current_player_idx + 1) % self.num_players

        # Check if final round is complete (all players had their final turn)
        if self.final_round_started and next_idx == self.final_round_first_player_idx:
            # Everyone has had their final turn — game over
            self.phase = GamePhase.GAME_OVER
            result["game_over"] = True
            result["final_scores"] = self._final_scores()
            self._log("game_over", {"scores": result["final_scores"]})
            return result

        self.current_player_idx = next_idx
        self.turn_number += 1
        self.exchanged_this_turn = False
        self.dedicated_this_turn = False

        if all_tiles_placed:
            if not self.final_round_started:
                # Start the final round — mark who starts it
                self.final_round_started = True
                self.final_round_first_player_idx = self.current_player_idx
            self.turn_phase = TurnPhase.FINAL_ACTIONS
        else:
            self.turn_phase = TurnPhase.EXCHANGE

        result["next_player"] = self.current_player.name
        result["turn_phase"] = self.turn_phase.value
        return result

    def _final_scores(self) -> list[dict]:
        """Calculate final scores, including tiebreakers."""
        scores = []
        for p in self.players:
            scores.append({
                "player_id": p.id,
                "name": p.name,
                "vp": p.hand.total_vp,
                "favor_tokens": p.hand.favor_tokens,
                "lantern_cards": p.hand.card_count(),
            })

        # Sort by VP (desc), then favor tokens (desc), then lantern cards (desc)
        scores.sort(key=lambda s: (s["vp"], s["favor_tokens"], s["lantern_cards"]), reverse=True)

        for i, s in enumerate(scores):
            s["rank"] = i + 1

        return scores

    def _log(self, action: str, data: dict) -> None:
        self.log.append({"turn": self.turn_number, "action": action, **data})

    # ------------------------------------------------------------------
    # Valid Moves (for UI hints)
    # ------------------------------------------------------------------

    def valid_placements(self) -> list[tuple[int, int]]:
        """Get all valid positions where a tile could be placed."""
        candidates: set[tuple[int, int]] = set()
        for (r, c) in self.board:
            for side in Side:
                adj = get_adjacent_position(r, c, side)
                if adj not in self.board:
                    candidates.add(adj)
        return sorted(candidates)

    # ------------------------------------------------------------------
    # Serialization (for WebSocket broadcast)
    # ------------------------------------------------------------------

    def to_dict(self, for_player_id: str | None = None) -> dict:
        """
        Serialize game state for sending to a client.
        If for_player_id is set, reveals that player's tiles but hides others'.
        """
        board_data = {}
        for (r, c), placed in self.board.items():
            sides = placed.sides()
            board_data[f"{r},{c}"] = {
                "tile_id": placed.tile_def.id,
                "row": r,
                "col": c,
                "rotation": placed.rotation,
                "platform": placed.tile_def.platform,
                "colors": {s.value: color.value for s, color in sides.items()},
            }

        return {
            "game_id": self.game_id,
            "phase": self.phase.value,
            "turn_phase": self.turn_phase.value,
            "current_player": self.current_player.id if self.players else None,
            "turn_number": self.turn_number,
            "players": [
                p.to_dict(reveal_tiles=(p.id == for_player_id))
                for p in self.players
            ],
            "board": board_data,
            "card_supply": self.card_supply.to_dict(),
            "dedications": self.dedications.to_dict(),
            "draw_pile_remaining": len(self.draw_pile),
            "valid_positions": [list(pos) for pos in self.valid_placements()] if self.phase == GamePhase.PLAYING else [],
        }
