import os
import sys
import argparse
import time
from pathlib import Path

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

def embed_with_retry(client, model, contents, max_retries=5, initial_delay=3):
    """Call the embedding API with exponential backoff for query rate limits."""
    from google.genai.errors import ClientError
    delay = initial_delay
    for attempt in range(max_retries):
        try:
            response = client.models.embed_content(
                model=model,
                contents=contents
            )
            return response
        except ClientError as e:
            if "quota" in str(e).lower() or "limit" in str(e).lower() or e.code == 429:
                print(f"[WARN] Gemini API rate limit hit. Retrying in {delay} seconds (attempt {attempt + 1}/{max_retries})...")
                time.sleep(delay)
                delay *= 2
            else:
                raise e
        except Exception as e:
            print(f"[WARN] Connection error: {e}. Retrying in {delay} seconds...")
            time.sleep(delay)
            delay *= 2
    return client.models.embed_content(model=model, contents=contents)

def main():
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        print("\n[ERROR] GEMINI_API_KEY or GOOGLE_API_KEY environment variable is not set.")
        print("Please create a .env file containing:")
        print("GEMINI_API_KEY=your_gemini_api_key_here\n")
        sys.exit(1)
        
    qdrant_url = os.environ.get("QDRANT_URL")
    qdrant_api_key = os.environ.get("QDRANT_API_KEY")
    if not qdrant_url or not qdrant_api_key:
        print("\n[ERROR] Qdrant credentials not found in .env file.")
        print("Please create a .env file containing:")
        print("QDRANT_URL=your_qdrant_cluster_url")
        print("QDRANT_API_KEY=your_qdrant_api_key_here\n")
        sys.exit(1)
        
    try:
        from qdrant_client import QdrantClient
        from google import genai
    except ImportError:
        print("[ERROR] Required libraries (qdrant-client, google-genai) are not fully installed.")
        sys.exit(1)
        
    parser = argparse.ArgumentParser(description="Query the cybersecurity books RAG application.")
    parser.add_argument("query", type=str, help="The question/query to ask the books database.")
    parser.add_argument("--results", type=int, default=4, help="Number of text chunks to retrieve (default: 4)")
    args = parser.parse_args()
    
    # Initialize Clients
    client = genai.Client()
    qdrant_client = QdrantClient(url=qdrant_url, api_key=qdrant_api_key)
    collection_name = "cybersecurity_books"
    
    if not qdrant_client.collection_exists(collection_name):
        print(f"[ERROR] Collection '{collection_name}' does not exist in Qdrant Cloud. Please run index_books.py first.")
        sys.exit(1)
        
    print(f"\n[INFO] Querying Qdrant Cloud: '{args.query}'")
    
    # 1. Embed the query with retry logic
    try:
        response = embed_with_retry(
            client=client,
            model="gemini-embedding-2",
            contents=args.query
        )
        query_embedding = response.embeddings[0].values
    except Exception as e:
        print(f"[ERROR] Failed to generate query embedding: {e}")
        sys.exit(1)
        
    # 2. Search in Qdrant Cloud using the modern query_points API
    try:
        response = qdrant_client.query_points(
            collection_name=collection_name,
            query=query_embedding,
            limit=args.results
        )
        search_result = response.points
    except Exception as e:
        print(f"[ERROR] Failed to query Qdrant Cloud: {e}")
        sys.exit(1)
        
    documents = []
    metadatas = []
    
    for hit in search_result:
        documents.append(hit.payload.get("text", ""))
        meta = {k: v for k, v in hit.payload.items() if k != "text"}
        metadatas.append(meta)
        
    if not documents:
        print("[WARN] No relevant document chunks found.")
        sys.exit(1)
        
    print(f"[INFO] Retrieved {len(documents)} relevant chunks. Generating answer...\n")
    
    # 3. Construct the prompt and show a preview of retrieved chunks
    context = ""
    print("------------------------------------------------------------")
    print("RETRIEVED CONTEXT PREVIEWS:")
    print("------------------------------------------------------------")
    for idx, (doc, meta) in enumerate(zip(documents, metadatas), 1):
        context += f"--- Source {idx}: {meta.get('source')} | Section: {meta.get('headers')} ---\n"
        context += f"{doc}\n\n"
        
        # Display a 150-character preview of the chunk
        doc_clean = doc.replace('\n', ' ')
        preview = doc_clean[:150] + "..." if len(doc_clean) > 150 else doc_clean
        print(f"[{idx}] Source: {meta.get('source')} | Section: {meta.get('headers')}")
        print(f"    Preview: {preview}\n")
    print("------------------------------------------------------------\n")
        
    system_instruction = (
        "You are an expert cybersecurity teaching assistant. Answer the user's question accurately "
        "and comprehensively based ONLY on the provided book context. If the answer cannot be found "
        "in the context, say so and do not make up information. Always cite the sources (book name "
        "and section) at the end of your answer."
    )
    
    prompt = f"Context from Cybersecurity Books:\n\n{context}\nQuestion: {args.query}\n\nAnswer:"
    
    # 4. Generate response using Gemini
    try:
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config={"system_instruction": system_instruction}
        )
        print("="*60)
        print("GEMINI ANSWER:")
        print("="*60)
        print(response.text)
        print("="*60)
        
        # Print citations explicitly
        print("\nCitations / Sources used:")
        seen_sources = set()
        for meta in metadatas:
            source_info = f"- {meta.get('source')} (Section: {meta.get('headers')})"
            if source_info not in seen_sources:
                print(source_info)
                seen_sources.add(source_info)
        print()
        
    except Exception as e:
        print(f"[ERROR] Failed to generate answer from Gemini: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
