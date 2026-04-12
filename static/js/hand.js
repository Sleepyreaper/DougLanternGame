/**
 * Player hand renderer — tiles in hand and lantern card display.
 */
class HandRenderer {
    constructor() {
        this.selectedTileId = null;
        this.selectedTileRotation = 0;
        this.selectedCards = []; // For dedications — may contain same color multiple times
        this.onTileSelect = null; // callback(tileId, rotation)
        this.onCardSelectionChange = null; // callback() — called when card selection changes
    }

    renderMyCards(cardsEl, cards, favorTokens, totalVp, dedications) {
        cardsEl.innerHTML = '';

        // VP display
        const vpDisplay = document.createElement('div');
        vpDisplay.className = 'my-vp-display';
        vpDisplay.innerHTML = `<span class="my-vp-value">${totalVp || 0}</span> <span class="my-vp-label">VP</span>`;
        if (dedications && dedications.length > 0) {
            vpDisplay.title = `Dedications: ${dedications.join(', ')}`;
        }
        cardsEl.appendChild(vpDisplay);

        const colors = ['red', 'orange', 'green', 'blue', 'purple', 'white', 'black'];

        for (const color of colors) {
            const count = cards[color] || 0;
            if (count === 0) continue;

            const stack = document.createElement('div');
            stack.className = 'card-stack';

            // How many of this color are selected?
            const selCount = this.selectedCards.filter(c => c === color).length;

            const pip = document.createElement('div');
            pip.className = `card-pip bg-${color}`;
            if (selCount > 0) pip.classList.add('selected');
            pip.dataset.color = color;

            // Show selection count — e.g. "2/4" if 2 selected out of 4
            pip.textContent = selCount > 0 ? `${selCount}/${count}` : count;

            pip.addEventListener('click', () => this._cycleCardSelection(pip, color, count, cardsEl, cards, favorTokens, totalVp, dedications));
            stack.appendChild(pip);

            const label = document.createElement('div');
            label.className = 'card-label';
            label.textContent = color;
            stack.appendChild(label);

            cardsEl.appendChild(stack);
        }

        // Favor tokens
        if (favorTokens > 0) {
            const favor = document.createElement('div');
            favor.className = 'favor-display';
            favor.innerHTML = `<span class="favor-token"></span> ×${favorTokens}`;
            cardsEl.appendChild(favor);
        }

        // Show total selected
        if (this.selectedCards.length > 0) {
            const summary = document.createElement('div');
            summary.style.cssText = 'font-size: 0.7rem; color: var(--accent); margin-left: 8px; align-self: center;';
            summary.textContent = `${this.selectedCards.length} selected`;
            cardsEl.appendChild(summary);
        }
    }

    renderMyTiles(tilesEl, tiles) {
        tilesEl.innerHTML = '';

        if (!tiles) return;

        for (const tile of tiles) {
            const div = document.createElement('div');
            div.className = 'hand-tile';
            if (tile.id === this.selectedTileId) {
                div.classList.add('selected');
            }

            // Apply rotation to the tile display
            const rotated = this._rotateTile(tile, tile.id === this.selectedTileId ? this.selectedTileRotation : 0);
            div.innerHTML = BoardRenderer.renderMiniTile(rotated);

            div.addEventListener('click', () => {
                if (this.selectedTileId === tile.id) {
                    // Rotate on re-click
                    this.selectedTileRotation = (this.selectedTileRotation + 1) % 4;
                } else {
                    this.selectedTileId = tile.id;
                    this.selectedTileRotation = 0;
                }
                this.renderMyTiles(tilesEl, tiles);
                if (this.onTileSelect) {
                    this.onTileSelect(this.selectedTileId, this.selectedTileRotation);
                }
            });

            tilesEl.appendChild(div);
        }

        // Rotation hint
        if (this.selectedTileId !== null) {
            const hint = document.createElement('div');
            hint.style.cssText = 'font-size: 0.7rem; color: var(--text-secondary); margin-top: 4px;';
            hint.textContent = `↻ Click tile to rotate (${this.selectedTileRotation * 90}°)`;
            tilesEl.appendChild(hint);
        }
    }

    _rotateTile(tile, rotation) {
        const sides = ['north', 'east', 'south', 'west'];
        const result = { ...tile };
        for (let i = 0; i < 4; i++) {
            const originalIdx = ((i - rotation) % 4 + 4) % 4;
            result[sides[i]] = tile[sides[originalIdx]];
        }
        return result;
    }

    _cycleCardSelection(pip, color, maxCount, cardsEl, cards, favorTokens, totalVp, dedications) {
        // Cycle: 0 → 1 → 2 → ... → maxCount → 0
        const currentSel = this.selectedCards.filter(c => c === color).length;
        const nextSel = (currentSel + 1) > maxCount ? 0 : currentSel + 1;

        // Remove all of this color from selection
        this.selectedCards = this.selectedCards.filter(c => c !== color);
        // Add the new count
        for (let i = 0; i < nextSel; i++) {
            this.selectedCards.push(color);
        }

        // Re-render to update display
        this.renderMyCards(cardsEl, cards, favorTokens);

        // Notify parent to update action buttons
        if (this.onCardSelectionChange) this.onCardSelectionChange();
    }

    clearSelection() {
        this.selectedTileId = null;
        this.selectedTileRotation = 0;
        this.selectedCards = [];
        document.querySelectorAll('.card-pip.selected').forEach(el => el.classList.remove('selected'));
    }

    getSelectedCards() {
        return [...this.selectedCards];
    }
}
