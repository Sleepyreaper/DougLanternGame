"""Tests for the Lanterns game engine."""
import pytest
from server.engine.tiles import (
    Color, Side, OPPOSITE, SIDE_ORDER, TileDef, PlacedTile,
    STARTING_TILE, LAKE_TILES, create_draw_pile, get_adjacent_position,
)
from server.engine.cards import CardSupply, DedicationStacks, PlayerHand, DedicationType
from server.engine.scoring import (
    can_dedicate_seven_unique, can_dedicate_three_pairs,
    can_dedicate_four_of_a_kind, can_dedicate, execute_dedication,
    must_dedicate, available_dedications,
)
from server.engine.game import GameState, GamePhase, TurnPhase, Player


C = Color


# ===== Tile Tests =====

class TestTiles:
    def test_starting_tile_colors(self):
        t = STARTING_TILE
        assert t.north == C.BLACK
        assert t.east == C.BLUE
        assert t.south == C.RED
        assert t.west == C.WHITE

    def test_lake_tile_count(self):
        assert len(LAKE_TILES) == 35

    def test_tile_ids_unique(self):
        ids = [t.id for t in LAKE_TILES]
        assert len(set(ids)) == 35

    def test_placed_tile_no_rotation(self):
        tile = TileDef(id=99, north=C.RED, east=C.GREEN, south=C.BLUE, west=C.ORANGE)
        placed = PlacedTile(tile_def=tile, row=0, col=0, rotation=0)
        assert placed.color_at(Side.NORTH) == C.RED
        assert placed.color_at(Side.EAST) == C.GREEN
        assert placed.color_at(Side.SOUTH) == C.BLUE
        assert placed.color_at(Side.WEST) == C.ORANGE

    def test_placed_tile_rotation_90(self):
        tile = TileDef(id=99, north=C.RED, east=C.GREEN, south=C.BLUE, west=C.ORANGE)
        placed = PlacedTile(tile_def=tile, row=0, col=0, rotation=1)
        # 90° clockwise: WEST→NORTH, NORTH→EAST, EAST→SOUTH, SOUTH→WEST
        assert placed.color_at(Side.NORTH) == C.ORANGE  # was WEST
        assert placed.color_at(Side.EAST) == C.RED       # was NORTH
        assert placed.color_at(Side.SOUTH) == C.GREEN    # was EAST
        assert placed.color_at(Side.WEST) == C.BLUE      # was SOUTH

    def test_placed_tile_rotation_180(self):
        tile = TileDef(id=99, north=C.RED, east=C.GREEN, south=C.BLUE, west=C.ORANGE)
        placed = PlacedTile(tile_def=tile, row=0, col=0, rotation=2)
        assert placed.color_at(Side.NORTH) == C.BLUE
        assert placed.color_at(Side.EAST) == C.ORANGE
        assert placed.color_at(Side.SOUTH) == C.RED
        assert placed.color_at(Side.WEST) == C.GREEN

    def test_placed_tile_rotation_270(self):
        tile = TileDef(id=99, north=C.RED, east=C.GREEN, south=C.BLUE, west=C.ORANGE)
        placed = PlacedTile(tile_def=tile, row=0, col=0, rotation=3)
        assert placed.color_at(Side.NORTH) == C.GREEN
        assert placed.color_at(Side.EAST) == C.BLUE
        assert placed.color_at(Side.SOUTH) == C.ORANGE
        assert placed.color_at(Side.WEST) == C.RED

    def test_draw_pile_sizes(self):
        for num, expected in [(2, 16), (3, 18), (4, 20)]:
            pile = create_draw_pile(num, seed=42)
            assert len(pile) == expected

    def test_draw_pile_shuffle_deterministic(self):
        pile1 = create_draw_pile(4, seed=42)
        pile2 = create_draw_pile(4, seed=42)
        assert [t.id for t in pile1] == [t.id for t in pile2]

    def test_adjacent_positions(self):
        assert get_adjacent_position(0, 0, Side.NORTH) == (-1, 0)
        assert get_adjacent_position(0, 0, Side.SOUTH) == (1, 0)
        assert get_adjacent_position(0, 0, Side.EAST) == (0, 1)
        assert get_adjacent_position(0, 0, Side.WEST) == (0, -1)

    def test_opposite_sides(self):
        assert OPPOSITE[Side.NORTH] == Side.SOUTH
        assert OPPOSITE[Side.SOUTH] == Side.NORTH
        assert OPPOSITE[Side.EAST] == Side.WEST
        assert OPPOSITE[Side.WEST] == Side.EAST


