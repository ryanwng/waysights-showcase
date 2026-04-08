import requests
import sys

API_URL = "http://localhost:8000/chat"

def main():
    print("\n--- Waysights Chatbot Client ---")
    user_name = input("Please enter your name to access your trip data (or press Enter to skip): ").strip()
    tag_input = input("Please enter a data tag to load (e.g. 'default', or press Enter to use default): ").strip()
    tag = tag_input if tag_input else "default"
    
    print("\n--- Waysights Chatbot Assistant Active (via API) ---")
    print("Type 'quit' or 'exit' to stop.")
    
    while True:
        try:
            user_input = input("You: ").strip()
            if user_input.lower() in ["quit", "exit"]: 
                break
            if not user_input: 
                continue
            
            payload = {
                "user_name": user_name,
                "message": user_input,
                "tag": tag
            }
            
            # Send the message to the FastAPI backend running in main.py
            response = requests.post(API_URL, json=payload)
            
            if response.status_code == 200:
                answer = response.json().get("answer", "[No answer received]")
                print(f"\nBot: {answer}\n")
            else:
                print(f"\n[API Error {response.status_code}]: {response.text}\n")
                
        except requests.exceptions.ConnectionError:
            print(f"\n[Connection Error] Could not connect to {API_URL}.")
            print("Make sure your API server is running in another terminal window (python3 main.py)\n")
            break
        except KeyboardInterrupt:
            print("\nExiting...")
            break

if __name__ == "__main__":
    main()
