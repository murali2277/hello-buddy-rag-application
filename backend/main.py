import os
import sys
import logging
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from qdrant_client import QdrantClient
from google import genai
from google.genai.errors import ClientError
from dotenv import load_dotenv

# Setup paths and environment
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Try loading from the root directory first, then the backend directory
load_dotenv(os.path.join(BASE_DIR, ".env"))
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))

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
    results: int = 4

class QueryResponse(BaseModel):
    answer: str
    citations: list[dict]
    contexts: list[dict]

# Load variables
api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
qdrant_url = os.environ.get("QDRANT_URL")
qdrant_api_key = os.environ.get("QDRANT_API_KEY")

if not api_key:
    logger.error("GEMINI_API_KEY / GOOGLE_API_KEY not found in environment.")
if not qdrant_url or not qdrant_api_key:
    logger.error("Qdrant credentials not found in environment.")

# Initialize clients lazily or at startup
try:
    genai_client = genai.Client(api_key=api_key) if api_key else None
    qdrant_client = QdrantClient(url=qdrant_url, api_key=qdrant_api_key) if qdrant_url else None
except Exception as e:
    logger.error(f"Failed to initialize API clients: {e}")
    genai_client = None
    qdrant_client = None

collection_name = "cybersecurity_books"

@app.get("/api/health")
def health_check():
    """Verify that backend services and credentials are active."""
    return {
        "status": "healthy",
        "gemini_active": genai_client is not None,
        "qdrant_active": qdrant_client is not None and qdrant_client.collection_exists(collection_name)
    }

@app.post("/api/query", response_model=QueryResponse)
async def query_rag(request: QueryRequest):
    if not genai_client or not qdrant_client:
        raise HTTPException(
            status_code=503, 
            detail="Services not configured. Verify GEMINI_API_KEY and QDRANT credentials in .env"
        )
    
    if not qdrant_client.collection_exists(collection_name):
        raise HTTPException(
            status_code=404,
            detail=f"Qdrant collection '{collection_name}' not found."
        )

    logger.info(f"Received query: '{request.query}'")

    # 1. Generate embedding for query using gemini-embedding-2
    try:
        response = genai_client.models.embed_content(
            model="gemini-embedding-2",
            contents=request.query
        )
        query_embedding = response.embeddings[0].values
    except ClientError as ce:
        logger.error(f"Gemini ClientError during embedding: {ce}")
        raise HTTPException(status_code=400, detail=f"Gemini embedding failed: {ce.message}")
    except Exception as e:
        logger.error(f"Unexpected error during embedding generation: {e}")
        raise HTTPException(status_code=500, detail="Internal server error generating query embedding.")

    # 2. Search in Qdrant Cloud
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

    # 4. Generate answer from Gemini using system instructions
    system_instruction = (
        "You are an expert cybersecurity teaching assistant named 'hello buddy'. Answer the user's question accurately "
        "and comprehensively based ONLY on the provided book context. If the answer cannot be found "
        "in the context, say so and do not make up information. Do not mention page index pages unless they contain "
        "actual information. Always keep your response professional and detailed."
    )

    prompt = f"Context from Cybersecurity Books:\n\n{context_str}\nQuestion: {request.query}\n\nAnswer:"

    try:
        gemini_response = genai_client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config={"system_instruction": system_instruction}
        )
        answer = gemini_response.text
    except Exception as e:
        logger.error(f"Gemini content generation failed: {e}")
        raise HTTPException(status_code=502, detail=f"Gemini Generation failed: {str(e)}")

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