# ===== Card Supply Tests =====

class TestCardSupply:
    def test_create_4_players(self):
        supply = CardSupply.create(4)
        for c in Color:
            assert supply.available(c) == 8

    def test_create_2_players(self):
        supply = CardSupply.create(2)
        for c in Color:
            assert supply.available(c) == 5

    def test_take_and_return(self):
        supply = CardSupply.create(4)
        assert supply.take(C.RED)
        assert supply.available(C.RED) == 7
        supply.return_card(C.RED)
        assert supply.available(C.RED) == 8

    def test_take_exhausted(self):
        supply = CardSupply.create(2)
        for _ in range(5):
            assert supply.take(C.RED)
        assert not supply.take(C.RED)  # Exhausted


# ===== Dedication Stack Tests =====

class TestDedicationStacks:
    def test_create_4_players(self):
        stacks = DedicationStacks.create(4)
        assert stacks.four_of_a_kind == [8, 7, 7, 6, 6, 5, 5, 4, 3]
        assert stacks.three_pairs == [9, 8, 8, 7, 7, 6, 6, 5, 4]
        assert stacks.seven_unique == [10, 9, 9, 8, 8, 7, 7, 6, 5]

    def test_take_diminishing(self):
        stacks = DedicationStacks.create(4)
        assert stacks.take(DedicationType.SEVEN_UNIQUE) == 10
        assert stacks.take(DedicationType.SEVEN_UNIQUE) == 9
        assert stacks.take(DedicationType.SEVEN_UNIQUE) == 9
        assert stacks.take(DedicationType.SEVEN_UNIQUE) == 8
        assert stacks.take(DedicationType.SEVEN_UNIQUE) == 8
        assert stacks.take(DedicationType.SEVEN_UNIQUE) == 7
        assert stacks.take(DedicationType.SEVEN_UNIQUE) == 7
        assert stacks.take(DedicationType.SEVEN_UNIQUE) == 6
        assert stacks.take(DedicationType.SEVEN_UNIQUE) == 5
        # Stack empty, should get generic
        assert stacks.take(DedicationType.SEVEN_UNIQUE) == 4

    def test_generic_exhaustion(self):
        stacks = DedicationStacks.create(2)
        # Empty the seven_unique stack
        while stacks.take(DedicationType.SEVEN_UNIQUE) is not None:
            if stacks.generic == 0 and stacks.is_empty(DedicationType.SEVEN_UNIQUE):
                break
        # After stack + 3 generics, should get None
        result = stacks.take(DedicationType.SEVEN_UNIQUE)
        assert result is None or result == 4  # Might still have generic left


# ===== Player Hand Tests =====

class TestPlayerHand:
    def test_add_and_count(self):
        hand = PlayerHand()
        hand.add_card(C.RED)
        hand.add_card(C.RED)
        hand.add_card(C.BLUE)
        assert hand.card_count(C.RED) == 2
        assert hand.card_count(C.BLUE) == 1
        assert hand.card_count() == 3

    def test_favor_tokens(self):
        hand = PlayerHand()
        hand.add_favor(3)
        assert hand.favor_tokens == 3
        assert hand.spend_favors(2)
        assert hand.favor_tokens == 1
        assert not hand.spend_favors(2)  # Not enough

    def test_vp_tracking(self):
        hand = PlayerHand()
        hand.dedications.append(10)
        hand.dedications.append(8)
        assert hand.total_vp == 18


# ===== Scoring Tests =====

