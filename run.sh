#!/bin/bash
# Start the Lanterns game server
cd "$(dirname "$0")"
source .venv/bin/activate
uvicorn server.app:app --host 0.0.0.0 --port 8888 --reload
