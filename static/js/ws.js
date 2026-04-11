/**
 * WebSocket client for Lanterns.
 * Handles connection, reconnection, and message routing.
 */
class LanternsWS {
    constructor() {
        this.ws = null;
        this.playerId = null;
        this.playerName = null;
        this.handlers = {};
        this.reconnectAttempts = 0;
        this.maxReconnectAttempts = 5;
    }

    connect(playerName) {
        this.playerName = playerName;
        const proto = location.protocol === 'https:' ? 'wss:' : 'ws:';
        const url = `${proto}//${location.host}/ws?player_name=${encodeURIComponent(playerName)}`;

        this.ws = new WebSocket(url);

        this.ws.onopen = () => {
            console.log('Connected to server');
            this.reconnectAttempts = 0;
        };

        this.ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            const handler = this.handlers[data.type];
            if (handler) handler(data);
            // Also fire a generic handler
            if (this.handlers['*']) this.handlers['*'](data);
        };

        this.ws.onclose = () => {
            console.log('Disconnected');
            if (this.reconnectAttempts < this.maxReconnectAttempts) {
                this.reconnectAttempts++;
                setTimeout(() => this.connect(this.playerName), 1000 * this.reconnectAttempts);
            }
        };

        this.ws.onerror = (err) => {
            console.error('WebSocket error:', err);
        };
    }

    on(type, handler) {
        this.handlers[type] = handler;
    }

    off(type) {
        delete this.handlers[type];
    }

    disconnect() {
        this.reconnectAttempts = this.maxReconnectAttempts; // Prevent reconnection
        if (this.ws) {
            this.ws.close();
            this.ws = null;
        }
    }

    send(data) {
        if (this.ws && this.ws.readyState === WebSocket.OPEN) {
            this.ws.send(JSON.stringify(data));
        }
    }

    createGame() {
        this.send({ type: 'create_game' });
    }

    createVsAI(difficulty, numAI) {
        this.send({ type: 'create_vs_ai', difficulty: difficulty, num_ai: numAI });
    }

    joinGame(gameId) {
        this.send({ type: 'join_game', game_id: gameId });
    }

    startGame() {
        this.send({ type: 'start_game' });
    }

    skipExchange() {
        this.send({ type: 'skip_exchange' });
    }

    exchange(giveColor, takeColor) {
        this.send({ type: 'exchange', give_color: giveColor, take_color: takeColor });
    }

    skipDedicate() {
        this.send({ type: 'skip_dedicate' });
    }

    dedicate(dedicationType, colors) {
        this.send({ type: 'dedicate', dedication_type: dedicationType, colors: colors });
    }

    placeTile(tileId, row, col, rotation) {
        this.send({ type: 'place_tile', tile_id: tileId, row: row, col: col, rotation: rotation });
    }
}
