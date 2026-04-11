"""
Game lobby — manages game creation, joining, and player tracking.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from typing import Optional

from .engine.game import GameState, GamePhase


@dataclass
class LobbyGame:
    """A game in the lobby, with WebSocket connections tracked."""
    game_state: GameState
    connections: dict[str, object] = field(default_factory=dict)  # player_id → websocket

    @property
    def game_id(self) -> str:
        return self.game_state.game_id

    @property
    def is_joinable(self) -> bool:
        return (self.game_state.phase == GamePhase.WAITING
                and self.game_state.num_players < 4)


class Lobby:
    """Manages all active games."""

    def __init__(self):
        self.games: dict[str, LobbyGame] = {}

    def create_game(self, seed: int | None = None) -> LobbyGame:
        game_id = uuid.uuid4().hex[:8]
        game_state = GameState(game_id=game_id, seed=seed)
        lobby_game = LobbyGame(game_state=game_state)
        self.games[game_id] = lobby_game
        return lobby_game

    def get_game(self, game_id: str) -> Optional[LobbyGame]:
        return self.games.get(game_id)

    def list_games(self) -> list[dict]:
        """List joinable games for the lobby view."""
        result = []
        for lg in self.games.values():
            result.append({
                "game_id": lg.game_id,
                "players": [p.name for p in lg.game_state.players],
                "num_players": lg.game_state.num_players,
                "phase": lg.game_state.phase.value,
                "joinable": lg.is_joinable,
            })
        return result

    def remove_game(self, game_id: str) -> None:
        self.games.pop(game_id, None)

    def cleanup_finished(self) -> int:
        """Remove games that have been over for a while."""
        to_remove = [
            gid for gid, lg in self.games.items()
            if lg.game_state.phase == GamePhase.GAME_OVER
            and not lg.connections
        ]
        for gid in to_remove:
            del self.games[gid]
        return len(to_remove)
