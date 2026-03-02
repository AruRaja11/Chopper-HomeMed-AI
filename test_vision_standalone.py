import os
import sys

print("--- STANDALONE VISION TEST STARTING ---", flush=True)

import torch
from PIL import Image
import io

# Ensure imports from current directory work
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from Chopper import VisionManager
import config

def test_llava_loading():
    print("--- Testing Llava Model Loading ---", flush=True)
    model_path = config.LLAVA_MODEL_PATH
    print(f"Model path: {model_path}", flush=True)
    
    if not os.path.exists(model_path):
        print(f"[ERROR] Model path does not exist: {model_path}", flush=True)
        return False
        
    try:
        vm = VisionManager(model_path)
        print("Initializing VisionManager...", flush=True)
        vm.load()
        print("[SUCCESS] Llava model loaded successfully.", flush=True)
        return vm
    except Exception as e:
        print(f"[ERROR] Failed to load Llava model: {e}", flush=True)
        import traceback
        traceback.print_exc()
        return None

def test_image_analysis(vm):
    if not vm:
        return
        
    print("\n--- Testing Image Analysis ---", flush=True)
    # Create a dummy image (a 100x100 red square)
    img = Image.new('RGB', (100, 100), color = 'red')
    img_byte_arr = io.BytesIO()
    img.save(img_byte_arr, format='JPEG')
    img_bytes = img_byte_arr.getvalue()
    
    prompt = "What color is this image?"
    print(f"Prompt: {prompt}", flush=True)
    
    try:
        response = vm.analyze_image(img_bytes, prompt)
        print(f"AI Response: {response}", flush=True)
        if "red" in response.lower():
            print("[SUCCESS] Image analysis works!", flush=True)
        else:
            print("[WARNING] Image analysis returned unexpected result.", flush=True)
    except Exception as e:
        print(f"[ERROR] Image analysis failed: {e}", flush=True)
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    vm = test_llava_loading()
    if vm:
        test_image_analysis(vm)
