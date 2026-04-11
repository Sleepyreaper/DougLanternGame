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

        const half = TILE_SIZE / 2;
        const colors = tile.colors;

        // Background
        const bg = this._rect(0, 0, TILE_SIZE, TILE_SIZE, 'tile-bg');
        bg.setAttribute('rx', '4');
        g.appendChild(bg);

        // Four triangular quadrants
        // North triangle
        g.appendChild(this._triangle(
            [[half, half], [0, 0], [TILE_SIZE, 0]],
            LANTERN_COLORS[colors.north]
        ));
        // East triangle
        g.appendChild(this._triangle(
            [[half, half], [TILE_SIZE, 0], [TILE_SIZE, TILE_SIZE]],
            LANTERN_COLORS[colors.east]
        ));
        // South triangle
        g.appendChild(this._triangle(
            [[half, half], [TILE_SIZE, TILE_SIZE], [0, TILE_SIZE]],
            LANTERN_COLORS[colors.south]
        ));
        // West triangle
        g.appendChild(this._triangle(
            [[half, half], [0, TILE_SIZE], [0, 0]],
            LANTERN_COLORS[colors.west]
        ));

        // Thin borders between quadrants
        const lineStyle = 'stroke: rgba(0,0,0,0.3); stroke-width: 1';
        g.appendChild(this._line(half, half, half, 0, lineStyle));
        g.appendChild(this._line(half, half, TILE_SIZE, half, lineStyle));
        g.appendChild(this._line(half, half, half, TILE_SIZE, lineStyle));
        g.appendChild(this._line(half, half, 0, half, lineStyle));

        // Platform marker
        if (tile.platform) {
            const marker = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
            marker.setAttribute('cx', half);
            marker.setAttribute('cy', half);
            marker.setAttribute('r', '8');
            marker.setAttribute('class', 'platform-marker');
            g.appendChild(marker);
        }

        // Outer border
        const border = this._rect(0, 0, TILE_SIZE, TILE_SIZE);
        border.setAttribute('rx', '4');
        border.setAttribute('fill', 'none');
        border.setAttribute('stroke', 'rgba(255,255,255,0.15)');
        border.setAttribute('stroke-width', '1');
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

    _triangle(points, fill) {
        const poly = document.createElementNS('http://www.w3.org/2000/svg', 'polygon');
        poly.setAttribute('points', points.map(p => p.join(',')).join(' '));
        poly.setAttribute('fill', fill);
        poly.setAttribute('class', 'tile-quadrant');
        return poly;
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
     */
    static renderMiniTile(tile, size = 60) {
        const half = size / 2;
        const colors = {
            north: LANTERN_COLORS[tile.north],
            east: LANTERN_COLORS[tile.east],
            south: LANTERN_COLORS[tile.south],
            west: LANTERN_COLORS[tile.west],
        };

        let svg = `<svg viewBox="0 0 ${size} ${size}" xmlns="http://www.w3.org/2000/svg">`;
        svg += `<rect width="${size}" height="${size}" fill="#1a2840" rx="4"/>`;

        // North
        svg += `<polygon points="${half},${half} 0,0 ${size},0" fill="${colors.north}" opacity="0.85"/>`;
        // East
        svg += `<polygon points="${half},${half} ${size},0 ${size},${size}" fill="${colors.east}" opacity="0.85"/>`;
        // South
        svg += `<polygon points="${half},${half} ${size},${size} 0,${size}" fill="${colors.south}" opacity="0.85"/>`;
        // West
        svg += `<polygon points="${half},${half} 0,${size} 0,0" fill="${colors.west}" opacity="0.85"/>`;

        // Divider lines
        const ls = 'stroke:rgba(0,0,0,0.3);stroke-width:1';
        svg += `<line x1="${half}" y1="${half}" x2="${half}" y2="0" style="${ls}"/>`;
        svg += `<line x1="${half}" y1="${half}" x2="${size}" y2="${half}" style="${ls}"/>`;
        svg += `<line x1="${half}" y1="${half}" x2="${half}" y2="${size}" style="${ls}"/>`;
        svg += `<line x1="${half}" y1="${half}" x2="0" y2="${half}" style="${ls}"/>`;

        if (tile.platform) {
            svg += `<circle cx="${half}" cy="${half}" r="6" fill="gold" stroke="#b8860b" stroke-width="1"/>`;
        }

        svg += `<rect width="${size}" height="${size}" fill="none" stroke="rgba(255,255,255,0.15)" rx="4"/>`;
        svg += `</svg>`;
        return svg;
    }
}
