import os
import csv
import logging
from pathlib import Path
import chromadb
from google import genai
from google.genai import types
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
import functools
from typing import List, Optional

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

app = FastAPI(title="Waysights Chatbot API")

SYS_INSTRUCT = (
    "You are an AI tech support bot for customers at Waysights. "
    "Tone: Helpful, concise, and friendly. "
    "Constraints: "
    "1. BE EXTREMELY CONCISE. Your maximum length is 3-5 short sentences. "
    "2. Directly answer exactly what the user asked with no extra fluff. "
    "3. Optionally end your short answer with a brief, friendly follow-up question. "
    "4. Only respond using the provided Waysights knowledge base context and the user's personal trip data. "
    "5. If the user asks to see what a specific trip looks like on a map, cheerfully confirm and you MUST append EXACTLY [MAP_ROUTE: exact_route_name] to the very end of your response to trigger the visualizer. "
    "6. If the query is off-topic and not about their trips/knowledge base, you must reply with exactly: UNSUPPORTED_QUERY. "
    "7. Never make up information outside of Waysights's scope."
)

class ChatRequest(BaseModel):
    user_name: str
    message: str
    tag: str = "trip"  # Default tag

class RouteData(BaseModel):
    name: str
    start: str
    end: str

class ChatResponse(BaseModel):
    answer: str
    routes: Optional[List[RouteData]] = None

