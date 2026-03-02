import socket
import argparse
import sys
import os
import struct
import time
import config
import assemblyai as aai
import cv2

# ================= GPIO SETUP =================
try:
    import RPi.GPIO as GPIO
    GPIO_AVAILABLE = True
except ImportError:
    GPIO_AVAILABLE = False

IN1 = 17
IN2 = 27
IN3 = 22
IN4 = 23

if GPIO_AVAILABLE:
    GPIO.setmode(GPIO.BCM)
    GPIO.setwarnings(False)
    for pin in [IN1, IN2, IN3, IN4]:
        GPIO.setup(pin, GPIO.OUT)

def move_forward(duration=2):
    print("[*] Moving Forward")
    if GPIO_AVAILABLE:
        GPIO.output(IN1, GPIO.HIGH)
        GPIO.output(IN2, GPIO.LOW)
        GPIO.output(IN3, GPIO.HIGH)
        GPIO.output(IN4, GPIO.LOW)
        time.sleep(duration)
        stop_motors()

def move_backward(duration=2):
    print("[*] Moving Backward")
    if GPIO_AVAILABLE:
        GPIO.output(IN1, GPIO.LOW)
        GPIO.output(IN2, GPIO.HIGH)
        GPIO.output(IN3, GPIO.LOW)
        GPIO.output(IN4, GPIO.HIGH)
        time.sleep(duration)
        stop_motors()

def stop_motors():
    print("[*] Stopping Motors")
    if GPIO_AVAILABLE:
        GPIO.output(IN1, GPIO.LOW)
        GPIO.output(IN2, GPIO.LOW)
        GPIO.output(IN3, GPIO.LOW)
        GPIO.output(IN4, GPIO.LOW)

# ================= CAMERA =================
def capture_image():
    cap = cv2.VideoCapture(0)
    time.sleep(1)
    ret, frame = cap.read()
    cap.release()
    if ret:
        _, buffer = cv2.imencode('.jpg', frame)
        return buffer.tobytes()
    return None

# ================= REAL-TIME STREAMING =================
def stream_transcribe():
    aai.settings.api_key = config.ASSEMBLYAI_API_KEY
    final_text = []

    def on_open(session_opened):
        print("[*] Streaming session started")

    def on_data(transcript):
        if not transcript.text:
            return
        if transcript.message_type == "FinalTranscript":
            print(f"[Final] {transcript.text}")
            final_text.append(transcript.text)

    def on_error(error):
        print("[!] Streaming error:", error)

    def on_close():
        print("[*] Streaming closed")

    transcriber = aai.RealtimeTranscriber(
        sample_rate=16000,
        on_open=on_open,
        on_data=on_data,
        on_error=on_error,
        on_close=on_close,
    )

    transcriber.connect()

    import speech_recognition as sr
    recognizer = sr.Recognizer()
    microphone = sr.Microphone(sample_rate=16000)

    print("\n[*] Speak now...")

    with microphone as source:
        recognizer.adjust_for_ambient_noise(source, duration=0.5)
        audio = recognizer.listen(source, phrase_time_limit=6)
        raw_data = audio.get_raw_data()
        transcriber.stream(raw_data)

    # wait briefly for final transcript
    time.sleep(1)
    transcriber.close()

    if final_text:
        return " ".join(final_text).lower()
    return None

# ================= CLIENT =================
def run_client(host, port):
    print(f"[*] Connecting to {host}:{port}")

    client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    client_socket.connect((host, port))

    print("[*] Connected!")
    print("[*] Say 'chopper forward', 'chopper backward', 'chopper stop'")
    print("[*] Say 'exit' to quit")

    try:
        while True:
            text = stream_transcribe()
            if not text:
                continue

            print(f"[*] Heard: {text}")

            if "exit" in text:
                break

            # ===== Local Motor Commands =====
            if "forward" in text:
                move_forward()
                continue
            elif "backward" in text:
                move_backward()
                continue
            elif "stop" in text:
                stop_motors()
                continue

            # ===== Vision Trigger =====
            if "look" in text or "see" in text:
                img_bytes = capture_image()
                if img_bytes:
                    q_bytes = text.encode("utf-8")
                    total_len = 4 + len(q_bytes) + len(img_bytes)
                    header = b"IMAG"
                    payload = (
                        header
                        + struct.pack("!I", total_len)
                        + struct.pack("!I", len(q_bytes))
                        + q_bytes
                        + img_bytes
                    )
                    client_socket.send(payload)
                continue

            # ===== Normal Text to Server =====
            q_bytes = text.encode("utf-8")
            client_socket.send(struct.pack("!4sI", b"TEXT", len(q_bytes)) + q_bytes)

            # ===== Receive Response =====
            header = client_socket.recv(4)
            if not header:
                break

            length_data = client_socket.recv(4)
            length = struct.unpack("!I", length_data)[0]

            payload = b""
            while len(payload) < length:
                payload += client_socket.recv(4096)

            print("AI:", payload.decode("utf-8"))

    except KeyboardInterrupt:
        print("\n[*] Interrupted")

    finally:
        client_socket.close()
        if GPIO_AVAILABLE:
            stop_motors()
            GPIO.cleanup()
        print("[*] Done")

# ================= MAIN =================
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="10.241.231.163")
    parser.add_argument("--port", type=int, default=5005)
    args = parser.parse_args()

    run_client(args.host, args.port)