"""
Lanterns Game Server — FastAPI + WebSocket.

Serves the static frontend and handles real-time game communication.
Server-authoritative: all game logic runs here, clients are display + input.
"""
from __future__ import annotations

import json
import uuid
import logging
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from .engine.game import GameState, GamePhase, TurnPhase
from .engine.tiles import Color
from .engine.cards import DedicationType
from .engine.scoring import available_dedications
from .engine.ai import AIPlayer, Difficulty
from .lobby import Lobby, LobbyGame
from .protocol import ClientMsg, ServerMsg, error_msg, game_state_msg, action_result_msg, game_over_msg

import asyncio

# AI player names by difficulty
AI_NAMES = {
    Difficulty.EASY: ["Rookie Mei", "Beginner Lin", "Novice Jun"],
    Difficulty.MEDIUM: ["Artisan Wei", "Skilled Yuki", "Adept Hana"],
    Difficulty.HARD: ["Master Chen", "Grandmaster Zhao", "Sage Akira"],
}

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("lanterns")

app = FastAPI(title="Lanterns: The Harvest Festival")

# Serve static files
STATIC_DIR = Path(__file__).parent.parent / "static"
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

# Global lobby
lobby = Lobby()

# Track AI players per game: game_id -> {player_id: AIPlayer}
game_ai_players: dict[str, dict[str, AIPlayer]] = {}


@app.get("/")
async def index():
    return FileResponse(str(STATIC_DIR / "index.html"))


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "active_games": len(lobby.games),
    }


@app.get("/api/games")
async def list_games():
    return {"games": lobby.list_games()}


# ---------------------------------------------------------------------------
# WebSocket Handler
# ---------------------------------------------------------------------------

@app.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
    player_name: str = Query(default="Anonymous"),
):
    await websocket.accept()
    player_id = uuid.uuid4().hex[:12]
    current_game: Optional[LobbyGame] = None

    logger.info(f"Player connected: {player_name} ({player_id})")

    try:
        # Send player their ID
        await websocket.send_json({
            "type": "connected",
            "player_id": player_id,
            "player_name": player_name,
        })

        while True:
            data = await websocket.receive_json()
            msg_type = data.get("type")

            if msg_type == ClientMsg.CREATE_GAME:
                current_game = lobby.create_game()
                gs = current_game.game_state
                player = gs.add_player(player_id, player_name)
                current_game.connections[player_id] = websocket

                await websocket.send_json({
                    "type": ServerMsg.GAME_CREATED,
                    "game_id": current_game.game_id,
                    "player": player.to_dict(reveal_tiles=True) if player else None,
                })
                logger.info(f"{player_name} created game {current_game.game_id}")

            elif msg_type == ClientMsg.CREATE_VS_AI:
                # Create game, add AI opponents, start immediately
                difficulty_str = data.get("difficulty", "medium")
                num_ai = min(max(data.get("num_ai", 1), 1), 3)  # 1-3 AI players
                try:
                    difficulty = Difficulty(difficulty_str)
                except ValueError:
                    difficulty = Difficulty.MEDIUM

                current_game = lobby.create_game()
                gs = current_game.game_state
                player = gs.add_player(player_id, player_name)
                current_game.connections[player_id] = websocket

                # Add AI players
                ai_dict: dict[str, AIPlayer] = {}
                for i in range(num_ai):
                    ai_id = f"ai-{uuid.uuid4().hex[:8]}"
                    ai_name = AI_NAMES[difficulty][i % len(AI_NAMES[difficulty])]
                    ai_label = f"{ai_name} ({difficulty.value})"
                    gs.add_player(ai_id, ai_label)
                    ai_dict[ai_id] = AIPlayer(difficulty)

                game_ai_players[current_game.game_id] = ai_dict
                gs.start_game()

                logger.info(f"{player_name} started vs {num_ai} AI ({difficulty.value}) — game {current_game.game_id}")

                # Send initial game state
                await _broadcast_game_state(current_game)

                # If AI goes first, play their turn
                await _play_ai_turns(current_game)

            elif msg_type == ClientMsg.JOIN_GAME:
                game_id = data.get("game_id", "").strip()
                lg = lobby.get_game(game_id)
                if not lg:
                    await websocket.send_json(error_msg(f"Game '{game_id}' not found"))
                    continue
                if not lg.is_joinable:
                    await websocket.send_json(error_msg("Game is full or already started"))
                    continue

                player = lg.game_state.add_player(player_id, player_name)
                if not player:
                    await websocket.send_json(error_msg("Could not join game"))
                    continue

                current_game = lg
                current_game.connections[player_id] = websocket

                # Notify joiner
                await websocket.send_json({
                    "type": ServerMsg.PLAYER_JOINED,
                    "game_id": lg.game_id,
                    "player": player.to_dict(reveal_tiles=True),
                    "all_players": [p.to_dict() for p in lg.game_state.players],
                })
                # Notify other players
                await _broadcast(lg, {
                    "type": ServerMsg.PLAYER_JOINED,
                    "player": player.to_dict(),
                    "all_players": [p.to_dict() for p in lg.game_state.players],
                }, exclude=player_id)
                logger.info(f"{player_name} joined game {lg.game_id}")

            elif msg_type == ClientMsg.START_GAME:
                if not current_game:
                    await websocket.send_json(error_msg("Not in a game"))
                    continue

                gs = current_game.game_state
                if gs.num_players < 2:
                    await websocket.send_json(error_msg("Need at least 2 players"))
                    continue

                if not gs.start_game():
                    await websocket.send_json(error_msg("Could not start game"))
                    continue

                # Send personalized state to each player
                await _broadcast_game_state(current_game)
                logger.info(f"Game {current_game.game_id} started with {gs.num_players} players")

            elif msg_type == ClientMsg.SKIP_EXCHANGE:
                result = await _handle_game_action(
                    current_game, player_id, websocket,
                    lambda gs: gs.skip_exchange(player_id),
                    "skip_exchange"
                )

            elif msg_type == ClientMsg.EXCHANGE:
                give = data.get("give_color")
                take = data.get("take_color")
                if not give or not take:
                    await websocket.send_json(error_msg("Missing give_color or take_color"))
                    continue
                try:
                    give_c = Color(give)
                    take_c = Color(take)
                except ValueError:
                    await websocket.send_json(error_msg("Invalid color"))
                    continue
                result = await _handle_game_action(
                    current_game, player_id, websocket,
                    lambda gs: gs.exchange(player_id, give_c, take_c),
                    "exchange"
                )

            elif msg_type == ClientMsg.SKIP_DEDICATE:
                result = await _handle_game_action(
                    current_game, player_id, websocket,
                    lambda gs: gs.skip_dedicate(player_id),
                    "skip_dedicate"
                )

            elif msg_type == ClientMsg.DEDICATE:
                ded_type = data.get("dedication_type")
                colors_raw = data.get("colors", [])
                if not ded_type or not colors_raw:
                    await websocket.send_json(error_msg("Missing dedication_type or colors"))
                    continue
                try:
                    colors = [Color(c) for c in colors_raw]
                except ValueError:
                    await websocket.send_json(error_msg("Invalid color in dedication"))
                    continue
                result = await _handle_game_action(
                    current_game, player_id, websocket,
                    lambda gs: gs.dedicate(player_id, ded_type, colors),
                    "dedicate"
                )

            elif msg_type == ClientMsg.PLACE_TILE:
                tile_id = data.get("tile_id")
                row = data.get("row")
                col = data.get("col")
                rotation = data.get("rotation", 0)
                if tile_id is None or row is None or col is None:
                    await websocket.send_json(error_msg("Missing tile_id, row, or col"))
                    continue
                result = await _handle_game_action(
                    current_game, player_id, websocket,
                    lambda gs: gs.place_tile(player_id, tile_id, row, col, rotation),
                    "place_tile"
                )

            else:
                await websocket.send_json(error_msg(f"Unknown message type: {msg_type}"))

    except WebSocketDisconnect:
        logger.info(f"Player disconnected: {player_name} ({player_id})")
        if current_game:
            current_game.connections.pop(player_id, None)
            player = current_game.game_state.get_player(player_id)
            if player:
                player.connected = False
            await _broadcast(current_game, {
                "type": ServerMsg.PLAYER_DISCONNECTED,
                "player_id": player_id,
                "player_name": player_name,
            })
    except Exception as e:
        logger.exception(f"WebSocket error for {player_name}: {e}")
        if current_game:
            current_game.connections.pop(player_id, None)