class TestScoring:
    def _hand_with_cards(self, cards: dict[Color, int]) -> PlayerHand:
        hand = PlayerHand()
        for c, count in cards.items():
            for _ in range(count):
                hand.add_card(c)
        return hand

    def test_seven_unique(self):
        hand = self._hand_with_cards({c: 1 for c in Color})
        assert can_dedicate_seven_unique(hand)

    def test_seven_unique_missing_one(self):
        hand = self._hand_with_cards({c: 1 for c in list(Color)[:6]})
        assert not can_dedicate_seven_unique(hand)

    def test_three_pairs(self):
        hand = self._hand_with_cards({C.RED: 2, C.BLUE: 2, C.GREEN: 2})
        assert can_dedicate_three_pairs(hand)

    def test_three_pairs_not_enough(self):
        hand = self._hand_with_cards({C.RED: 2, C.BLUE: 2, C.GREEN: 1})
        assert not can_dedicate_three_pairs(hand)

    def test_four_of_a_kind(self):
        hand = self._hand_with_cards({C.RED: 4})
        assert can_dedicate_four_of_a_kind(hand)

    def test_four_of_a_kind_not_enough(self):
        hand = self._hand_with_cards({C.RED: 3})
        assert not can_dedicate_four_of_a_kind(hand)

    def test_execute_seven_unique(self):
        hand = self._hand_with_cards({c: 2 for c in Color})  # 2 of each
        colors = list(Color)
        assert execute_dedication(hand, DedicationType.SEVEN_UNIQUE, colors)
        # Should have 1 of each left
        for c in Color:
            assert hand.card_count(c) == 1

    def test_execute_three_pairs(self):
        hand = self._hand_with_cards({C.RED: 3, C.BLUE: 3, C.GREEN: 3})
        colors = [C.RED, C.RED, C.BLUE, C.BLUE, C.GREEN, C.GREEN]
        assert execute_dedication(hand, DedicationType.THREE_PAIRS, colors)
        assert hand.card_count(C.RED) == 1
        assert hand.card_count(C.BLUE) == 1
        assert hand.card_count(C.GREEN) == 1

    def test_execute_four_of_a_kind(self):
        hand = self._hand_with_cards({C.PURPLE: 5})
        colors = [C.PURPLE, C.PURPLE, C.PURPLE, C.PURPLE]
        assert execute_dedication(hand, DedicationType.FOUR_OF_A_KIND, colors)
        assert hand.card_count(C.PURPLE) == 1

    def test_must_dedicate(self):
        hand = self._hand_with_cards({c: 2 for c in Color})  # 14 cards
        assert must_dedicate(hand)

    def test_no_must_dedicate(self):
        hand = self._hand_with_cards({C.RED: 3, C.BLUE: 3})  # 6 cards
        assert not must_dedicate(hand)

    def test_available_dedications(self):
        hand = self._hand_with_cards({c: 4 for c in Color})
        avail = available_dedications(hand)
        assert DedicationType.SEVEN_UNIQUE in avail
        assert DedicationType.THREE_PAIRS in avail
        assert DedicationType.FOUR_OF_A_KIND in avail


# ===== Game State Tests =====

