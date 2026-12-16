import os
import sys
import logging
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from qdrant_client import QdrantClient
from dotenv import load_dotenv

# Setup paths and environment
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Try loading from the root directory first, then the backend directory
load_dotenv(os.path.join(BASE_DIR, ".env"))
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

import models  # reads its settings from the environment, so it must come after load_dotenv

# Set up logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("rag_backend")

app = FastAPI(title="hello buddy RAG API", version="1.0.0")

# Enable CORS for frontend requests
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict this to the frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class QueryRequest(BaseModel):
    query: str
    results: int = Field(default=4, ge=1, le=6)  # more would not fit in the LLM context

class QueryResponse(BaseModel):
    answer: str
    citations: list[dict]
    contexts: list[dict]

# Load variables
qdrant_url = os.environ.get("QDRANT_URL")
qdrant_api_key = os.environ.get("QDRANT_API_KEY")

if not qdrant_url or not qdrant_api_key:
    logger.error("Qdrant credentials not found in environment.")

# Initialize the database client at startup
try:
    qdrant_client = QdrantClient(url=qdrant_url, api_key=qdrant_api_key) if qdrant_url else None
except Exception as e:
    logger.error(f"Failed to initialize Qdrant client: {e}")
    qdrant_client = None

collection_name = models.COLLECTION_NAME

@app.get("/api/health")
def health_check():
    """Verify that the models and the database are reachable."""
    try:
        qdrant_active = qdrant_client is not None and qdrant_client.collection_exists(collection_name)
    except Exception as e:
        logger.error(f"Qdrant health check failed: {e}")
        qdrant_active = False
    return {
        "status": "healthy",
        "llm_servers_active": sum(models.has_model(url, models.LLM_MODEL) for url in models.LLM_URLS),
        "embedding_active": models.has_model(models.EMBED_URL, models.EMBED_MODEL),
        "qdrant_active": qdrant_active
    }

@app.post("/api/query", response_model=QueryResponse)
def query_rag(request: QueryRequest):
    if not qdrant_client:
        raise HTTPException(
            status_code=503, 
            detail="Database not configured. Verify QDRANT_URL and QDRANT_API_KEY in .env"
        )
    
    if not qdrant_client.collection_exists(collection_name):
        raise HTTPException(
            status_code=404,
            detail=f"Qdrant collection '{collection_name}' not found."
        )

    logger.info(f"Received query: '{request.query}'")

    # 1. Generate embedding for the query
    try:
        query_embedding = models.embed_query(request.query)
    except models.ModelError as e:
        logger.error(str(e))
        raise HTTPException(status_code=502, detail="The embedding model is not available.")

    # 2. Search in Qdrant
    try:
        search_result = qdrant_client.query_points(
            collection_name=collection_name,
            query=query_embedding,
            limit=request.results
        ).points
    except Exception as e:
        logger.error(f"Qdrant search query failed: {e}")
        raise HTTPException(status_code=500, detail=f"Database search failed: {str(e)}")

    if not search_result:
        return QueryResponse(
            answer="No relevant cybersecurity references found in the document library.",
            citations=[],
            contexts=[]
        )

    # 3. Assemble contexts and citations
    context_str = ""
    contexts = []
    seen_citations = set()
    citations = []

    for idx, hit in enumerate(search_result, 1):
        text = hit.payload.get("text", "")
        source = hit.payload.get("source", "Unknown Document")
        headers = hit.payload.get("headers", "General")
        
        context_str += f"--- Source {idx}: {source} | Section: {headers} ---\n{text}\n\n"
        
        # Context structure for client review if desired
        contexts.append({
            "text": text,
            "source": source,
            "headers": headers
        })

        # Generate deduplicated citations list
        citation_str = f"{source} (Section: {headers})"
        if citation_str not in seen_citations:
            seen_citations.add(citation_str)
            citations.append({
                "source": source,
                "headers": headers
            })

    # 4. Generate the answer using system instructions
    system_instruction = (
        "You are an expert cybersecurity teaching assistant named 'hello buddy'. Answer the user's question accurately "
        "and comprehensively based ONLY on the provided book context. If the answer cannot be found "
        "in the context, say so and do not make up information. Do not mention page index pages unless they contain "
        "actual information. Always keep your response professional and detailed."
    )

    prompt = f"Context from Cybersecurity Books:\n\n{context_str}\nQuestion: {request.query}\n\nAnswer:"

    try:
        answer = models.generate(system_instruction, prompt)
    except models.ModelError as e:
        logger.error(str(e))
        raise HTTPException(status_code=502, detail="The language model is not available.")

    return QueryResponse(
        answer=answer,
        citations=citations,
        contexts=contexts
    )

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    # reload should be False in production (Render) to prevent resource waste
    is_prod = os.environ.get("RENDER") is not None
    uvicorn.run("main:app", host="0.0.0.0", port=port, reload=not is_prod)