async def _handle_game_action(
    lg: Optional[LobbyGame],
    player_id: str,
    websocket: WebSocket,
    action_fn,
    action_name: str,
) -> Optional[dict]:
    """Execute a game action and broadcast results."""
    if not lg:
        await websocket.send_json(error_msg("Not in a game"))
        return None

    gs = lg.game_state
    result = action_fn(gs)

    if result.get("error"):
        logger.warning(f"Action '{action_name}' failed for {player_id}: {result['error']} (phase={gs.turn_phase.value})")
        await websocket.send_json(error_msg(result["error"]))
        return result

    logger.info(f"Action '{action_name}' succeeded for {player_id}: {result}")

    # Check for game over
    if result.get("game_over"):
        await _broadcast(lg, game_over_msg(result["final_scores"]))

    # Broadcast updated state to all players
    await _broadcast_game_state(lg)

    # If it's now an AI player's turn, auto-play
    if gs.phase == GamePhase.PLAYING:
        await _play_ai_turns(lg)

    return result


async def _play_ai_turns(lg: LobbyGame) -> None:
    """Auto-play all consecutive AI turns with a small delay for UX."""
    gs = lg.game_state
    ai_dict = game_ai_players.get(lg.game_id, {})

    if not ai_dict:
        return

    safety = 0
    max_ai_turns = 50  # Safety limit

    while (gs.phase == GamePhase.PLAYING
           and gs.current_player.id in ai_dict
           and safety < max_ai_turns):
        safety += 1

        # Brief delay so human can see AI moves
        await asyncio.sleep(0.8)

        ai = ai_dict[gs.current_player.id]
        actions = ai.play_turn(gs)

        logger.info(f"AI {gs.current_player.name} played: {[a['action'] for a in actions]}")

        # Check for game over after AI turn
        if gs.phase == GamePhase.GAME_OVER:
            scores = gs._final_scores()
            await _broadcast(lg, game_over_msg(scores))
            break

        # Broadcast updated state after AI turn
        await _broadcast_game_state(lg)


async def _broadcast_game_state(lg: LobbyGame) -> None:
    """Send personalized game state to each connected player."""
    for pid, ws in list(lg.connections.items()):
        try:
            state = lg.game_state.to_dict(for_player_id=pid)
            await ws.send_json(game_state_msg(state))
        except Exception:
            lg.connections.pop(pid, None)


async def _broadcast(lg: LobbyGame, message: dict, exclude: str | None = None) -> None:
    """Broadcast a message to all connected players in a game."""
    for pid, ws in list(lg.connections.items()):
        if pid == exclude:
            continue
        try:
            await ws.send_json(message)
        except Exception:
            lg.connections.pop(pid, None)
