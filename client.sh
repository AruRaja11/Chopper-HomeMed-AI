#!/bin/bash
# Portable Client Launcher for Chopper Terminal

# Get the directory where the script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
VENV_PATH="$SCRIPT_DIR/.venv"

# Activate virtual environment if it exists
if [ -d "$VENV_PATH" ]; then
    source "$VENV_PATH/bin/activate"
else
    echo "[INFO] No local virtual environment found at $VENV_PATH. Using system Python."
fi

echo "Starting Chopper Socket Client..."
# Use python3 if available, otherwise fallback to python
if command -v python3 &> /dev/null; then
    python3 socket_client.py "$@"
else
    python socket_client.py "$@"
fi
