import os
import sys
import argparse

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# Model settings are shared with the backend
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE_DIR, "backend"))
import models

def main():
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
    except ImportError:
        print("[ERROR] Required library qdrant-client is not installed.")
        sys.exit(1)
        
    parser = argparse.ArgumentParser(description="Query the cybersecurity books RAG application.")
    parser.add_argument("query", type=str, help="The question/query to ask the books database.")
    parser.add_argument("--results", type=int, default=4, help="Number of text chunks to retrieve (default: 4)")
    args = parser.parse_args()
    
    # Initialize Clients
    qdrant_client = QdrantClient(url=qdrant_url, api_key=qdrant_api_key)
    collection_name = models.COLLECTION_NAME
    
    if not qdrant_client.collection_exists(collection_name):
        print(f"[ERROR] Collection '{collection_name}' does not exist in Qdrant. Please run index_books.py first.")
        sys.exit(1)
        
    print(f"\n[INFO] Querying Qdrant: '{args.query}'")
    
    # 1. Embed the query
    try:
        query_embedding = models.embed_query(args.query)
    except Exception as e:
        print(f"[ERROR] Failed to generate query embedding: {e}")
        sys.exit(1)
        
    # 2. Search in Qdrant using the modern query_points API
    try:
        response = qdrant_client.query_points(
            collection_name=collection_name,
            query=query_embedding,
            limit=args.results
        )
        search_result = response.points
    except Exception as e:
        print(f"[ERROR] Failed to query Qdrant: {e}")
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
    
    # 4. Generate the answer
    try:
        answer = models.generate(system_instruction, prompt)
        print("="*60)
        print("ANSWER:")
        print("="*60)
        print(answer)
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
        print(f"[ERROR] Failed to generate answer: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
