import socket
import threading
import sys
import os
import time
import struct
import tempfile

# Ensure imports from current directory work
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

try:
    from Chopper import ModelManager, ChatAgent, VisionManager
    import config
    import whisper
    import assemblyai as aai
    from gtts import gTTS
    import pygame
    SPEECH_TOOLS_AVAILABLE = True
except ImportError as e:
    print(f"[WARNING] Some speech tools missing: {e}")
    SPEECH_TOOLS_AVAILABLE = False

# Server Configuration
HOST = "0.0.0.0" 
PORT = 5005       
BUFFER_SIZE = 4096

class ChopperSocketServer:
    def __init__(self, host=HOST, port=PORT):
        self.host = host
        self.port = port
        self.server_socket = None
        self.agent = None
        self.whisper_model = None
        self.vision_manager = None
        self.is_running = False
        if SPEECH_TOOLS_AVAILABLE:
            pygame.mixer.init()

    def initialize_assistant(self):
        print("[SERVER] Initializing Chopper Assistant models...")
        try:
            # Load Llama
            model_mgr = ModelManager(config.LLAMA_MODEL_NAME)
            model_mgr.load()
            self.agent = ChatAgent(model_mgr)
            
            # Load Whisper on Server
            if SPEECH_TOOLS_AVAILABLE:
                print(f"[SERVER] Loading Whisper ({config.WHISPER_MODEL_SIZE})...")
                download_root = getattr(config, "WHISPER_MODEL_PATH", None)
                self.whisper_model = whisper.load_model(config.WHISPER_MODEL_SIZE, download_root=download_root)
            
            # Initialize Vision Manager
            print(f"[SERVER] Pre-loading Vision Manager (Lazy load enabled)...")
            self.vision_manager = VisionManager(config.LLAVA_MODEL_PATH)
            
            print("[SERVER] Assistant ready.")
        except Exception as e:
            print(f"[CRITICAL] Initialization failed: {e}")
            sys.exit(1)

    def play_audio_locally(self, text):
        """Synthesize text to speech using AssemblyAI and play it on the server."""
        if not SPEECH_TOOLS_AVAILABLE: return
        
        print(f"[SERVER] Speaking (AssemblyAI): {text}")
        try:
            aai.settings.api_key = config.ASSEMBLYAI_API_KEY
            
            # Use AssemblyAI LeX for TTS
            with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
                temp_path = f.name
            
            # Note: AssemblyAI LeX might require a different approach if not directly via SDK tts
            # But the user specifically asked for AssemblyAI TTS.
            
            # Assuming standard SDK usage if available, else requests
            import requests
            
            url = "https://api.assemblyai.com/v2/tts"
            headers = {
                "authorization": config.ASSEMBLYAI_API_KEY,
                "content-type": "application/json"
            }
            data = {
                "text": text,
                "voice": "en_us_male_1" # Example voice
            }
            
            response = requests.post(url, json=data, headers=headers)
            if response.status_code == 200:
                with open(temp_path, "wb") as f:
                    f.write(response.content)
                
                pygame.mixer.music.load(temp_path)
                pygame.mixer.music.play()
                while pygame.mixer.music.get_busy():
                    time.sleep(0.1)
            else:
                print(f"[ERROR] AssemblyAI TTS failed: {response.status_code} {response.text}")
                # Fallback to gTTS
                tts = gTTS(text=text, lang='en')
                tts.save(temp_path)
                pygame.mixer.music.load(temp_path)
                pygame.mixer.music.play()
                while pygame.mixer.music.get_busy():
                    time.sleep(0.1)

        except Exception as e:
            print(f"[ERROR] Failed to play audio: {e}")
        finally:
            if 'temp_path' in locals() and os.path.exists(temp_path):
                os.remove(temp_path)

    def handle_client(self, client_socket, address):
        print(f"[SERVER] New connection from {address}")
        try:
            while True:
                # Read 4-byte header
                header_data = client_socket.recv(4)
                if not header_data:
                    break
                
                try:
                    header = header_data.decode('utf-8')
                except UnicodeDecodeError:
                    # Fallback for raw data or old protocol
                    header = "TEXT"
                    payload = header_data # Keep the data
                
                # Check if it was a valid header, otherwise it's length
                if header not in ["AUDI", "TEXT", "IMAG"]:
                    # Assume old protocol: data is just there
                    query = header_data.decode('utf-8').strip()
                else:
                    # Read 4-byte length
                    len_data = client_socket.recv(4)
                    if not len_data: break
                    length = struct.unpack('!I', len_data)[0]
                    
                    # Read the actual payload
                    payload = b""
                    while len(payload) < length:
                        chunk = client_socket.recv(min(length - len(payload), BUFFER_SIZE))
                        if not chunk: break
                        payload += chunk
                    
                    if header == "AUDI":
                        print(f"[SERVER] Received audio ({length} bytes) from {address}")
                        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                            f.write(payload)
                            temp_audio = f.name
                        try:
                            result = self.whisper_model.transcribe(temp_audio)
                            query = result["text"].strip()
                            print(f"[SERVER] Whisper Transcribed: {query}")
                        finally:
                            os.remove(temp_audio)
                    elif header == "IMAG":
                        # IMAG protocol: [Header: b"IMAG"][Total Length][Text Length][Text][Image Bytes]
                        # We already have total length and payload
                        try:
                            text_len = struct.unpack('!I', payload[:4])[0]
                            query = payload[4:4+text_len].decode('utf-8')
                            image_bytes = payload[4+text_len:]
                            
                            print(f"[SERVER] Received image task from {address}: {query} ({len(image_bytes)} bytes)")
                            
                            # Process with Llava
                            response_text = self.vision_manager.analyze_image(image_bytes, query)
                            print(f"[SERVER] Vision analysis complete.")
                            
                            self.play_audio_locally(response_text)
                            
                            resp_bytes = response_text.encode('utf-8')
                            client_socket.send(struct.pack('!4sI', b"TEXT", len(resp_bytes)) + resp_bytes)
                        except Exception as vision_err:
                            print(f"[ERROR] Vision processing failed: {vision_err}")
                            resp_text = f"I encountered an error while trying to look at that: {str(vision_err)}"
                            resp_bytes = resp_text.encode('utf-8')
                            client_socket.send(struct.pack('!4sI', b"TEXT", len(resp_bytes)) + resp_bytes)
                        continue # Skip standard processing
                    else:
                        query = payload.decode('utf-8').strip()
                        print(f"[SERVER] Received text from {address}: {query}")

                if not query:
                    continue
                
                if query.lower() in ["exit", "quit", "bye"]:
                    client_socket.send(struct.pack('!4sI', b"TEXT", 8) + b"Goodbye!")
                    break

                # Process query
                response_text = self.agent.process_input(query)
                
                # Play audio LOCALLY on the server
                threading.Thread(target=self.play_audio_locally, args=(response_text,), daemon=True).start()
                
                # Send ONLY text back to the client
                resp_bytes = response_text.encode('utf-8')
                client_socket.send(struct.pack('!4sI', b"TEXT", len(resp_bytes)) + resp_bytes)
        
        except Exception as e:
            print(f"[SERVER] Error handling client {address}: {e}")
        finally:
            client_socket.close()
            print(f"[SERVER] Connection closed for {address}")

    def start(self):
        self.initialize_assistant()
        
        self.server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        
        try:
            self.server_socket.bind((self.host, self.port))
            self.server_socket.listen(5)
            self.is_running = True
            print(f"[SERVER] Chopper Socket Server listening on {self.host}:{self.port}")
            
            # Get local IP for convenience
            hostname = socket.gethostname()
            local_ip = socket.gethostbyname(hostname)
            print(f"[TIP] Other devices can connect to: {local_ip}:{self.port}")
            
            while self.is_running:
                client_socket, address = self.server_socket.accept()
                client_thread = threading.Thread(
                    target=self.handle_client, 
                    args=(client_socket, address),
                    daemon=True
                )
                client_thread.start()
        
        except KeyboardInterrupt:
            print("\n[SERVER] Shutting down...")
        except Exception as e:
            print(f"[SERVER] Server error: {e}")
        finally:
            self.cleanup()

    def cleanup(self):
        self.is_running = False
        if self.server_socket:
            self.server_socket.close()
        if self.agent:
            self.agent.cleanup()
        print("[SERVER] Cleanup complete.")

if __name__ == "__main__":
    server = ChopperSocketServer()
    server.start()
