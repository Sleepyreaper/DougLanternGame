/**
 * Player hand renderer — tiles in hand and lantern card display.
 */
class HandRenderer {
    constructor() {
        this.selectedTileId = null;
        this.selectedTileRotation = 0;
        this.selectedCards = []; // For dedications
        this.onTileSelect = null; // callback(tileId, rotation)
    }

    renderMyCards(cardsEl, cards, favorTokens) {
        cardsEl.innerHTML = '';

        const colors = ['red', 'orange', 'green', 'blue', 'purple', 'white', 'black'];

        for (const color of colors) {
            const count = cards[color] || 0;
            if (count === 0) continue;

            const stack = document.createElement('div');
            stack.className = 'card-stack';

            const pip = document.createElement('div');
            pip.className = `card-pip bg-${color}`;
            pip.textContent = count;
            pip.dataset.color = color;
            pip.addEventListener('click', () => this._toggleCardSelection(pip, color));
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

    _toggleCardSelection(pip, color) {
        pip.classList.toggle('selected');
        if (pip.classList.contains('selected')) {
            this.selectedCards.push(color);
        } else {
            const idx = this.selectedCards.indexOf(color);
            if (idx >= 0) this.selectedCards.splice(idx, 1);
        }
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
