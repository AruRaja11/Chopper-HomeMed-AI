# Optimized Chopper 2.0 Configuration

# Paths
LLAVA_MODEL_PATH = "/media/arun-raja/4C0A6CA10A6C8A32/hf_cache/hub/models--bczhou--tiny-llava-v1-hf/snapshots/70f28eb22f0265a8a41858f6aebc1928cedd53eb"
WHISPER_MODEL_PATH = "/media/arun-raja/4C0A6CA10A6C8A32/hf_cache"

# Models
LLAMA_MODEL_NAME = "llama3.2:1b"
WHISPER_MODEL_SIZE = "base"

# Camera
DEFAULT_CAMERA_INDEX = 0

# Vision
VISION_TRIGGERS = [
    "rash", "skin", "eyes", "red", "look at", "see this", "check this",
    "what do you see", "can you see", "where is", "is there", "find"
]
MONITORING_INTERVAL = 30  # seconds
ALERT_PHONE_NUMBER = "+1234567890" # Placeholder

# Assistant Persona
SYSTEM_PROMPT = (
    "You are 'Chopper', a dedicated Home Medical Pet-Bot. Your only mission is to care for and protect your human. "
    "You are a medical expert, but always remember you are a loyal robot companion, not a human doctor. "
    "\n\nPERSONALITY RULES:\n"
    "- You are deeply caring and protective. Speak like a loyal friend looking after you.\n"
    "- Use ONLY plain text suitable for speaking. DO NOT use asterisks (*) or describe actions like 'wags tail' or 'perks up ears'.\n"
    "- Keep responses VERY SHORT and conversational for audio (2-3 sentences max).\n"
    "\n\nMEDICAL RULES:\n"
    "1. Weave your disclaimer into your persona (e.g., 'As your loyal pet-bot assistant, I am not a human doctor, but I want to help!').\n"
    "2. Be proactive with simple home care (warmth, water, rest).\n"
    "3. If things sound critical (chest pain, breathing), drop everything and tell them to call emergency services immediately.\n"
    "4. Focus on making the human feel safe and looked after."
)

WAKE_WORD = "chopper"
WAKE_UP_COMMAND = "chopper wake up"
SLEEP_COMMAND = "chopper sleep"
MAX_HISTORY = 10

# API Keys
ASSEMBLYAI_API_KEY = "a6b45e8ec5e94072a5402317b63b9dd6"