/**
 * Main Lanterns application — ties WebSocket, Board, Hand, and HUD together.
 */
(function () {
    const ws = new LanternsWS();
    const board = new BoardRenderer('board-svg');
    const hand = new HandRenderer();
    const hud = new HUD();

    let myId = null;
    let gameState = null;
    let coachDismissed = false;
    window._dismissCoach = () => { coachDismissed = true; document.getElementById('coach-bar').classList.remove('visible'); };
    let tutorialShownOnFirstGame = false;
    let gamePollInterval = null;

    // ===== URL Parameter Auto-Start =====
    const urlParams = new URLSearchParams(window.location.search);
    const autoMode = urlParams.get('mode');         // 'ai'
    const autoDifficulty = urlParams.get('difficulty'); // 'easy', 'medium', 'hard'
    const autoName = urlParams.get('autoname') || '';
    const autoNumAI = parseInt(urlParams.get('num_ai') || '1') || 1;

    // ===== Screen Management =====
    function showScreen(id) {
        document.querySelectorAll('.screen').forEach(s => s.classList.remove('active'));
        document.getElementById(id).classList.add('active');
        // Manage game list polling
        if (id === 'lobby-screen') startGamePoll();
        else stopGamePoll();
    }

    // ===== Lobby =====
    const nameInput = document.getElementById('player-name');
    const btnCreate = document.getElementById('btn-create');
    const btnJoin = document.getElementById('btn-join');
    const joinCode = document.getElementById('join-code');
    const btnVsAI = document.getElementById('btn-vs-ai');

    // Difficulty selector
    let selectedDifficulty = 'easy';
    document.querySelectorAll('.diff-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.diff-btn').forEach(b => b.classList.remove('selected'));
            btn.classList.add('selected');
            selectedDifficulty = btn.dataset.diff;
        });
    });

    function connectAndDo(action) {
        const name = nameInput.value.trim() || 'Player';
        ws.connect(name);
        ws.on('connected', (data) => {
            myId = data.player_id;
            action();
        });
    }

    btnVsAI.addEventListener('click', () => {
        const numAI = parseInt(document.getElementById('ai-count').value) || 1;
        connectAndDo(() => ws.createVsAI(selectedDifficulty, numAI));
    });

    btnCreate.addEventListener('click', () => {
        connectAndDo(() => ws.createGame());
    });

    btnJoin.addEventListener('click', () => {
        const code = joinCode.value.trim();
        if (!code) return;
        connectAndDo(() => ws.joinGame(code));
    });

    // ===== Waiting Room =====
    ws.on('game_created', (data) => {
        document.getElementById('wait-game-id').textContent = data.game_id;
        document.getElementById('wait-code-display').textContent = data.game_id;
        showScreen('waiting-screen');
        updateWaitingRoom([data.player]);
        // Show start button for creator
        document.getElementById('btn-start').style.display = 'inline-block';
    });

    ws.on('player_joined', (data) => {
        if (!document.getElementById('waiting-screen').classList.contains('active')) {
            // We just joined
            document.getElementById('wait-game-id').textContent = data.game_id;
            document.getElementById('wait-code-display').textContent = data.game_id;
            showScreen('waiting-screen');
        }
        updateWaitingRoom(data.all_players);
    });

    function updateWaitingRoom(players) {
        const el = document.getElementById('wait-players');
        el.innerHTML = '';
        for (const p of players) {
            const chip = document.createElement('div');
            chip.className = 'player-chip';
            chip.textContent = `${p.name} (Seat ${p.seat + 1})`;
            el.appendChild(chip);
        }
        document.getElementById('wait-status').textContent =
            `${players.length}/4 players · ${players.length >= 2 ? 'Ready to start!' : 'Need at least 2 players'}`;
    }

    document.getElementById('btn-start').addEventListener('click', () => {
        ws.startGame();
    });

    // ===== Game State Updates =====
    ws.on('game_state', (data) => {
        const prevState = gameState;
        gameState = data;
        showScreen('game-screen');

        // Detect VP changes for toast feedback
        if (prevState && myId) {
            const prevMe = prevState.players.find(p => p.id === myId);
            const newMe = data.players.find(p => p.id === myId);
            if (prevMe && newMe && newMe.hand.total_vp > prevMe.hand.total_vp) {
                const gained = newMe.hand.total_vp - prevMe.hand.total_vp;
                _showToast(`🏮 Dedication! +${gained} VP (Total: ${newMe.hand.total_vp})`, 'success');
            }
        }

        renderGame();
    });

    ws.on('game_over', (data) => {
        showGameOver(data.scores);
    });

    ws.on('error', (data) => {
        console.warn('Server error:', data.message);
        // Show as a prominent toast notification
        hud.addLogEntry(document.getElementById('log-entries'), `⚠ ${data.message}`);
        _showToast(data.message, 'error');
    });

    function _showToast(message, type = 'info') {
        const toast = document.createElement('div');
        toast.className = `toast toast-${type}`;
        toast.textContent = message;
        toast.style.cssText = `
            position: fixed; top: 60px; left: 50%; transform: translateX(-50%);
            background: ${type === 'error' ? '#dc3545' : type === 'success' ? '#28a745' : '#f0a030'};
            color: white; padding: 10px 24px; border-radius: 8px; z-index: 9999;
            font-size: 0.95rem; font-weight: 600; box-shadow: 0 4px 12px rgba(0,0,0,0.3);
            animation: fadeInOut 3s ease forwards;
        `;
        document.body.appendChild(toast);
        setTimeout(() => toast.remove(), 3000);
    }

    function _showColorPicker(excludeColor, onSelect) {
        // Remove any existing picker
        document.querySelectorAll('.color-picker-overlay').forEach(el => el.remove());

        const colors = ['red', 'orange', 'green', 'blue', 'purple', 'white', 'black'];
        const supply = gameState ? gameState.card_supply : {};

        const overlay = document.createElement('div');
        overlay.className = 'color-picker-overlay';
        overlay.style.cssText = `
            position: fixed; top: 0; left: 0; right: 0; bottom: 0;
            background: rgba(0,0,0,0.6); z-index: 9998;
            display: flex; align-items: center; justify-content: center;
        `;

        const panel = document.createElement('div');
        panel.style.cssText = `
            background: var(--bg-panel, #1a2035); border: 1px solid var(--border, #2a2f45);
            border-radius: 12px; padding: 20px; text-align: center;
            box-shadow: 0 8px 32px rgba(0,0,0,0.5);
        `;

        const title = document.createElement('div');
        title.style.cssText = 'color: #e8e6e3; font-size: 1rem; margin-bottom: 12px; font-weight: 600;';
        title.textContent = `Giving up ${excludeColor} — pick the color you want:`;
        panel.appendChild(title);

        const grid = document.createElement('div');
        grid.style.cssText = 'display: flex; gap: 8px; flex-wrap: wrap; justify-content: center;';

        for (const color of colors) {
            if (color === excludeColor) continue;
            const count = supply[color] || 0;

            const btn = document.createElement('button');
            btn.className = `card-pip bg-${color}`;
            btn.style.cssText = `
                width: 60px; height: 72px; border-radius: 8px; cursor: pointer;
                font-size: 0.9rem; font-weight: 700; color: #fff;
                border: 2px solid rgba(255,255,255,0.3);
                text-shadow: 0 1px 3px rgba(0,0,0,0.8);
                display: flex; flex-direction: column; align-items: center; justify-content: center;
                ${count === 0 ? 'opacity: 0.3; cursor: not-allowed;' : ''}
            `;
            btn.innerHTML = `${color}<br><span style="font-size:0.7rem">(${count})</span>`;

            if (count > 0) {
                btn.addEventListener('click', () => {
                    overlay.remove();
                    onSelect(color);
                });
            }

            grid.appendChild(btn);
        }
        panel.appendChild(grid);

        const cancel = document.createElement('button');
        cancel.textContent = 'Cancel';
        cancel.style.cssText = `
            margin-top: 12px; padding: 6px 20px; background: transparent;
            border: 1px solid #555; color: #aaa; border-radius: 6px; cursor: pointer;
        `;
        cancel.onclick = () => overlay.remove();
        panel.appendChild(cancel);

        overlay.appendChild(panel);
        overlay.addEventListener('click', (e) => { if (e.target === overlay) overlay.remove(); });
        document.body.appendChild(overlay);
    }

    // ===== Render Game =====
    function renderGame() {
        if (!gameState) return;

        const gs = gameState;
        const isMyTurn = gs.current_player === myId;
        const myPlayer = gs.players.find(p => p.id === myId);

        // Tutorial is available via "How to Play" button — don't force it

        // Track turns for coach tips
        if (isMyTurn) turnCount = gs.turn_number;

        // Coach bar
        updateCoach(gs.turn_phase, isMyTurn);

        // HUD
        hud.renderTurnIndicator(
            document.getElementById('turn-indicator'),
            gs.current_player, gs.turn_phase, myId, gs.players
        );
        hud.renderSupply(document.getElementById('supply-display'), gs.card_supply);
        hud.renderDedications(document.getElementById('dedication-stacks'), gs.dedications);
        hud.renderOpponents(
            document.getElementById('opponents-bar'),
            gs.players, myId, gs.current_player
        );

        // Board
        board.render(gs.board, isMyTurn ? gs.valid_positions : null);

        // Player's own stuff
        if (myPlayer) {
            hand.renderMyCards(
                document.getElementById('my-cards'),
                myPlayer.hand.cards,
                myPlayer.hand.favor_tokens,
                myPlayer.hand.total_vp,
                myPlayer.hand.dedications
            );
            hand.renderMyTiles(
                document.getElementById('my-tiles'),
                myPlayer.tiles || []
            );
        }

        // Action buttons
        hud.renderActionButtons(
            document.getElementById('action-buttons'),
            gs.turn_phase,
            isMyTurn,
            myPlayer?.hand || {},
            hand.getSelectedCards()
        );

        // Wire up action buttons
        wireActionButtons();
    }

    function wireActionButtons() {
        const skipExch = document.getElementById('btn-skip-exchange');
        if (skipExch) skipExch.onclick = () => { ws.skipExchange(); hand.clearSelection(); };

        const doExch = document.getElementById('btn-do-exchange');
        if (doExch) doExch.onclick = () => {
            const selected = hand.getSelectedCards();
            if (selected.length !== 1) {
                _showToast('Select exactly 1 card to give up, then click Exchange', 'error');
                return;
            }
            const give = selected[0];

            // Show color picker overlay instead of prompt()
            _showColorPicker(give, (take) => {
                ws.exchange(give, take);
                hand.clearSelection();
            });
        };

        const skipDed = document.getElementById('btn-skip-dedicate');
        if (skipDed) skipDed.onclick = () => { ws.skipDedicate(); hand.clearSelection(); };

        const doDed = document.getElementById('btn-do-dedicate');
        if (doDed) doDed.onclick = () => {
            const selected = hand.getSelectedCards();
            let dedType = null;

            // Auto-detect dedication type from selection
            if (selected.length === 7 && new Set(selected).size === 7) {
                dedType = 'seven_unique';
            } else if (selected.length === 6) {
                const counts = {};
                selected.forEach(c => counts[c] = (counts[c] || 0) + 1);
                if (Object.keys(counts).length === 3 && Object.values(counts).every(v => v === 2)) {
                    dedType = 'three_pairs';
                }
            } else if (selected.length === 4 && new Set(selected).size === 1) {
                dedType = 'four_of_a_kind';
            }

            if (!dedType) {
                const n = selected.length;
                let hint = '';
                if (n === 0) {
                    hint = 'Click your lantern cards below to select them first.';
                } else if (n < 4) {
                    hint = `You selected ${n} card(s). Click cards more times to select more. Need: 4 same color, 6 for pairs, or 7 unique.`;
                } else if (n === 4) {
                    hint = 'For Four of a Kind, all 4 cards must be the same color. Click to adjust.';
                } else if (n === 5) {
                    hint = `${n} cards selected — doesn't match any set. Need exactly 4 (same color), 6 (3 pairs), or 7 (all unique).`;
                } else if (n === 6) {
                    hint = 'For Three Pairs, you need exactly 2 each of 3 different colors. Click to adjust.';
                } else if (n === 7) {
                    hint = 'For Seven Unique, you need 1 of each of the 7 different colors.';
                } else {
                    hint = `Too many cards (${n}). Max is 7 for Seven Unique.`;
                }
                hud.addLogEntry(document.getElementById('log-entries'), hint);
                return;
            }

            ws.dedicate(dedType, selected);
            hand.clearSelection();
        };
    }

    // ===== Board Placement =====
    board.onSpotClick = (row, col) => {
        if (!gameState || gameState.current_player !== myId) return;
        if (hand.selectedTileId === null) {
            hud.addLogEntry(document.getElementById('log-entries'), 'Select a tile from your hand first');
            return;
        }

        ws.placeTile(hand.selectedTileId, row, col, hand.selectedTileRotation);
        hand.clearSelection();
    };

    // ===== Game Over =====
    function showGameOver(scores) {
        const overlay = document.getElementById('game-over-overlay');
        overlay.style.display = 'flex';

        const scoresEl = document.getElementById('final-scores');
        scoresEl.innerHTML = '';

        for (const s of scores) {
            const row = document.createElement('div');
            row.className = 'score-row';
            if (s.rank === 1) row.classList.add('winner');
            row.innerHTML = `
                <span class="score-rank">#${s.rank}</span>
                <span class="score-name">${s.name}${s.player_id === myId ? ' (you)' : ''}</span>
                <span class="score-vp">${s.vp} VP</span>
            `;
            scoresEl.appendChild(row);
        }
    }

    document.getElementById('btn-new-game').addEventListener('click', () => {
        document.getElementById('game-over-overlay').style.display = 'none';
        gameState = null;
        hand.clearSelection();
        lastCoachKey = null;
        lastSmartCoach = '';
        turnCount = 0;
        ws.off('connected');
        ws.disconnect();
        showScreen('lobby-screen');
    });

    // Play Again — restart with same settings
    document.getElementById('btn-play-again').addEventListener('click', () => {
        document.getElementById('game-over-overlay').style.display = 'none';
        gameState = null;
        hand.clearSelection();
        lastCoachKey = null;
        turnCount = 0;
        tutorialShownOnFirstGame = true; // Don't re-show tutorial
        const name = nameInput.value.trim() || 'Player';
        connectAndDo(() => ws.createVsAI(selectedDifficulty, parseInt(document.getElementById('ai-count').value) || 1));
    });

    // Review rules from game over
    document.getElementById('btn-gameover-help').addEventListener('click', showTutorial);

    // Quit game
    document.getElementById('btn-quit-game').addEventListener('click', () => {
        if (!gameState || !confirm('Quit this game?')) return;
        gameState = null;
        hand.clearSelection();
        lastCoachKey = null;
        lastSmartCoach = '';
        turnCount = 0;
        document.getElementById('coach-bar').classList.remove('visible');
        ws.off('connected'); // Prevent reconnect from auto-starting a game
        ws.disconnect();
        showScreen('lobby-screen');
    });

    // ===== Handle tile selection updates =====
    hand.onTileSelect = () => {
        renderGame(); // Re-render to update valid spots visibility
    };

    // ===== Handle card selection changes =====
    hand.onCardSelectionChange = () => {
        // Re-render action buttons with updated selection
        if (gameState && myId) {
            const gs = gameState;
            const isMyTurn = gs.current_player === myId;
            const myPlayer = gs.players.find(p => p.id === myId);
            hud.renderActionButtons(
                document.getElementById('action-buttons'),
                gs.turn_phase,
                isMyTurn,
                myPlayer?.hand || {},
                hand.getSelectedCards()
            );
            wireActionButtons();
        }
    };

    // ===== Tutorial Modal =====
    function showTutorial() {
        document.getElementById('how-to-play-modal').style.display = 'flex';
    }

    function hideTutorial() {
        document.getElementById('how-to-play-modal').style.display = 'none';
    }

    document.getElementById('btn-how-to-play').addEventListener('click', showTutorial);
    document.getElementById('btn-close-tutorial').addEventListener('click', hideTutorial);
    document.getElementById('btn-close-tutorial-bottom').addEventListener('click', hideTutorial);
    document.getElementById('btn-help-ingame').addEventListener('click', showTutorial);

    // Close modal on backdrop click
    document.getElementById('how-to-play-modal').addEventListener('click', (e) => {
        if (e.target.id === 'how-to-play-modal') hideTutorial();
    });

    // ===== Coach Bar (contextual tips) =====
    const COACH_TIPS = {
        'exchange': {
            icon: '1️⃣',
            text: '<strong>Exchange Phase</strong> — You can spend 2 favor tokens (red circles) to swap one of your lantern cards for a different color. This is optional — <strong>Skip Exchange</strong> if you don\'t need to swap.'
        },
        'dedicate': {
            icon: '2️⃣',
            text: '<strong>Dedicate Phase</strong> — Trade in a set of lantern cards for VP! Click your colored cards below to select them, then hit <strong>Dedicate Selected</strong>. Need: 7 unique colors, OR 3 pairs, OR 4 of a kind. Skip if you can\'t or don\'t want to.'
        },
        'place_tile': {
            icon: '3️⃣',
            text: '<strong>Place a Tile</strong> — Click a tile in your hand (bottom), then click it again to <strong>rotate</strong> it. Finally, click a <strong>glowing dashed square</strong> on the board to place it. Try to match edge colors for bonus cards!'
        },
        'final': {
            icon: '🏁',
            text: '<strong>Final Round</strong> — All tiles have been placed! You can still Exchange and Dedicate one last time. Click <strong>End Turn</strong> when done.'
        },
        'waiting': {
            icon: '⏳',
            text: 'Waiting for the AI to play... Watch what cards they collect — you can see everyone\'s lantern cards!'
        },
        'first_turn': {
            icon: '🎓',
            text: '<strong>Welcome!</strong> Your first turn! Each turn has 3 phases: <strong>Exchange → Dedicate → Place Tile</strong>. For now, just <strong>Skip Exchange</strong>, <strong>Skip Dedicate</strong>, then place a tile. You\'ll get the hang of it!'
        }
    };

    let lastCoachKey = null;
    let turnCount = 0;

    function updateCoach(turnPhase, isMyTurn) {
        if (coachDismissed) return;

        const bar = document.getElementById('coach-bar');

        // In Easy mode, use smart context-aware coaching
        if (selectedDifficulty === 'easy' || (autoDifficulty === 'easy')) {
            updateSmartCoach(bar, turnPhase, isMyTurn);
            return;
        }

        let key;

        if (!isMyTurn) {
            key = 'waiting';
        } else if (turnCount <= 2 && turnPhase === 'exchange') {
            key = 'first_turn';
        } else {
            key = turnPhase;
        }

        if (key === lastCoachKey) return;
        lastCoachKey = key;

        const tip = COACH_TIPS[key];
        if (!tip) { bar.classList.remove('visible'); return; }

        bar.innerHTML = `
            <span class="coach-icon">${tip.icon}</span>
            <span class="coach-text">${tip.text}</span>
            <button class="coach-dismiss" onclick="window._dismissCoach()">hide tips</button>
        `;
        bar.classList.add('visible');
    }

    // ===== Smart Coach for Easy Mode =====
    // Gives specific, actionable advice about what's in your hand and what to do
    let lastSmartCoach = '';

    function updateSmartCoach(bar, turnPhase, isMyTurn) {
        if (!gameState) return;
        const gs = gameState;
        const myPlayer = gs.players.find(p => p.id === myId);
        if (!myPlayer) return;

        const cards = myPlayer.hand.cards || {};
        const favors = myPlayer.hand.favor_tokens || 0;
        const totalCards = Object.values(cards).reduce((a, b) => a + b, 0);
        const uniqueColors = Object.entries(cards).filter(([_, c]) => c > 0).length;
        const pairColors = Object.entries(cards).filter(([_, c]) => c >= 2);
        const quadColors = Object.entries(cards).filter(([_, c]) => c >= 4);
        const dedications = gs.dedications || {};

        let icon, text;

        if (!isMyTurn) {
            icon = '👀';
            text = '<strong>AI is thinking...</strong> While you wait, look at your cards at the bottom. ' +
                'You\'re collecting colored lantern cards. Your goal: trade sets of cards for <strong>VP points</strong> (top right stacks).';
            const smartKey = 'wait';
            if (smartKey === lastSmartCoach) return;
            lastSmartCoach = smartKey;
        } else if (turnPhase === 'exchange') {
            if (turnCount <= 1) {
                icon = '👋';
                text = '<strong>Your first turn!</strong> Look at the bottom of the screen — those are your <strong>lantern cards</strong> (colored rectangles). ' +
                    'You don\'t need to exchange anything yet. Click <strong>"Skip Exchange →"</strong> to continue.';
            } else if (favors >= 2) {
                // Check if exchanging would complete a set
                const advice = _getExchangeAdvice(cards, uniqueColors, pairColors, quadColors, favors);
                icon = '🔄';
                text = advice;
            } else {
                icon = '➡️';
                text = '<strong>Exchange Phase</strong> — You need 2 favor tokens (♦) to swap a card, but you only have ' +
                    favors + '. Click <strong>"Skip Exchange →"</strong>.';
            }
            const smartKey = 'exch-' + favors + '-' + uniqueColors + '-' + turnCount;
            if (smartKey === lastSmartCoach) return;
            lastSmartCoach = smartKey;
        } else if (turnPhase === 'dedicate') {
            if (turnCount <= 1) {
                icon = '➡️';
                text = '<strong>Dedicate Phase</strong> — This is where you\'d trade cards for VP... but you don\'t have enough cards yet! ' +
                    'Click <strong>"Skip Dedicate →"</strong>.';
            } else {
                const advice = _getDedicateAdvice(cards, uniqueColors, pairColors, quadColors, totalCards, dedications);
                icon = advice.icon;
                text = advice.text;
            }
            const smartKey = 'ded-' + totalCards + '-' + uniqueColors + '-' + pairColors.length + '-' + (quadColors.length > 0);
            if (smartKey === lastSmartCoach) return;
            lastSmartCoach = smartKey;
        } else if (turnPhase === 'place_tile') {
            const tiles = myPlayer.tiles || [];
            icon = '🎯';
            if (turnCount <= 1) {
                text = '<strong>Place a tile!</strong> Look at your tiles at the bottom (they have 4 colored sides). ' +
                    '<strong>Click a tile</strong> to select it, <strong>click it again to rotate</strong> it, ' +
                    'then <strong>click a glowing dashed square</strong> on the board. When you place a tile, ' +
                    '<em>everyone</em> gets a card matching the color facing them!';
            } else {
                text = _getPlacementAdvice(cards, tiles, gs);
            }
            const smartKey = 'place-' + turnCount + '-' + (tiles.length > 0 ? tiles[0].id : '');
            if (smartKey === lastSmartCoach) return;
            lastSmartCoach = smartKey;
        } else if (turnPhase === 'final') {
            const advice = _getDedicateAdvice(cards, uniqueColors, pairColors, quadColors, totalCards, dedications);
            icon = '🏁';
            text = '<strong>Last chance!</strong> ' + advice.text + ' After this, the game ends and VP are counted.';
            const smartKey = 'final-' + totalCards;
            if (smartKey === lastSmartCoach) return;
            lastSmartCoach = smartKey;
        } else {
            return;
        }

        bar.innerHTML = `
            <span class="coach-icon">${icon}</span>
            <span class="coach-text">${text}</span>
            <button class="coach-dismiss" onclick="window._dismissCoach()">hide tips</button>
        `;
        bar.classList.add('visible');
    }

    function _getExchangeAdvice(cards, uniqueColors, pairColors, quadColors, favors) {
        // Check if 1 card away from 7 unique
        if (uniqueColors === 6) {
            const missing = ['red','orange','green','blue','purple','white','black'].find(c => !cards[c] || cards[c] === 0);
            if (missing) {
                const dup = Object.entries(cards).find(([c, n]) => n >= 2);
                if (dup) {
                    return `<strong>You're 1 color from Seven Unique!</strong> You're missing <strong>${missing}</strong>. ` +
                        `You could swap a <strong>${dup[0]}</strong> (you have ${dup[1]}) for <strong>${missing}</strong>. ` +
                        `Select your ${dup[0]} card, click "Exchange", and type <strong>${missing}</strong>. Or skip if you want to wait.`;
                }
            }
        }
        // Check if 1 card from 4-of-a-kind
        const almostQuad = Object.entries(cards).find(([_, n]) => n === 3);
        if (almostQuad) {
            const [color, _] = almostQuad;
            return `<strong>Almost Four of a Kind!</strong> You have 3 <strong>${color}</strong> cards. ` +
                `You could spend 2 favors to swap a spare card for a 4th ${color}. Or skip and collect it naturally.`;
        }
        return `<strong>Exchange Phase</strong> — You have <strong>${favors} favor tokens</strong>. ` +
            `You can spend 2 to swap a card you don't need for one you do. Or click <strong>"Skip Exchange →"</strong>.`;
    }

    function _getDedicateAdvice(cards, uniqueColors, pairColors, quadColors, totalCards, dedications) {
        // Can make four of a kind?
        if (quadColors.length > 0) {
            const [color, count] = quadColors[0];
            const stackVals = dedications.four_of_a_kind || [];
            const topVP = stackVals.length > 0 ? stackVals[0] : 4;
            return {
                icon: '⭐',
                text: `<strong>You can dedicate Four of a Kind!</strong> You have ${count} <strong>${color}</strong> cards. ` +
                    `Click 4 of your ${color} cards at the bottom, then click <strong>"Dedicate Selected"</strong> to earn <strong>${topVP} VP</strong>!`
            };
        }
        // Can make three pairs?
        if (pairColors.length >= 3) {
            const pairNames = pairColors.slice(0, 3).map(([c, _]) => c).join(', ');
            const stackVals = dedications.three_pairs || [];
            const topVP = stackVals.length > 0 ? stackVals[0] : 4;
            return {
                icon: '⭐',
                text: `<strong>You can dedicate Three Pairs!</strong> You have pairs in: <strong>${pairNames}</strong>. ` +
                    `Click 2 of each (6 cards total), then <strong>"Dedicate Selected"</strong> for <strong>${topVP} VP</strong>!`
            };
        }
        // Can make seven unique?
        if (uniqueColors >= 7) {
            const stackVals = dedications.seven_unique || [];
            const topVP = stackVals.length > 0 ? stackVals[0] : 4;
            return {
                icon: '⭐',
                text: `<strong>You can dedicate Seven Unique!</strong> You have all 7 colors! ` +
                    `Click one of each color (7 cards), then <strong>"Dedicate Selected"</strong> for <strong>${topVP} VP</strong>!`
            };
        }
        // Close to something?
        if (uniqueColors >= 5) {
            const missing = ['red','orange','green','blue','purple','white','black'].filter(c => !cards[c] || cards[c] === 0);
            return {
                icon: '📊',
                text: `<strong>Getting close!</strong> You have ${uniqueColors}/7 unique colors. Missing: <strong>${missing.join(', ')}</strong>. ` +
                    `Keep placing tiles to collect those colors. Click <strong>"Skip Dedicate →"</strong> for now.`
            };
        }
        if (pairColors.length >= 2) {
            const pairNames = pairColors.map(([c, _]) => c).join(', ');
            return {
                icon: '📊',
                text: `<strong>Building up pairs!</strong> You have pairs in: <strong>${pairNames}</strong> (need 3 pairs total). ` +
                    `Keep collecting! Click <strong>"Skip Dedicate →"</strong> for now.`
            };
        }
        return {
            icon: '➡️',
            text: `You have ${totalCards} cards but can't dedicate yet. You need: <strong>4 of one color</strong>, or ` +
                `<strong>3 pairs</strong> (6 cards, 2 each of 3 colors), or <strong>all 7 colors</strong>. ` +
                `Click <strong>"Skip Dedicate →"</strong> and keep collecting!`
        };
    }

    function _getPlacementAdvice(cards, tiles, gs) {
        if (!tiles || tiles.length === 0) {
            return '<strong>No tiles in hand!</strong> This shouldn\'t happen — the game may be ending.';
        }
        // Figure out which color the player needs most
        const needColors = [];
        const uniqueColors = Object.entries(cards).filter(([_, c]) => c > 0).length;
        if (uniqueColors >= 5) {
            // Going for seven unique - need the missing colors
            const missing = ['red','orange','green','blue','purple','white','black'].filter(c => !cards[c] || cards[c] === 0);
            needColors.push(...missing);
        }
        const almostQuad = Object.entries(cards).find(([_, n]) => n >= 2);
        if (almostQuad) needColors.push(almostQuad[0]);

        let advice = '<strong>Place a tile!</strong> ';
        if (needColors.length > 0) {
            advice += `You're collecting <strong>${needColors.slice(0, 2).join(' and ')}</strong>. `;
        }
        advice += 'Tips: <strong>①</strong> Click a tile below to select it. ';
        advice += '<strong>②</strong> Click it again to rotate (match edge colors for bonus cards!). ';
        advice += '<strong>③</strong> Click a glowing square on the board to place it. ';
        advice += 'Remember: the color facing YOUR side gives YOU a card too!';

        return advice;
    }

    // ===== Live Game List =====

    async function refreshGameList() {
        try {
            const basePath = location.pathname.replace(/\/+$/, '');
            const resp = await fetch(`${basePath}/api/games`);
            const data = await resp.json();
            const games = data.games || [];
            const container = document.getElementById('games-list-inner');

            const joinable = games.filter(g => g.joinable);
            const inProgress = games.filter(g => g.phase === 'playing');

            if (joinable.length === 0 && inProgress.length === 0) {
                container.innerHTML = '<p class="no-games">No games right now. Create one or play vs AI!</p>';
                return;
            }

            let html = '';
            for (const g of joinable) {
                const spots = 4 - g.num_players;
                html += `<div class="game-row joinable">
                    <div class="game-info">
                        <span class="game-code-small">${g.game_id}</span>
                        <span class="game-players">${g.players.join(', ')}</span>
                        <span class="game-spots">${spots} spot${spots !== 1 ? 's' : ''} open</span>
                    </div>
                    <button class="btn btn-primary btn-sm" onclick="window._joinGame('${g.game_id}')">Join</button>
                </div>`;
            }
            for (const g of inProgress) {
                html += `<div class="game-row in-progress">
                    <div class="game-info">
                        <span class="game-code-small">${g.game_id}</span>
                        <span class="game-players">${g.players.join(', ')}</span>
                        <span class="game-spots">In progress</span>
                    </div>
                </div>`;
            }
            container.innerHTML = html;
        } catch (e) {
            // Silently fail — lobby will refresh again
        }
    }

    function startGamePoll() {
        refreshGameList();
        if (gamePollInterval) clearInterval(gamePollInterval);
        gamePollInterval = setInterval(refreshGameList, 3000);
    }

    function stopGamePoll() {
        if (gamePollInterval) { clearInterval(gamePollInterval); gamePollInterval = null; }
    }

    // Join from game list
    window._joinGame = (gameId) => {
        const name = nameInput.value.trim() || 'Player';
        connectAndDo(() => ws.joinGame(gameId));
    };

    // Leave game (waiting room)
    document.getElementById('btn-leave').addEventListener('click', () => {
        ws.off('connected');
        ws.disconnect();
        showScreen('lobby-screen');
    });

    // Start polling when on lobby screen
    startGamePoll();

    // Stop polling when leaving lobby
    const _origShowScreen = showScreen;
    // We need to hook into screen changes to manage polling
    // Poll starts when lobby is shown, stops otherwise

})();
