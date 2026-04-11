"""
WebSocket message protocol for Lanterns.

All client↔server communication uses JSON messages with a "type" field.
Server-authoritative: clients send intents, server validates and broadcasts state.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any


# Client → Server message types
class ClientMsg:
    # Lobby
    CREATE_GAME = "create_game"
    CREATE_VS_AI = "create_vs_ai"  # Start a game vs AI immediately
    JOIN_GAME = "join_game"
    START_GAME = "start_game"

    # Gameplay
    SKIP_EXCHANGE = "skip_exchange"
    EXCHANGE = "exchange"
    SKIP_DEDICATE = "skip_dedicate"
    DEDICATE = "dedicate"
    PLACE_TILE = "place_tile"


# Server → Client message types
class ServerMsg:
    ERROR = "error"
    GAME_CREATED = "game_created"
    PLAYER_JOINED = "player_joined"
    GAME_STARTED = "game_started"
    GAME_STATE = "game_state"
    ACTION_RESULT = "action_result"
    GAME_OVER = "game_over"
    PLAYER_DISCONNECTED = "player_disconnected"
    LOBBY_UPDATE = "lobby_update"


def error_msg(message: str) -> dict:
    return {"type": ServerMsg.ERROR, "message": message}


def game_state_msg(game_state: dict) -> dict:
    return {"type": ServerMsg.GAME_STATE, **game_state}


def action_result_msg(action: str, result: dict) -> dict:
    return {"type": ServerMsg.ACTION_RESULT, "action": action, **result}


def game_over_msg(scores: list[dict]) -> dict:
    return {"type": ServerMsg.GAME_OVER, "scores": scores}