class WaysightsAssistant:
    def __init__(self, db_path: str = "./chroma_db", collection_name: str = "waysights_faq", data_dir: str = "./data"):
        self.client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        
        self.model_id = "gemini-3-flash-preview" 
        self.embed_model = "gemini-embedding-001"
        self.data_dir = Path(data_dir)
        
        self.consecutive_failures = {}
        self.user_histories = {}
        self._csv_data_cache = {}
        
        self.config = types.GenerateContentConfig(system_instruction=SYS_INSTRUCT)

        try:
            self.chroma_client = chromadb.PersistentClient(path=db_path)
            self.collection = self.chroma_client.get_collection(name=collection_name)
            self.rag_enabled = True
            logging.info(f"RAG Active: Connected to {collection_name}")
        except Exception as e:
            self.rag_enabled = False
            logging.warning(f"RAG Offline: {e}. Falling back to standard LLM.")

    def load_csv_data(self, tag: str) -> None:
        """Dynamically loads a CSV file based on the provided tag format e.g. tag='trip' -> data/trip.csv"""
        csv_file = self.data_dir / f"{tag}.csv"
        
        if not csv_file.exists():
            logging.warning(f"CSV file for tag '{tag}' not found at {csv_file}")
            self._csv_data_cache[tag] = []
            return

        try:
            with open(csv_file, mode='r', encoding='utf-8') as f:
                self._csv_data_cache[tag] = list(csv.DictReader(f))
                logging.info(f"Loaded {len(self._csv_data_cache[tag])} rows from {csv_file}")
        except Exception as e:
            logging.error(f"Error reading CSV {csv_file}: {e}")
            self._csv_data_cache[tag] = []

    def get_user_data(self, name: str, tag: str) -> tuple[str, list]:
        if tag not in self._csv_data_cache:
            self.load_csv_data(tag)
            
        data = self._csv_data_cache.get(tag, [])
        if not data:
            return "", []

        matching_rows = []
        name_lower = name.lower()
        
        for row in data:
            given = (row.get('given_name') or "").strip().lower()
            family = (row.get('family_name') or "").strip().lower()
            
            if name_lower in given or name_lower in family or name_lower in f"{given} {family}":
                matching_rows.append(row)
        
        routes = []
        if matching_rows:
            context = f"User '{name}' has the following {len(matching_rows)} entries in '{tag}' data:\n"
            for i, row in enumerate(matching_rows, 1):
                start_addr = row.get('route_start_address', '').strip()
                end_addr = row.get('route_end_address', '').strip()
                route_name = row.get('route_name', f'Trip {i}')
                
                context += f"[Trip {i}]\n"
                context += f"  Route Name: {route_name}\n"
                context += f"  Start Address: {start_addr}\n"
                context += f"  End Address: {end_addr}\n"
                context += f"  Status: {row.get('token_status', 'Unknown')}\n"
                
                if start_addr and end_addr:
                    routes.append({"name": route_name, "start": start_addr, "end": end_addr})
                    
            return context, routes
        else:
            return "", []

    def _safe_generate(self, contents: list):
        return self.client.models.generate_content(
            model=self.model_id, 
            contents=contents, 
            config=self.config
        )

    def _trigger_fallback(self, user_name: str) -> str:
        self.consecutive_failures[user_name] = self.consecutive_failures.get(user_name, 0) + 1
        
        if self.consecutive_failures[user_name] >= 2:
            return "[FLAG: Support Needed] I'm struggling to find the right information. Let me connect you with a human agent."
            
        return "I'm sorry, I don't have the specific answer for that. Let me find someone who can help."

    def process_message(self, user_name: str, user_message: str, user_context: str = "") -> str:
        if user_name not in self.user_histories:
            self.user_histories[user_name] = []
        if user_name not in self.consecutive_failures:
            self.consecutive_failures[user_name] = 0

        escalation_keywords = ["human", "agent", "representative", "real person", "support person"]
        if any(keyword in user_message.lower() for keyword in escalation_keywords):
            return "[FLAG: Support Needed] I understand. Let me get a human agent to assist you."

        faq_context = ""
        if self.rag_enabled:
            try:
                res = self.client.models.embed_content(model=self.embed_model, contents=user_message)
                results = self.collection.query(query_embeddings=[res.embeddings[0].values], n_results=3)
                faq_context = "\n---\n".join(results.get("documents", [[]])[0])
            except Exception as e:
                logging.error(f"Retrieval error: {e}")

        full_context = ""
        if faq_context:
            full_context += f"Knowledge Base Context:\n{faq_context}\n\n"
        if user_context:
            full_context += f"User's Context:\n{user_context}\n\n"

        if full_context:
            full_prompt = f"{full_context}Question: {user_message}"
        else:
            return self._trigger_fallback(user_name)

        MAX_HISTORY_MESSAGES = 6
        recent_history = self.user_histories[user_name][-MAX_HISTORY_MESSAGES:] if len(self.user_histories[user_name]) > MAX_HISTORY_MESSAGES else self.user_histories[user_name].copy()
        
        current_contents = recent_history.copy()
        current_contents.append(
            types.Content(role="user", parts=[types.Part.from_text(text=full_prompt)])
        )

        try:
            response = self._safe_generate(current_contents)
            answer = response.text
            
            if "UNSUPPORTED_QUERY" in answer:
                return self._trigger_fallback(user_name)
            
            self.consecutive_failures[user_name] = 0
            
            self.user_histories[user_name].append(
                types.Content(role="user", parts=[types.Part.from_text(text=user_message)])
            )
            self.user_histories[user_name].append(
                types.Content(role="model", parts=[types.Part.from_text(text=answer)])
            )
            
            return answer
            
        except Exception as e:
            if "429" in str(e):
                return "Hitting rate limits. Please check your Tier or wait a minute."
            logging.error(f"Generation error: {e}")
            return f"Service currently unavailable: {str(e)[:50]}..."


assistant = WaysightsAssistant()

@app.get("/", response_class=HTMLResponse)
def get_ui():
    if os.path.exists("index.html"):
        with open("index.html", "r", encoding="utf-8") as f:
            return f.read()
    return "<h1>UI file not found. Ensure index.html exists in the runtime directory.</h1>"

@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(request: ChatRequest):
    user_context, routes = assistant.get_user_data(request.user_name, request.tag)
    answer = assistant.process_message(request.user_name, request.message, user_context=user_context)
    return ChatResponse(answer=answer, routes=routes)

if __name__ == "__main__":
    import uvicorn
    logging.info("--- Waysights FastAPI Server Starting on Port 8000 ---")
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)