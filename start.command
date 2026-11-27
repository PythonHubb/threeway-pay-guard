#!/bin/bash
# macOS: double-click to start ThreeWay Pay Guard (Linux: run ./start.command)
cd "$(dirname "$0")" || exit 1
if [ ! -x .venv/bin/python ]; then
  echo "First start: preparing the app. This takes about 1 minute..."
  if ! python3 -m venv .venv || ! .venv/bin/python -m pip install -r requirements.txt; then
    echo "Setup failed. Install Python 3.10+ from https://www.python.org and check your internet."
    rm -rf .venv; read -r -p "Press Enter to close"; exit 1
  fi
fi
[ -f data/threeway.db ] || .venv/bin/python main.py init-db --seed
( sleep 3; (open http://127.0.0.1:5000 || xdg-open http://127.0.0.1:5000) >/dev/null 2>&1 ) &
echo "Keep this window open while you use the app. Press Ctrl+C to stop it."
.venv/bin/python run_web.py
