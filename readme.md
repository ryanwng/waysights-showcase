# Waysights Chatbot API & User Interface

A full-stack, AI-powered chatbot built to assist users with Waysights data. This application utilizes **Retrieval-Augmented Generation (RAG)** through ChromaDB for internal knowledge-base queries (via PDFs), integrates directly with custom user trip data (via CSVs), and presents a seamless web UI hooked to a highly-optimized FastAPI backend.

The AI logic is powered by **Google's Gemini API** (specifically `gemini-3-flash-preview` for generation and `gemini-embedding-001` for embedding).

---

## ⚡ Key Features
* **Custom Knowledge Base (RAG)**: Ingests PDF documents and vectorizes them into ChromaDB. The AI dynamically answers queries using exactly *your* ground-truth data.
* **Personalized Trip Integration**: Retrieves data based directly on the user's name from a CSV (`v_tokens_with_route_and_user(in).csv`) without overwhelming the AI's context limit.
* **Token-Optimized Memory**: Limits the context window to recent conversational turns, vastly saving API costs and avoiding token exhaustion limits.
* **Interactive Web Client**: A built-in vanilla JS/HTML frontend served by FastAPI, complete with typing indicators, human escalation flow, and map routing triggers.
* **Intelligent Escelation Guardrails**: The AI knows when a user's query is off-topic or when it fails consecutively, seamlessly offering to transfer to a human support agent.

---

## 🛠 Prerequisites
You will need the following installed on your machine to run the project locally:
* **Python 3.10+**
* A valid **Google Gemini API Key**.

---

## 🚀 Installation & Setup

**1. Clone the project locally & navigate to the directory**
```bash
git clone <repository_url>
cd Waysights
```

**2. Set up a Python Virtual Environment**
Creating a virtual environment ensures dependencies won't conflict with other Python projects on your machine.
```bash
python -m venv venv
source venv/bin/activate  # On macOS/Linux
# venv\Scripts\activate   # On Windows
```

**3. Install Dependencies**
Install the necessary python packages. 
```bash
pip install fastapi uvicorn pydantic python-dotenv google-genai chromadb pypdf langchain-text-splitters
```

**4. Set Environment Variables**
In the root directory, create a `.env` file (if it doesn't already exist) to store your sensitive keys. Add the following line:
```env
GEMINI_API_KEY=your_gemini_api_key_here
```

---

## 📂 Project Structure Overview
* `main.py` - The FastAPI backend application handling user requests, AI integrations, data fetching, and routing.
* `ingest.py` - The script responsible for reading PDFs, chunking the content, embedding it, and saving it into ChromaDB.
* `index.html` - The frontend user interface that acts as the primary chat view.
* `faq_pdfs/` - Drop your knowledge base / setup / FAQ PDF files here.
* `chroma_db/` - The auto-generated vector database containing your RAG embeddings.
* `data/` - Put all your CSV data sources here (e.g., `trip.csv`, `finances.csv`). The frontend dictates which file to use.

---

## 🧑‍💻 How to Run the Application

The project operates in two main phases: Data Ingestion (one-time or on data-update) and the Server Runtime.

### Phase 1: Data Ingestion (Vector Database Setup)
Before starting the chatbot, you must give it the tools it needs to understand the company information. It reads from the `faq_pdfs` folder.

1. Place your knowledge-base or standard-operating procedure PDFs inside `faq_pdfs/`.
2. Run the ingestion script:
```bash
python ingest.py
```
*Expected Output:* The console should log the PDFs it's reading, show the embedding generation status, and confirm successful ingestion into `chroma_db`.

### Phase 2: Starting the Server
Once the data is ingested, you can boot up the FastAPI application to serve the model and the UI.

1. Ensure your `v_tokens_with_route_and_user(in).csv` is in the root directory.
2. Run the FastApi server utilizing Uvicorn:
```bash
python main.py
```
*Note: This usually boots the server on port 8000.*

### Phase 3: Accessing the Application
Once the server is running, simply open your favorite web browser and navigate to:
**http://localhost:8000**

You will be greeted with the Waysights Chatbot interface where you can immediately begin querying data.

---

## 💡 Usage Notes & Tips
* **Map Routing Trigger:** If a user asks to see a route on the map, the AI is structured to output `[MAP_ROUTE: name]`, which the frontend JavaScript automatically listens for to trigger map displays.
* **Testing Scalability:** Currently, the system uses a `.csv` mapping configuration (e.g., `"default": "v_tokens_with_route_and_user(in).csv"`). You can add additional tags to the `CSV_FILES_MAP` inside `main.py` to route users connecting from different sub-systems to entirely different CSV databases.
