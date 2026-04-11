/**
 * SVG Board renderer for Lanterns.
 * Handles tile rendering, valid placement spots, and click interaction.
 */

const LANTERN_COLORS = {
    red: '#dc3545',
    orange: '#fd7e14',
    green: '#28a745',
    blue: '#007bff',
    purple: '#9b59b6',
    white: '#f0f0f0',
    black: '#2c2c2c',
};

const TILE_SIZE = 70;
const TILE_GAP = 2;

class BoardRenderer {
    constructor(svgId) {
        this.svg = document.getElementById(svgId);
        this.tilesGroup = document.getElementById('board-tiles');
        this.spotsGroup = document.getElementById('board-valid-spots');
        this.onSpotClick = null; // callback(row, col)
        this.panX = 0;
        this.panY = 0;
        this.zoom = 1;
        this._initPanZoom();
    }

    _initPanZoom() {
        let dragging = false;
        let startX, startY;

        this.svg.addEventListener('mousedown', (e) => {
            if (e.target.classList.contains('valid-spot')) return;
            dragging = true;
            startX = e.clientX - this.panX;
            startY = e.clientY - this.panY;
        });

        window.addEventListener('mousemove', (e) => {
            if (!dragging) return;
            this.panX = e.clientX - startX;
            this.panY = e.clientY - startY;
            this._updateTransform();
        });

        window.addEventListener('mouseup', () => { dragging = false; });

        this.svg.addEventListener('wheel', (e) => {
            e.preventDefault();
            const delta = e.deltaY > 0 ? 0.9 : 1.1;
            this.zoom = Math.max(0.3, Math.min(3, this.zoom * delta));
            this._updateTransform();
        });
    }

    _updateTransform() {
        const g = this.tilesGroup.parentElement || this.svg;
        // Apply transform to both groups via viewBox manipulation
        const cx = -400 / this.zoom - this.panX / this.zoom;
        const cy = -400 / this.zoom - this.panY / this.zoom;
        const size = 800 / this.zoom;
        this.svg.setAttribute('viewBox', `${cx} ${cy} ${size} ${size}`);
    }

    render(boardData, validPositions) {
        this.tilesGroup.innerHTML = '';
        this.spotsGroup.innerHTML = '';

        // Render placed tiles
        for (const key in boardData) {
            const tile = boardData[key];
            this._renderTile(tile);
        }

        // Render valid placement spots
        if (validPositions) {
            for (const [row, col] of validPositions) {
                this._renderValidSpot(row, col);
            }
        }
    }

    _renderTile(tile) {
        const x = tile.col * (TILE_SIZE + TILE_GAP);
        const y = tile.row * (TILE_SIZE + TILE_GAP);
        const g = document.createElementNS('http://www.w3.org/2000/svg', 'g');
        g.setAttribute('class', 'tile-group');
        g.setAttribute('transform', `translate(${x}, ${y})`);

        const S = TILE_SIZE;
        const E = Math.round(S * 0.17); // Edge strip width (~17%)
        const colors = tile.colors;

        // Tile background (dark lake)
        const bg = this._rect(0, 0, S, S, 'tile-bg');
        bg.setAttribute('rx', '3');
        g.appendChild(bg);

        // Lake center
        const center = this._rect(E, E, S - 2 * E, S - 2 * E);
        center.setAttribute('fill', '#1a3a5a');
        center.setAttribute('rx', '2');
        center.setAttribute('class', 'tile-lake');
        g.appendChild(center);

        // Water ripple hint
        const ripple = document.createElementNS('http://www.w3.org/2000/svg', 'ellipse');
        ripple.setAttribute('cx', S / 2);
        ripple.setAttribute('cy', S / 2);
        ripple.setAttribute('rx', S * 0.18);
        ripple.setAttribute('ry', S * 0.10);
        ripple.setAttribute('fill', 'none');
        ripple.setAttribute('stroke', 'rgba(255,255,255,0.08)');
        ripple.setAttribute('stroke-width', '1');
        g.appendChild(ripple);

        // Edge strips (colored borders along each side)
        // North strip
        g.appendChild(this._edgeStrip(E, 0, S - 2 * E, E, LANTERN_COLORS[colors.north]));
        // South strip
        g.appendChild(this._edgeStrip(E, S - E, S - 2 * E, E, LANTERN_COLORS[colors.south]));
        // West strip
        g.appendChild(this._edgeStrip(0, E, E, S - 2 * E, LANTERN_COLORS[colors.west]));
        // East strip
        g.appendChild(this._edgeStrip(S - E, E, E, S - 2 * E, LANTERN_COLORS[colors.east]));

        // Corner fills (blend the two adjacent edge colors)
        g.appendChild(this._cornerRect(0, 0, E, E, LANTERN_COLORS[colors.north], LANTERN_COLORS[colors.west]));
        g.appendChild(this._cornerRect(S - E, 0, E, E, LANTERN_COLORS[colors.north], LANTERN_COLORS[colors.east]));
        g.appendChild(this._cornerRect(0, S - E, E, E, LANTERN_COLORS[colors.south], LANTERN_COLORS[colors.west]));
        g.appendChild(this._cornerRect(S - E, S - E, E, E, LANTERN_COLORS[colors.south], LANTERN_COLORS[colors.east]));

        // Small lantern glow in center
        const glow = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
        glow.setAttribute('cx', S / 2);
        glow.setAttribute('cy', S / 2);
        glow.setAttribute('r', '4');
        glow.setAttribute('fill', 'rgba(255, 200, 80, 0.25)');
        g.appendChild(glow);

        // Platform marker
        if (tile.platform) {
            const marker = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
            marker.setAttribute('cx', S / 2);
            marker.setAttribute('cy', S / 2);
            marker.setAttribute('r', '7');
            marker.setAttribute('class', 'platform-marker');
            g.appendChild(marker);
        }

        // Outer border
        const border = this._rect(0, 0, S, S);
        border.setAttribute('rx', '3');
        border.setAttribute('fill', 'none');
        border.setAttribute('stroke', 'rgba(255,255,255,0.12)');
        border.setAttribute('stroke-width', '0.8');
        g.appendChild(border);

        this.tilesGroup.appendChild(g);
    }

