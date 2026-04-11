"""
AI Player for Lanterns.

Three difficulty levels:
- Easy:   Random valid moves. Good for learning the game.
- Medium: Greedy — picks the best immediate move. Decent opponent.
- Hard:   Looks ahead, denies opponents, times dedications. Tough to beat.

The AI operates on the GameState directly — no cheating (only sees its own tiles,
but can see all players' lantern cards, which is public info in the real game).
"""
from __future__ import annotations

import random
from enum import Enum
from typing import Optional

from .tiles import Color, Side, OPPOSITE, SIDE_ORDER, TileDef, PlacedTile, get_adjacent_position
from .cards import CardSupply, DedicationType, PlayerHand
from .scoring import (
    can_dedicate, available_dedications, must_dedicate,
    can_dedicate_seven_unique, can_dedicate_three_pairs, can_dedicate_four_of_a_kind,
)
from .game import GameState, GamePhase, TurnPhase, Player, SEAT_FACING


class Difficulty(str, Enum):
    EASY = "easy"
    MEDIUM = "medium"
    HARD = "hard"


class AIPlayer:
    """
    AI that can play a full turn when it's their go.
    Call play_turn(game_state) and it returns a list of actions taken.
    """

    def __init__(self, difficulty: Difficulty = Difficulty.MEDIUM):
        self.difficulty = difficulty
        self.rng = random.Random()

    def play_turn(self, gs: GameState) -> list[dict]:
        """
        Play the current turn. Returns a log of actions taken.
        Assumes gs.current_player is the AI player.
        """
        actions = []
        player = gs.current_player
        pid = player.id

        # Phase: Exchange (optional)
        if gs.turn_phase == TurnPhase.EXCHANGE:
            exchange_action = self._decide_exchange(gs, player)
            if exchange_action:
                result = gs.exchange(pid, exchange_action["give"], exchange_action["take"])
                if result.get("ok"):
                    actions.append({"action": "exchange", **exchange_action})
                else:
                    gs.skip_exchange(pid)
            else:
                gs.skip_exchange(pid)

        # Phase: Dedicate (optional, but forced if >12 cards)
        if gs.turn_phase in (TurnPhase.DEDICATE, TurnPhase.EXCHANGE):
            ded_action = self._decide_dedication(gs, player)
            if ded_action:
                result = gs.dedicate(pid, ded_action["type"], ded_action["colors"])
                if result.get("ok"):
                    actions.append({"action": "dedicate", "type": ded_action["type"], "vp": result.get("vp")})
                else:
                    gs.skip_dedicate(pid)
            else:
                gs.skip_dedicate(pid)

        # Phase: Place Tile
        if gs.turn_phase == TurnPhase.PLACE_TILE and player.tiles:
            placement = self._decide_placement(gs, player)
            if placement:
                result = gs.place_tile(pid, placement["tile_id"], placement["row"], placement["col"], placement["rotation"])
                if result.get("ok"):
                    actions.append({"action": "place_tile", **placement})

        # Final actions phase (end of game — exchange, dedicate, then end turn)
        if gs.turn_phase == TurnPhase.FINAL_ACTIONS:
            # Try exchange first if beneficial
            if not gs.exchanged_this_turn:
                exchange_action = self._decide_exchange(gs, player)
                if exchange_action:
                    result = gs.exchange(pid, exchange_action["give"], exchange_action["take"])
                    if result.get("ok"):
                        actions.append({"action": "exchange", **exchange_action})

            # Try dedication
            if not gs.dedicated_this_turn:
                ded_action = self._decide_dedication(gs, player)
                if ded_action:
                    result = gs.dedicate(pid, ded_action["type"], ded_action["colors"])
                    if result.get("ok"):
                        actions.append({"action": "dedicate", "type": ded_action["type"], "vp": result.get("vp")})

            # End turn via skip_dedicate (which calls _end_turn in final phase)
            if gs.phase == GamePhase.PLAYING and gs.current_player.id == pid:
                gs.skip_dedicate(pid)

        return actions

    # ------------------------------------------------------------------
    # Exchange Decision
    # ------------------------------------------------------------------

    def _decide_exchange(self, gs: GameState, player: Player) -> Optional[dict]:
        """Decide whether to exchange a card (costs 2 favor tokens)."""
        if player.hand.favor_tokens < 2:
            return None

        if self.difficulty == Difficulty.EASY:
            return None  # Easy AI never exchanges

        # Medium/Hard: exchange if it completes a dedication
        hand = player.hand

        # Check if exchanging one card would enable a dedication
        for give_color in Color:
            if hand.card_count(give_color) == 0:
                continue
            for take_color in Color:
                if give_color == take_color:
                    continue
                if gs.card_supply.available(take_color) == 0:
                    continue

                # Simulate the exchange
                test_hand = self._clone_hand(hand)
                test_hand.remove_card(give_color)
                test_hand.add_card(take_color)

                if available_dedications(test_hand) and not available_dedications(hand):
                    return {"give": give_color, "take": take_color}

        # Hard: exchange to get closer to a dedication even if not completing
        if self.difficulty == Difficulty.HARD:
            best = self._best_exchange_for_progress(gs, player)
            if best:
                return best

        return None

    def _best_exchange_for_progress(self, gs: GameState, player: Player) -> Optional[dict]:
        """Hard AI: find exchange that makes best progress toward any dedication."""
        hand = player.hand
        best_score = 0
        best_exchange = None

        for give_color in Color:
            if hand.card_count(give_color) == 0:
                continue
            # Don't give away a color we only have 1 of if it hurts us
            for take_color in Color:
                if give_color == take_color:
                    continue
                if gs.card_supply.available(take_color) == 0:
                    continue

                test_hand = self._clone_hand(hand)
                test_hand.remove_card(give_color)
                test_hand.add_card(take_color)

                score = self._dedication_closeness(test_hand)
                original_score = self._dedication_closeness(hand)
                improvement = score - original_score

                if improvement > best_score:
                    best_score = improvement
                    best_exchange = {"give": give_color, "take": take_color}

        return best_exchange if best_score > 0.15 else None

    # ------------------------------------------------------------------
    # Dedication Decision
    # ------------------------------------------------------------------

    def _decide_dedication(self, gs: GameState, player: Player) -> Optional[dict]:
        """Decide whether and what to dedicate."""
        hand = player.hand
        avail = available_dedications(hand)

        if not avail:
            return None

        if self.difficulty == Difficulty.EASY:
            # Easy: always dedicate if possible (don't overthink)
            return self._build_dedication(hand, avail[0])

        # Medium: pick the highest VP dedication available
        # Hard: also consider timing (whether to wait for higher value)
        best_type = None
        best_vp = 0

        for dt in avail:
            vp = gs.dedications.peek(dt)
            if vp and vp > best_vp:
                best_vp = vp
                best_type = dt

        if best_type is None:
            return None

        # Hard AI: wait if the top token is still high and we could get a better set
        if self.difficulty == Difficulty.HARD:
            # Don't wait if forced
            if must_dedicate(hand):
                return self._build_dedication(hand, best_type)

            # If we can do 7-unique, always do it (highest possible)
            if DedicationType.SEVEN_UNIQUE in avail:
                return self._build_dedication(hand, DedicationType.SEVEN_UNIQUE)

            # If 3-pairs is worth 8+ and we're close to 7-unique, maybe wait
            if best_type == DedicationType.THREE_PAIRS and best_vp <= 8:
                unique_colors = sum(1 for c in Color if hand.card_count(c) >= 1)
                if unique_colors >= 5:
                    return None  # Wait for 7-unique

            # If 4-of-a-kind is low value, consider waiting
            if best_type == DedicationType.FOUR_OF_A_KIND and best_vp <= 5:
                pairs = sum(1 for c in Color if hand.card_count(c) >= 2)
                if pairs >= 2:
                    return None  # Wait for 3-pairs

        return self._build_dedication(hand, best_type)

    def _build_dedication(self, hand: PlayerHand, ded_type: str) -> Optional[dict]:
        """Build the color list for a dedication."""
        if ded_type == DedicationType.SEVEN_UNIQUE:
            colors = [c for c in Color if hand.card_count(c) >= 1]
            if len(colors) >= 7:
                return {"type": ded_type, "colors": colors[:7]}

        elif ded_type == DedicationType.THREE_PAIRS:
            pairs = [c for c in Color if hand.card_count(c) >= 2]
            if len(pairs) >= 3:
                # Pick the 3 colors where we have the most surplus
                pairs.sort(key=lambda c: hand.card_count(c), reverse=True)
                chosen = pairs[:3]
                return {"type": ded_type, "colors": [c for p in chosen for c in [p, p]]}

        elif ded_type == DedicationType.FOUR_OF_A_KIND:
            # Pick the color with the most cards (use surplus)
            candidates = [(c, hand.card_count(c)) for c in Color if hand.card_count(c) >= 4]
            if candidates:
                candidates.sort(key=lambda x: x[1], reverse=True)
                color = candidates[0][0]
                return {"type": ded_type, "colors": [color, color, color, color]}

        return None

    # ------------------------------------------------------------------
    # Tile Placement Decision
    # ------------------------------------------------------------------

    def _decide_placement(self, gs: GameState, player: Player) -> Optional[dict]:
        """Decide which tile to place, where, and at what rotation."""
        valid_positions = gs.valid_placements()
        if not valid_positions or not player.tiles:
            return None

        if self.difficulty == Difficulty.EASY:
            return self._random_placement(player, valid_positions)
        elif self.difficulty == Difficulty.MEDIUM:
            return self._greedy_placement(gs, player, valid_positions)
        else:
            return self._strategic_placement(gs, player, valid_positions)

    def _random_placement(self, player: Player, positions: list) -> dict:
        """Easy AI: pick a random tile, position, and rotation."""
        tile = self.rng.choice(player.tiles)
        row, col = self.rng.choice(positions)
        rotation = self.rng.randint(0, 3)
        return {"tile_id": tile.id, "row": row, "col": col, "rotation": rotation}

    def _greedy_placement(self, gs: GameState, player: Player, positions: list) -> dict:
        """Medium AI: pick the placement that gives the most bonus cards to self."""
        best_score = -1
        best_move = None

        for tile in player.tiles:
            for row, col in positions:
                for rotation in range(4):
                    score = self._score_placement(gs, player, tile, row, col, rotation)
                    if score > best_score:
                        best_score = score
                        best_move = {"tile_id": tile.id, "row": row, "col": col, "rotation": rotation}

        return best_move or self._random_placement(player, positions)

    def _strategic_placement(self, gs: GameState, player: Player, positions: list) -> dict:
        """
        Hard AI: score placements considering:
        - Bonus cards for self (matching edges)
        - Denying opponents good colors
        - Platform/favor token bonuses
        - Color facing self vs opponents
        - Progress toward dedications
        """
        best_score = -999
        best_move = None

        for tile in player.tiles:
            for row, col in positions:
                for rotation in range(4):
                    score = self._strategic_score(gs, player, tile, row, col, rotation)
                    if score > best_score:
                        best_score = score
                        best_move = {"tile_id": tile.id, "row": row, "col": col, "rotation": rotation}

        return best_move or self._random_placement(player, positions)

    def _score_placement(self, gs: GameState, player: Player, tile: TileDef,
                         row: int, col: int, rotation: int) -> float:
        """Medium AI scoring: focused on self-benefit."""
        placed = PlacedTile(tile_def=tile, row=row, col=col, rotation=rotation)
        score = 0.0

        # Bonus cards from matching edges
        for side in Side:
            adj_pos = get_adjacent_position(row, col, side)
            if adj_pos in gs.board:
                adj_tile = gs.board[adj_pos]
                our_color = placed.color_at(side)
                their_color = adj_tile.color_at(OPPOSITE[side])
                if our_color == their_color:
                    score += 3.0  # Matching edge = bonus card

        # Card we'd get from the facing side
        my_facing = SEAT_FACING[player.seat]
        my_color = placed.color_at(my_facing)
        # Prefer colors we need for dedications
        score += self._color_value(player.hand, my_color) * 1.5

        # Platform bonus
        if tile.platform:
            has_match = any(
                get_adjacent_position(row, col, s) in gs.board
                and placed.color_at(s) == gs.board[get_adjacent_position(row, col, s)].color_at(OPPOSITE[s])
                for s in Side
            )
            if has_match:
                score += 2.0

        return score

    def _strategic_score(self, gs: GameState, player: Player, tile: TileDef,
                         row: int, col: int, rotation: int) -> float:
        """Hard AI scoring: self-benefit + opponent denial."""
        placed = PlacedTile(tile_def=tile, row=row, col=col, rotation=rotation)
        score = 0.0

        # === Self-benefit ===
        # Matching edges (bonus cards)
        match_count = 0
        for side in Side:
            adj_pos = get_adjacent_position(row, col, side)
            if adj_pos in gs.board:
                adj_tile = gs.board[adj_pos]
                our_color = placed.color_at(side)
                their_color = adj_tile.color_at(OPPOSITE[side])
                if our_color == their_color:
                    match_count += 1
                    bonus_val = self._color_value(player.hand, our_color)
                    score += 3.0 + bonus_val

        # My facing color value
        my_facing = SEAT_FACING[player.seat]
        my_color = placed.color_at(my_facing)
        score += self._color_value(player.hand, my_color) * 2.0

        # Platform bonus
        if tile.platform and match_count > 0:
            score += 2.5

        # === Opponent denial ===
        for other in gs.players:
            if other.id == player.id:
                continue
            opp_facing = SEAT_FACING[other.seat]
            opp_color = placed.color_at(opp_facing)

            # Penalize giving opponents colors they want
            opp_value = self._color_value(other.hand, opp_color)
            score -= opp_value * 1.0

            # Bonus for giving opponents colors from exhausted supply
            if gs.card_supply.available(opp_color) == 0:
                score += 2.0  # They get nothing!

            # Check if giving them this card would complete a dedication
            test_hand = self._clone_hand(other.hand)
            test_hand.add_card(opp_color)
            if available_dedications(test_hand) and not available_dedications(other.hand):
                score -= 4.0  # Bad — we'd enable their dedication

        # === Position value ===
        # Prefer positions that keep the board compact (fewer isolated spots)
        adj_count = sum(1 for s in Side if get_adjacent_position(row, col, s) in gs.board)
        score += adj_count * 0.3

        return score

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------

    def _color_value(self, hand: PlayerHand, color: Color) -> float:
        """
        How valuable is this color to the given hand?
        Higher = more useful for completing dedications.
        """
        count = hand.card_count(color)

        # Value for 7-unique: high if we don't have this color yet
        unique_val = 2.0 if count == 0 else 0.5

        # Value for 4-of-a-kind: high if we have 2-3 already
        foak_val = 0.0
        if count == 3:
            foak_val = 3.0  # One more completes it!
        elif count == 2:
            foak_val = 1.5
        elif count == 1:
            foak_val = 0.5

        # Value for 3-pairs: high if we have 1 of this color (makes a pair)
        pair_val = 0.0
        if count == 1:
            pair_val = 1.5  # Completes a pair
        elif count == 0:
            pair_val = 0.3

        return max(unique_val, foak_val, pair_val)

    def _dedication_closeness(self, hand: PlayerHand) -> float:
        """Score how close the hand is to any dedication (0.0 to 1.0)."""
        scores = []

        # 7-unique: count unique colors / 7
        unique = sum(1 for c in Color if hand.card_count(c) >= 1)
        scores.append(unique / 7.0)

        # 3-pairs: count pairs / 3
        pairs = sum(1 for c in Color if hand.card_count(c) >= 2)
        scores.append(pairs / 3.0)

        # 4-of-a-kind: max count of any color / 4
        max_count = max((hand.card_count(c) for c in Color), default=0)
        scores.append(min(max_count / 4.0, 1.0))

        return max(scores)

    def _clone_hand(self, hand: PlayerHand) -> PlayerHand:
        """Create a shallow copy of a hand for simulation."""
        clone = PlayerHand()
        clone.cards = dict(hand.cards)
        clone.favor_tokens = hand.favor_tokens
        clone.dedications = list(hand.dedications)
        return clone
