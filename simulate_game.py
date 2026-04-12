#!/usr/bin/env python3
"""Simulate a full 4-player Lanterns game and verify integrity."""

from server.engine.game import GameState, GamePhase, TurnPhase
from server.engine.tiles import Color
from server.engine.scoring import available_dedications
from server.engine.ai import AIPlayer, Difficulty


def run_simulation():
    gs = GameState(game_id="sim-4p", seed=77)
    gs.add_player("p1", "Alice")
    gs.add_player("p2", "Bob")
    gs.add_player("p3", "Carol")
    gs.add_player("p4", "Dave")
    gs.start_game()

    print("=== GAME SETUP ===")
    print(f"Players: {[p.name for p in gs.players]}")
    print(f"First player: {gs.current_player.name} (seat {gs.current_player.seat})")
    print(f"Draw pile: {len(gs.draw_pile)} tiles")
    start = gs.board[(0, 0)]
    print(f"Starting tile: N={start.color_at('north').value} E={start.color_at('east').value} "
          f"S={start.color_at('south').value} W={start.color_at('west').value}")
    for p in gs.players:
        cards = {c.value: n for c, n in p.hand.cards.items() if n > 0}
        print(f"  {p.name}: {p.hand.card_count()} card(s), {len(p.tiles)} tiles | {cards}")
    print(f"Supply: {gs.card_supply.to_dict()}")
    print()

    # All 4 players use Hard AI
    ais = {p.id: AIPlayer(Difficulty.HARD) for p in gs.players}

    turns = 0
    max_turns = 200
    dedications_made = []
    exchanges_made = []

    while gs.phase == GamePhase.PLAYING and turns < max_turns:
        cp = gs.current_player
        turns += 1

        ai = ais[cp.id]
        actions = ai.play_turn(gs)

        for a in actions:
            if a["action"] == "dedicate":
                dedications_made.append((cp.name, a["type"], a.get("vp", "?")))
            elif a["action"] == "exchange":
                exchanges_made.append(cp.name)

        if turns % 10 == 0:
            action_list = [a["action"] for a in actions]
            print(f"Turn {turns:3d}: {cp.name:6s} did {action_list} | draw={len(gs.draw_pile)}")

    print()
    print(f"=== GAME ENDED after {turns} turns ===")
    print(f"Phase: {gs.phase.value}")
    print(f"Board size: {len(gs.board)} tiles")
    print(f"Draw pile remaining: {len(gs.draw_pile)}")
    print()

    # Dedications summary
    print(f"=== DEDICATIONS ({len(dedications_made)} total) ===")
    for name, dtype, vp in dedications_made:
        print(f"  {name}: {dtype} -> {vp} VP")
    print(f"Exchanges made: {len(exchanges_made)}")
    print()

    # Final scores
    print("=== FINAL SCORES ===")
    scores = gs._final_scores()
    for s in scores:
        p = gs.get_player(s["player_id"])
        cards = {c.value: n for c, n in p.hand.cards.items() if n > 0}
        print(f"  #{s['rank']} {s['name']}: {s['vp']} VP | {s['favor_tokens']} favors | {s['lantern_cards']} cards")
        print(f"       Dedications: {p.hand.dedications}")

    # ---- Integrity checks ----
    print()
    print("=== INTEGRITY CHECKS ===")
    errors = []

    # Total lantern cards in system
    total_cards = sum(gs.card_supply.piles.values()) + sum(p.hand.card_count() for p in gs.players)
    expected_cards = 8 * 7  # 56
    status = "OK" if total_cards == expected_cards else "FAIL"
    print(f"Cards: {total_cards} in system (expected {expected_cards}) [{status}]")
    if status == "FAIL":
        errors.append(f"Card count mismatch: {total_cards} != {expected_cards}")

    # All tiles placed
    tiles_on_board = len(gs.board)
    tiles_in_hands = sum(len(p.tiles) for p in gs.players)
    print(f"Tiles: board={tiles_on_board}, hands={tiles_in_hands}, draw={len(gs.draw_pile)}")

    # Favor token pool
    total_favors = gs.favor_token_pool + sum(p.hand.favor_tokens for p in gs.players)
    status = "OK" if total_favors == 20 else "FAIL"
    print(f"Favors: pool={gs.favor_token_pool} + players={sum(p.hand.favor_tokens for p in gs.players)} = {total_favors} (expected 20) [{status}]")
    if status == "FAIL":
        errors.append(f"Favor token mismatch: {total_favors} != 20")

    # Dedication tokens
    ded = gs.dedications.to_dict()
    remaining = len(ded["four_of_a_kind"]) + len(ded["three_pairs"]) + len(ded["seven_unique"]) + ded["generic_remaining"]
    used = len(dedications_made)
    total_tokens = remaining + used
    status = "OK" if total_tokens == 30 else "FAIL"
    print(f"Dedication tokens: {remaining} left + {used} used = {total_tokens} (expected 30) [{status}]")
    if status == "FAIL":
        errors.append(f"Dedication token mismatch: {total_tokens} != 30")

    # Game actually ended
    status = "OK" if gs.phase == GamePhase.GAME_OVER else "FAIL"
    print(f"Game ended properly: {gs.phase.value} [{status}]")
    if status == "FAIL":
        errors.append("Game did not reach GAME_OVER")

    # All players got final turns
    status = "OK" if gs.final_round_started else "FAIL"
    print(f"Final round occurred: {gs.final_round_started} [{status}]")
    if status == "FAIL":
        errors.append("Final round never started")

    print()
    if errors:
        print("=== FAILURES ===")
        for e in errors:
            print(f"  ✗ {e}")
    else:
        print("=== ALL CHECKS PASSED ✓ ===")

    return len(errors) == 0


if __name__ == "__main__":
    run_simulation()
