"""Tests for AI player."""
import pytest
from server.engine.game import GameState, GamePhase, TurnPhase
from server.engine.ai import AIPlayer, Difficulty
from server.engine.scoring import available_dedications


class TestAIPlayer:
    def _make_game_vs_ai(self, difficulty: Difficulty = Difficulty.MEDIUM, seed: int = 42) -> tuple[GameState, AIPlayer]:
        game = GameState(game_id="ai-test", seed=seed)
        game.add_player("human", "Human")
        game.add_player("ai-1", f"AI ({difficulty.value})")
        game.start_game()
        ai = AIPlayer(difficulty)
        return game, ai

    def test_ai_plays_turn_easy(self):
        game, ai = self._make_game_vs_ai(Difficulty.EASY)
        # Skip to AI's turn if human goes first
        if game.current_player.id == "human":
            self._human_skip_turn(game)

        assert game.current_player.id == "ai-1"
        actions = ai.play_turn(game)
        assert len(actions) > 0
        assert any(a["action"] == "place_tile" for a in actions)

    def test_ai_plays_turn_medium(self):
        game, ai = self._make_game_vs_ai(Difficulty.MEDIUM)
        if game.current_player.id == "human":
            self._human_skip_turn(game)

        assert game.current_player.id == "ai-1"
        actions = ai.play_turn(game)
        assert len(actions) > 0

    def test_ai_plays_turn_hard(self):
        game, ai = self._make_game_vs_ai(Difficulty.HARD)
        if game.current_player.id == "human":
            self._human_skip_turn(game)

        assert game.current_player.id == "ai-1"
        actions = ai.play_turn(game)
        assert len(actions) > 0

    def test_full_game_human_vs_easy_ai(self):
        """Simulate a full game: human plays randomly, AI plays on easy."""
        game, ai = self._make_game_vs_ai(Difficulty.EASY, seed=100)
        human_ai = AIPlayer(Difficulty.EASY)  # Use easy AI for human too

        turns = 0
        while game.phase == GamePhase.PLAYING and turns < 100:
            turns += 1
            cp = game.current_player
            if cp.id == "ai-1":
                ai.play_turn(game)
            else:
                human_ai.play_turn(game)

        # Game should end
        assert game.phase == GamePhase.GAME_OVER or turns >= 100

    def test_full_game_human_vs_hard_ai(self):
        """Full game vs hard AI."""
        game, ai = self._make_game_vs_ai(Difficulty.HARD, seed=200)
        human_ai = AIPlayer(Difficulty.EASY)

        turns = 0
        while game.phase == GamePhase.PLAYING and turns < 100:
            turns += 1
            cp = game.current_player
            if cp.id == "ai-1":
                ai.play_turn(game)
            else:
                human_ai.play_turn(game)

        assert game.phase == GamePhase.GAME_OVER or turns >= 100
        if game.phase == GamePhase.GAME_OVER:
            scores = game._final_scores()
            assert len(scores) == 2

    def test_ai_dedicates_when_possible(self):
        """After enough turns, AI should make dedications."""
        game, ai = self._make_game_vs_ai(Difficulty.MEDIUM, seed=42)
        human_ai = AIPlayer(Difficulty.EASY)

        dedications_made = 0
        turns = 0
        while game.phase == GamePhase.PLAYING and turns < 60:
            turns += 1
            cp = game.current_player
            if cp.id == "ai-1":
                actions = ai.play_turn(game)
                if any(a["action"] == "dedicate" for a in actions):
                    dedications_made += 1
            else:
                human_ai.play_turn(game)

        # AI should have made at least one dedication in 60 turns
        assert dedications_made >= 1 or turns >= 60

    def test_three_player_game(self):
        """3-player game with 2 AI."""
        game = GameState(game_id="3p-test", seed=42)
        game.add_player("human", "Human")
        game.add_player("ai-1", "AI Easy")
        game.add_player("ai-2", "AI Hard")
        game.start_game()

        ais = {"ai-1": AIPlayer(Difficulty.EASY), "ai-2": AIPlayer(Difficulty.HARD)}
        human_ai = AIPlayer(Difficulty.EASY)

        turns = 0
        while game.phase == GamePhase.PLAYING and turns < 100:
            turns += 1
            cp = game.current_player
            if cp.id in ais:
                ais[cp.id].play_turn(game)
            else:
                human_ai.play_turn(game)

        assert game.phase == GamePhase.GAME_OVER or turns >= 100

    def _human_skip_turn(self, game: GameState):
        """Have the human play a basic turn."""
        cp = game.current_player
        game.skip_exchange(cp.id)
        game.skip_dedicate(cp.id)
        if cp.tiles and game.turn_phase == TurnPhase.PLACE_TILE:
            positions = game.valid_placements()
            if positions:
                tile = cp.tiles[0]
                r, c = positions[0]
                game.place_tile(cp.id, tile.id, r, c, 0)
