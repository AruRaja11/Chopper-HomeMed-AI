# Chopper Terminal assistant

A terminal-based socket application using the Llama model for intelligent text-based interactions.

## Features
- **Socket-based Architecture**: Runs as a server-client system over TCP.
- **Llama Integration**: Powered by Ollama's Llama model.
- **Terminal Only**: Lightweight and focused on terminal interaction.

## Installation

1. Install Ollama from [ollama.ai](https://ollama.ai).
2. Pull the model:
   ```bash
   ollama pull llama3.2:1b
   ```
3. Activate the virtual environment:
   ```bash
   source /home/arun-raja/Documents/VSC/.venv/bin/activate
   ```
4. Install requirements:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

### 1. Start the Server
Run the server launcher:
```bash
./run.sh
```

### 2. Start the Client
In another terminal window, run the client launcher:
```bash
./client.sh
```

## Project Structure
- `Chopper.py`: Core AI logic (text-only).
- `socket_server.py`: TCP server handling AI requests.
- `socket_client.py`: TCP client for user interaction.
- `config.py`: Configuration settings.
- `run.sh`: Server startup script.
- `client.sh`: Client startup script.