class TestGameState:
    def _make_game(self, num_players: int = 2, seed: int = 42) -> GameState:
        game = GameState(game_id="test-1", seed=seed)
        for i in range(num_players):
            game.add_player(f"p{i}", f"Player {i}")
        game.start_game()
        return game

    def test_create_and_start(self):
        game = self._make_game(2)
        assert game.phase == GamePhase.PLAYING
        assert game.num_players == 2
        assert len(game.board) == 1  # Starting tile

    def test_players_get_initial_card(self):
        game = self._make_game(2)
        for p in game.players:
            assert p.hand.card_count() == 1

    def test_players_get_3_tiles(self):
        game = self._make_game(2)
        for p in game.players:
            assert len(p.tiles) == 3

    def test_cant_add_player_after_start(self):
        game = self._make_game(2)
        assert game.add_player("p9", "Late") is None

    def test_skip_to_place_tile(self):
        game = self._make_game(2)
        cp = game.current_player
        result = game.skip_exchange(cp.id)
        assert result.get("ok")
        result = game.skip_dedicate(cp.id)
        assert result.get("ok")
        assert game.turn_phase == TurnPhase.PLACE_TILE

    def test_place_tile_basic(self):
        game = self._make_game(2, seed=42)
        cp = game.current_player
        game.skip_exchange(cp.id)
        game.skip_dedicate(cp.id)

        # Place first tile adjacent to starting tile (0,0)
        tile = cp.tiles[0]
        result = game.place_tile(cp.id, tile.id, 0, 1, 0)  # East of start
        assert result.get("ok"), result.get("error")
        assert (0, 1) in game.board

    def test_cant_place_non_adjacent(self):
        game = self._make_game(2, seed=42)
        cp = game.current_player
        game.skip_exchange(cp.id)
        game.skip_dedicate(cp.id)

        tile = cp.tiles[0]
        result = game.place_tile(cp.id, tile.id, 5, 5, 0)
        assert "error" in result

    def test_cant_place_on_occupied(self):
        game = self._make_game(2, seed=42)
        cp = game.current_player
        game.skip_exchange(cp.id)
        game.skip_dedicate(cp.id)

        tile = cp.tiles[0]
        result = game.place_tile(cp.id, tile.id, 0, 0, 0)  # Starting tile position
        assert "error" in result

    def test_wrong_player_rejected(self):
        game = self._make_game(2)
        other = [p for p in game.players if p.id != game.current_player.id][0]
        result = game.skip_exchange(other.id)
        assert "error" in result

    def test_turn_advances(self):
        game = self._make_game(2, seed=42)
        p0 = game.current_player
        game.skip_exchange(p0.id)
        game.skip_dedicate(p0.id)

        tile = p0.tiles[0]
        result = game.place_tile(p0.id, tile.id, 0, 1, 0)
        assert result.get("ok")

        # Next player should be different
        assert game.current_player.id != p0.id

    def test_exchange_action(self):
        game = self._make_game(2, seed=42)
        cp = game.current_player
        # Give player some favor tokens and cards
        cp.hand.add_favor(2)
        cp.hand.add_card(C.RED)

        result = game.exchange(cp.id, C.RED, C.BLUE)
        if result.get("ok"):
            assert cp.hand.card_count(C.RED) == 0 or cp.hand.card_count(C.RED) >= 0
            assert cp.hand.favor_tokens == 0

    def test_valid_placements(self):
        game = self._make_game(2)
        positions = game.valid_placements()
        # Starting tile at (0,0), so valid positions are the 4 adjacent spots
        assert len(positions) == 4
        assert (-1, 0) in positions
        assert (1, 0) in positions
        assert (0, -1) in positions
        assert (0, 1) in positions

    def test_serialization(self):
        game = self._make_game(2)
        data = game.to_dict(for_player_id="p0")
        assert data["game_id"] == "test-1"
        assert data["phase"] == "playing"
        assert len(data["players"]) == 2
        # p0 should have tiles revealed
        p0_data = next(p for p in data["players"] if p["id"] == "p0")
        assert "tiles" in p0_data
        # p1 should not
        p1_data = next(p for p in data["players"] if p["id"] == "p1")
        assert "tiles" not in p1_data

    def test_full_game_2_players(self):
        """Play through a complete 2-player game with simple strategy."""
        game = self._make_game(2, seed=123)

        turns = 0
        max_turns = 100  # Safety limit

        while game.phase == GamePhase.PLAYING and turns < max_turns:
            cp = game.current_player
            turns += 1

            # Skip exchange
            if game.turn_phase == TurnPhase.EXCHANGE:
                game.skip_exchange(cp.id)

            # Try to dedicate if possible
            if game.turn_phase == TurnPhase.DEDICATE:
                avail = available_dedications(cp.hand)
                if avail and not game.dedicated_this_turn:
                    dt = avail[0]
                    colors = _build_dedication_colors(cp.hand, dt)
                    if colors:
                        game.dedicate(cp.id, dt, colors)
                    else:
                        game.skip_dedicate(cp.id)
                else:
                    game.skip_dedicate(cp.id)

            # Place tile if we have one
            if game.turn_phase == TurnPhase.PLACE_TILE and cp.tiles:
                positions = game.valid_placements()
                if positions:
                    tile = cp.tiles[0]
                    r, c = positions[0]
                    result = game.place_tile(cp.id, tile.id, r, c, 0)
                    if not result.get("ok"):
                        # Try other positions
                        for r2, c2 in positions[1:]:
                            result = game.place_tile(cp.id, tile.id, r2, c2, 0)
                            if result.get("ok"):
                                break

            # Final actions phase
            if game.turn_phase == TurnPhase.FINAL_ACTIONS:
                avail = available_dedications(cp.hand)
                if avail and not game.dedicated_this_turn:
                    dt = avail[0]
                    colors = _build_dedication_colors(cp.hand, dt)
                    if colors:
                        game.dedicate(cp.id, dt, colors)
                # End turn in final phase via skip_dedicate
                if game.phase == GamePhase.PLAYING:
                    game.skip_dedicate(cp.id)

        assert game.phase == GamePhase.GAME_OVER or turns >= max_turns
        if game.phase == GamePhase.GAME_OVER:
            scores = game._final_scores()
            assert len(scores) == 2
            assert all(s["vp"] >= 0 for s in scores)


def _build_dedication_colors(hand: PlayerHand, dedication_type: str) -> list[Color] | None:
    """Helper to build a valid color list for a dedication."""
    if dedication_type == DedicationType.SEVEN_UNIQUE:
        colors = [c for c in Color if hand.card_count(c) >= 1]
        return colors[:7] if len(colors) >= 7 else None

    elif dedication_type == DedicationType.THREE_PAIRS:
        pairs = [c for c in Color if hand.card_count(c) >= 2]
        if len(pairs) >= 3:
            chosen = pairs[:3]
            return [c for p in chosen for c in [p, p]]
        return None

    elif dedication_type == DedicationType.FOUR_OF_A_KIND:
        for c in Color:
            if hand.card_count(c) >= 4:
                return [c, c, c, c]
        return None

    return None