    _renderValidSpot(row, col) {
        const x = col * (TILE_SIZE + TILE_GAP);
        const y = row * (TILE_SIZE + TILE_GAP);

        const rect = this._rect(x, y, TILE_SIZE, TILE_SIZE, 'valid-spot');
        rect.setAttribute('rx', '4');
        rect.dataset.row = row;
        rect.dataset.col = col;

        rect.addEventListener('click', () => {
            if (this.onSpotClick) {
                this.onSpotClick(row, col);
            }
        });

        this.spotsGroup.appendChild(rect);
    }

    _rect(x, y, w, h, className) {
        const rect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
        rect.setAttribute('x', x);
        rect.setAttribute('y', y);
        rect.setAttribute('width', w);
        rect.setAttribute('height', h);
        if (className) rect.setAttribute('class', className);
        return rect;
    }

    _edgeStrip(x, y, w, h, fill) {
        const rect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
        rect.setAttribute('x', x);
        rect.setAttribute('y', y);
        rect.setAttribute('width', w);
        rect.setAttribute('height', h);
        rect.setAttribute('fill', fill);
        rect.setAttribute('class', 'tile-edge');
        return rect;
    }

    _cornerRect(x, y, w, h, color1, color2) {
        // Corner gets a blend of the two adjacent edge colors (just use darker shade)
        const rect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
        rect.setAttribute('x', x);
        rect.setAttribute('y', y);
        rect.setAttribute('width', w);
        rect.setAttribute('height', h);
        rect.setAttribute('fill', color1);
        rect.setAttribute('opacity', '0.5');
        return rect;
    }

    _line(x1, y1, x2, y2, style) {
        const line = document.createElementNS('http://www.w3.org/2000/svg', 'line');
        line.setAttribute('x1', x1);
        line.setAttribute('y1', y1);
        line.setAttribute('x2', x2);
        line.setAttribute('y2', y2);
        line.setAttribute('style', style);
        return line;
    }

    /**
     * Render a mini-tile SVG for the player's hand.
     * Edge-strip style matching the board tiles.
     */
    static renderMiniTile(tile, size = 60) {
        const S = size;
        const E = Math.round(S * 0.17);
        const colors = {
            north: LANTERN_COLORS[tile.north],
            east: LANTERN_COLORS[tile.east],
            south: LANTERN_COLORS[tile.south],
            west: LANTERN_COLORS[tile.west],
        };

        let svg = `<svg viewBox="0 0 ${S} ${S}" xmlns="http://www.w3.org/2000/svg">`;
        // Background
        svg += `<rect width="${S}" height="${S}" fill="#0f1f35" rx="3"/>`;
        // Lake center
        svg += `<rect x="${E}" y="${E}" width="${S - 2 * E}" height="${S - 2 * E}" fill="#1a3a5a" rx="2"/>`;
        // Water ripple
        svg += `<ellipse cx="${S/2}" cy="${S/2}" rx="${S*0.16}" ry="${S*0.09}" fill="none" stroke="rgba(255,255,255,0.08)" stroke-width="0.8"/>`;

        // Edge strips
        svg += `<rect x="${E}" y="0" width="${S - 2*E}" height="${E}" fill="${colors.north}"/>`;   // North
        svg += `<rect x="${E}" y="${S-E}" width="${S - 2*E}" height="${E}" fill="${colors.south}"/>`; // South
        svg += `<rect x="0" y="${E}" width="${E}" height="${S - 2*E}" fill="${colors.west}"/>`;     // West
        svg += `<rect x="${S-E}" y="${E}" width="${E}" height="${S - 2*E}" fill="${colors.east}"/>`; // East

        // Corners
        svg += `<rect x="0" y="0" width="${E}" height="${E}" fill="${colors.north}" opacity="0.5"/>`;
        svg += `<rect x="${S-E}" y="0" width="${E}" height="${E}" fill="${colors.north}" opacity="0.5"/>`;
        svg += `<rect x="0" y="${S-E}" width="${E}" height="${E}" fill="${colors.south}" opacity="0.5"/>`;
        svg += `<rect x="${S-E}" y="${S-E}" width="${E}" height="${E}" fill="${colors.south}" opacity="0.5"/>`;

        // Lantern glow
        svg += `<circle cx="${S/2}" cy="${S/2}" r="3" fill="rgba(255, 200, 80, 0.25)"/>`;

        if (tile.platform) {
            svg += `<circle cx="${S/2}" cy="${S/2}" r="5" fill="gold" stroke="#b8860b" stroke-width="0.8"/>`;
        }

        svg += `<rect width="${S}" height="${S}" fill="none" stroke="rgba(255,255,255,0.12)" rx="3"/>`;
        svg += `</svg>`;
        return svg;
    }
}
