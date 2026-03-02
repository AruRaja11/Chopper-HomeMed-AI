#!/bin/bash
# Server Launcher for Chopper Terminal

# Activate virtual environment
source /home/arun-raja/Documents/VSC/.venv/bin/activate

echo "Starting Chopper Socket Server..."
python socket_server.py
