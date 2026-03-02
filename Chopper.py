import warnings
import ollama
import torch
from PIL import Image
import io
from transformers import LlavaNextForConditionalGeneration, LlavaNextProcessor

# ----------------- VISION MANAGER -----------------
class VisionManager:
    def __init__(self, model_path):
        self.model_path = model_path
        self.model = None
        self.processor = None
        self.device = "cuda" if torch.cuda.is_available() else "cpu"

    def load(self):
        if self.model is not None:
            return
        print(f"Loading Llava model from {self.model_path}...")
        self.processor = LlavaNextProcessor.from_pretrained(self.model_path)
        self.model = LlavaNextForConditionalGeneration.from_pretrained(
            self.model_path, 
            torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
            low_cpu_mem_usage=True
        ).to(self.device)
        print("Llava model loaded.")

    def analyze_image(self, image_bytes, prompt):
        self.load() # Lazy load
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        
        # Format prompt for Llava
        full_prompt = f"USER: <image>\n{prompt}\nASSISTANT:"
        
        inputs = self.processor(full_prompt, image, return_tensors="pt").to(self.device)
        output = self.model.generate(**inputs, max_new_tokens=100)
        description = self.processor.decode(output[0], skip_special_tokens=True)
        
        # Extract assistant response
        if "ASSISTANT:" in description:
            description = description.split("ASSISTANT:")[1].strip()
        
        return description


try:
    import config
except ImportError:
    # Fallback or alert if running as script without config in path
    import sys
    sys.path.append(".")
    import config

warnings.filterwarnings("ignore")


# ----------------- MODEL MANAGER -----------------
class ModelManager:
    def __init__(self, llama_model):
        self.llama_model = llama_model
        self.is_loaded = False

    def load(self):
        if self.is_loaded:
            return
        print(f"Warming up {self.llama_model} (Ollama)...")
        self._warmup_llama()
        self.is_loaded = True

    def _warmup_llama(self):
        try:
            ollama.chat(
                model=self.llama_model,
                messages=[{"role": "user", "content": "hi"}]
            )
        except Exception as e:
            print(f"[WARNING] Llama warmup failed: {e}")

# ----------------- MAIN CONTROLLER -----------------
class ChatAgent:
    def __init__(self, manager):
        self.manager = manager
        self.history = [] # Rolling conversation history
        
    def process_input(self, query):
        """
        Process a single query and return the response.
        """
        # Use medical prompt from config if available, otherwise default
        system_prompt = getattr(config, "SYSTEM_PROMPT", (
            "You are Chopper, a friendly and helpful assistant. "
            "Respond naturally like a human in a conversation. "
            "Keep your answers short and concise, providing just enough information for a clear understanding."
        ))
        
        # Add current query to history
        self.history.append({"role": "user", "content": query})
        
        # Trim history to maintain performance (limit from config)
        max_len = getattr(config, "MAX_HISTORY", 10)
        if len(self.history) > max_len:
            self.history = self.history[-max_len:]
            
        try:
            # Combine system prompt with recent history
            messages = [{"role": "system", "content": system_prompt}] + self.history
            
            response = ollama.chat(
                model=self.manager.llama_model,
                messages=messages
            )
            
            answer = response["message"]["content"]
            # Add AI response to history
            self.history.append({"role": "assistant", "content": answer})
            
            return answer
        except Exception as e:
            # Remove the failed query so it's not stuck in history
            if self.history: self.history.pop()
            return f"Error: {str(e)}"

    def run(self):
        """
        Main interactive loop.
        """
        print("\n=== Chopper Assistant ===")
        print("Type 'exit' to quit\n")

        try:
            while True:
                query = input("You: ").strip()
                if not query: continue

                if query.lower() in ["q", "quit", "exit"]:
                    print("Exiting...")
                    break
                
                response = self.process_input(query)
                print("AI:", response)
        
        except KeyboardInterrupt:
            print("\nInterrupted.")
        finally:
            self.cleanup()

    def cleanup(self):
        # Placeholder for any cleanup logic if needed in future
        pass


# ----------------- ENTRY POINT -----------------
if __name__ == "__main__":
    LLAMA_MODEL = config.LLAMA_MODEL_NAME

    print("Initializing System...")
    try:
        model_mgr = ModelManager(LLAMA_MODEL)
        model_mgr.load()
        
        app = ChatAgent(model_mgr)
        app.run()
        
    except Exception as e:
        print(f"CRITICAL ERROR: {e}")
