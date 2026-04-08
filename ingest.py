import os
import logging
from pathlib import Path
from pypdf import PdfReader
import chromadb
from google import genai
from dotenv import load_dotenv
from langchain_text_splitters import RecursiveCharacterTextSplitter

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

def extract_text_from_pdf(pdf_path: str) -> str:
    """Extracts text from a single PDF file."""
    reader = PdfReader(pdf_path)
    text = ""
    for page in reader.pages:
        extracted = page.extract_text()
        if extracted:
            text += extracted + "\n"
    return text

def chunk_text(text: str) -> list[str]:
    """Splits raw text into manageable chunks with overlap for better context retention."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=200,
        separators=["\n\n", "\n", " ", ""]
    )
    return splitter.split_text(text)

def get_embeddings(texts: list[str]) -> list[list[float]]:
    """Generates embeddings using Gemini's text-embedding-001 ."""
    response = client.models.embed_content(
        model="gemini-embedding-001",
        contents=texts,
    )
    # numerical vectors
    return [e.values for e in response.embeddings]

def ingest_pdfs_to_chroma(pdf_directory: str, persist_directory: str = "./chroma_db"):
    """Main pipeline: Load PDFs -> Chunk -> Embed -> Store in Chroma."""
    
    # persistent ChromaDB
    chroma_client = chromadb.PersistentClient(path=persist_directory)
    #  ensures don't crash if it already exists
    collection = chroma_client.get_or_create_collection(name="waysights_faq")

    documents = []
    metadatas = []
    ids = []

    pdf_path = Path(pdf_directory)

    # Process PDFs
    for filepath in pdf_path.glob("*.pdf"):
        filename = filepath.name
        logging.info(f"Reading: {filename}...")
        
        raw_text = extract_text_from_pdf(str(filepath))
        chunks = chunk_text(raw_text)
        
        for i, chunk in enumerate(chunks):
            documents.append(chunk)
            # Storing metadata if you want to cite your sources later
            metadatas.append({"source": filename, "chunk_index": i})
            ids.append(f"{filename}_chunk_{i}")

    if not documents:
        logging.warning(f"No text extracted. Ensure there are PDFs in the '{pdf_directory}' folder.")
        return

    # Generate Embeddings
    logging.info(f"Generating embeddings for {len(documents)} text chunks...")
    embeddings = get_embeddings(documents)

    # Save to ChromaDB
    logging.info("Storing data in ChromaDB...")
    collection.upsert( # upsert prevents duplicates
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas,
        ids=ids
    )
    
    logging.info(f"Successfully ingested {len(documents)} chunks into '{persist_directory}'.")

if __name__ == "__main__":
    pdf_folder = "faq_pdfs"
    Path(pdf_folder).mkdir(parents=True, exist_ok=True)
    
    logging.info(f"Please ensure your PDFs are in the '{pdf_folder}' directory.")
    # Run the ingestion
    ingest_pdfs_to_chroma(pdf_directory=pdf_folder)