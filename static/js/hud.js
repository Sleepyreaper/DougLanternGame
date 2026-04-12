/**
 * HUD renderer — turn indicator, supply display, dedication stacks, opponents.
 */
class HUD {
    renderTurnIndicator(el, currentPlayerId, turnPhase, myId, players) {
        const current = players.find(p => p.id === currentPlayerId);
        const isMyTurn = currentPlayerId === myId;
        const name = isMyTurn ? 'Your' : `${current?.name || '?'}'s`;
        const phaseLabel = {
            'exchange': 'Exchange',
            'dedicate': 'Dedicate',
            'place_tile': 'Place Tile',
            'final': 'Final Actions',
        }[turnPhase] || turnPhase;

        el.innerHTML = `<span class="${isMyTurn ? 'active-turn' : ''}">${name} turn</span> · ${phaseLabel}`;
    }

    renderSupply(el, supply) {
        el.innerHTML = '';
        const colors = ['red', 'orange', 'green', 'blue', 'purple', 'white', 'black'];
        for (const color of colors) {
            const count = supply[color] || 0;
            const pip = document.createElement('div');
            pip.className = `supply-pip bg-${color}`;
            pip.textContent = count;
            pip.title = `${color}: ${count} remaining`;
            el.appendChild(pip);
        }
    }

    renderDedications(el, dedications) {
        el.innerHTML = '';

        const stacks = [
            { key: 'four_of_a_kind', label: '4×', values: dedications.four_of_a_kind },
            { key: 'three_pairs', label: '3pr', values: dedications.three_pairs },
            { key: 'seven_unique', label: '7u', values: dedications.seven_unique },
        ];

        for (const stack of stacks) {
            const div = document.createElement('div');
            div.className = 'ded-stack';
            const topVal = stack.values.length > 0 ? stack.values[0] : '—';
            div.innerHTML = `${stack.label}: <span class="ded-value">${topVal}</span> (${stack.values.length})`;
            div.title = `${stack.label} stack: ${stack.values.join(', ') || 'empty'}`;
            el.appendChild(div);
        }

        // Generic
        const gen = document.createElement('div');
        gen.className = 'ded-stack';
        gen.innerHTML = `Gen: <span class="ded-value">4</span> (${dedications.generic_remaining})`;
        el.appendChild(gen);
    }

    renderOpponents(el, players, myId, currentPlayerId) {
        el.innerHTML = '';

        for (const p of players) {
            if (p.id === myId) continue;

            const card = document.createElement('div');
            card.className = 'opponent-card';
            if (p.id === currentPlayerId) card.classList.add('active-player');

            let cardsHtml = '';
            const colors = ['red', 'orange', 'green', 'blue', 'purple', 'white', 'black'];
            for (const color of colors) {
                const count = p.hand.cards[color] || 0;
                for (let i = 0; i < count; i++) {
                    cardsHtml += `<div class="mini-card bg-${color}"></div>`;
                }
            }

            card.innerHTML = `
                <div class="opponent-name">${p.name} ${!p.connected ? '⚡' : ''}</div>
                <div class="opponent-cards">${cardsHtml}</div>
                <div class="opponent-vp">${p.hand.total_vp} VP · ${p.tile_count} tiles · ${p.hand.favor_tokens} favors</div>
            `;
            el.appendChild(card);
        }
    }

    renderActionButtons(el, turnPhase, isMyTurn, myHand, selectedCards) {
        el.innerHTML = '';

        if (!isMyTurn) {
            el.innerHTML = '<span style="color: var(--text-secondary); font-size: 0.85rem;">Waiting for opponent...</span>';
            return;
        }

        if (turnPhase === 'exchange') {
            const skipBtn = document.createElement('button');
            skipBtn.className = 'btn-action';
            skipBtn.textContent = 'Skip Exchange →';
            skipBtn.id = 'btn-skip-exchange';
            el.appendChild(skipBtn);

            if (myHand.favor_tokens >= 2) {
                const exchBtn = document.createElement('button');
                exchBtn.className = 'btn-action primary';
                exchBtn.textContent = 'Exchange (2 favors)';
                exchBtn.id = 'btn-do-exchange';
                el.appendChild(exchBtn);
            }
        }

        if (turnPhase === 'dedicate') {
            const skipBtn = document.createElement('button');
            skipBtn.className = 'btn-action';
            skipBtn.textContent = 'Skip Dedicate →';
            skipBtn.id = 'btn-skip-dedicate';
            el.appendChild(skipBtn);

            const dedBtn = document.createElement('button');
            dedBtn.className = 'btn-action primary';
            dedBtn.textContent = 'Dedicate Selected';
            dedBtn.id = 'btn-do-dedicate';
            dedBtn.disabled = selectedCards.length === 0;
            el.appendChild(dedBtn);
        }

        if (turnPhase === 'place_tile') {
            const info = document.createElement('span');
            info.style.cssText = 'color: var(--accent); font-size: 0.85rem;';
            info.textContent = '← Select a tile, then click a highlighted spot on the board';
            el.appendChild(info);
        }

        if (turnPhase === 'final') {
            if (myHand.favor_tokens >= 2) {
                const exchBtn = document.createElement('button');
                exchBtn.className = 'btn-action';
                exchBtn.textContent = 'Exchange (2 favors)';
                exchBtn.id = 'btn-do-exchange';
                el.appendChild(exchBtn);
            }

            const dedBtn = document.createElement('button');
            dedBtn.className = 'btn-action primary';
            dedBtn.textContent = 'Dedicate Selected';
            dedBtn.id = 'btn-do-dedicate';
            dedBtn.disabled = selectedCards.length === 0;
            el.appendChild(dedBtn);

            const skipBtn = document.createElement('button');
            skipBtn.className = 'btn-action';
            skipBtn.textContent = 'End Turn';
            skipBtn.id = 'btn-skip-dedicate';
            el.appendChild(skipBtn);
        }
    }

    addLogEntry(el, text) {
        const entry = document.createElement('div');
        entry.className = 'log-entry';
        entry.textContent = text;
        el.prepend(entry);

        // Keep only last 30 entries
        while (el.children.length > 30) {
            el.removeChild(el.lastChild);
        }
    }
}
