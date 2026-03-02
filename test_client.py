import socket
import argparse
import sys

def run_test_client(host, port):
    print(f"[*] Connecting to Home Medi-Bot at {host}:{port}")
    
    try:
        # Create socket
        client_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        client_socket.settimeout(30.0) 
        client_socket.connect((host, port))
        
        print("[*] Connected! You can now chat with the Medical Assistant.")
        print("[*] Type 'exit' to quit.")
        
        while True:
            query = input("\nYou: ").strip()
            if not query:
                continue
            
            if query.lower() in ["exit", "quit", "bye"]:
                client_socket.send(query.encode('utf-8'))
                break
                
            # Send query
            client_socket.send(query.encode('utf-8'))
            
            # Receive response
            print("[*] Waiting for Medi-Bot...")
            response = b""
            while True:
                chunk = client_socket.recv(4096)
                response += chunk
                if not chunk or len(chunk) < 4096:
                    break
            
            if response:
                print(f"\nMedi-Bot: {response.decode('utf-8')}")
            
    except ConnectionRefusedError:
        print(f"[!] Error: Could not connect to the server at {host}:{port}.")
    except socket.timeout:
        print("[!] Error: Connection timed out.")
    except KeyboardInterrupt:
        print("\n[*] Disconnecting...")
    except Exception as e:
        print(f"[!] An error occurred: {e}")
    finally:
        if 'client_socket' in locals():
            client_socket.close()
        print("[*] Client closed.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Home Medi-Bot Test Client")
    parser.add_argument("--host", default="127.0.0.1", help="Server IP address")
    parser.add_argument("--port", type=int, default=5005, help="Server port")
    
    args = parser.parse_args()
    run_test_client(args.host, args.port)
