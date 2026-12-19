#!/bin/bash
cd "$(dirname "$0")/backend"
export NEXUS_DATA_DIR="${NEXUS_DATA_DIR:-$HOME/.nexus-island-ai}"
python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8765
