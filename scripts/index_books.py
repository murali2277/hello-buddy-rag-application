import os
import sys
import re
import uuid
import logging
import argparse
import time
from pathlib import Path

# Setup paths and environment
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.makedirs(os.path.join(BASE_DIR, "logs"), exist_ok=True)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(os.path.join(BASE_DIR, "logs", "indexing.log"), encoding="utf-8"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("indexer")

# Load environment variables
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

def split_text_simple(text: str, filename: str, max_chars: int, overlap_chars: int, metadata: dict = None, header_path: str = "") -> list[dict]:
    """Helper to split a text block into overlapping chunks of max_chars."""
    if metadata is None:
        metadata = {"source": filename, "headers": "General"}
        
    chunks = []
    prefix = f"Context: {header_path}\n\n" if header_path else ""
    prefix_len = len(prefix)
    
    # If the text is small, return it as a single chunk
    if len(text) + prefix_len <= max_chars:
        chunks.append({
            "text": prefix + text,
            "metadata": metadata
        })
        return chunks
        
    # Split by paragraphs first
    paragraphs = text.split("\n\n")
    current_chunk = []
    current_length = 0
    
    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
            
        # If a single paragraph is larger than max_chars, split it by sentences
        if len(para) + prefix_len > max_chars:
            # Save whatever we have first
            if current_chunk:
                chunks.append({
                    "text": prefix + "\n\n".join(current_chunk),
                    "metadata": metadata
                })
                current_chunk = []
                current_length = 0
                
            # Split giant paragraph by sentences
            sentences = re.split(r'(?<=[.!?])\s+', para)
            sub_chunk = []
            sub_len = 0
            for sent in sentences:
                sent = sent.strip()
                if not sent:
                    continue
                if len(sent) + prefix_len > max_chars:
                    # Giant sentence, just force cut
                    if sub_chunk:
                        chunks.append({
                            "text": prefix + " ".join(sub_chunk),
                            "metadata": metadata
                        })
                        sub_chunk = []
                        sub_len = 0
                    chunks.append({
                        "text": prefix + sent[:max_chars - prefix_len],
                        "metadata": metadata
                    })
                elif sub_len + len(sent) + 1 + prefix_len > max_chars:
                    chunks.append({
                        "text": prefix + " ".join(sub_chunk),
                        "metadata": metadata
                    })
                    sub_chunk = [sent]
                    sub_len = len(sent)
                else:
                    sub_chunk.append(sent)
                    sub_len += len(sent) + 1
            if sub_chunk:
                current_chunk = sub_chunk
                current_length = sub_len
        elif current_length + len(para) + 2 + prefix_len > max_chars:
            chunks.append({
                "text": prefix + "\n\n".join(current_chunk),
                "metadata": metadata
            })
            current_chunk = [para]
            current_length = len(para)
        else:
            current_chunk.append(para)
            current_length += len(para) + 2 # account for \n\n
            
    if current_chunk:
        chunks.append({
            "text": prefix + "\n\n".join(current_chunk),
            "metadata": metadata
        })
        
    return chunks

def chunk_markdown_file(filepath: Path, max_chars: int = 3000, overlap_chars: int = 300) -> list[dict]:
    """
    Parses a markdown file into hierarchical chunks based on headers.
    Returns a list of dicts: [{'text': str, 'metadata': dict}]
    """
    content = filepath.read_text(encoding="utf-8")
    
    # Split content by headers (# H1, ## H2, etc.)
    header_pattern = re.compile(r'^(#{1,6})\s+(.+)$', re.MULTILINE)
    
    chunks = []
    headers = list(header_pattern.finditer(content))
    
    if not headers:
        # No headers found, treat entire file as one chunk or split by character length
        return split_text_simple(content, filepath.name, max_chars, overlap_chars)
        
    # Process text before the first header
    first_header_start = headers[0].start()
    if first_header_start > 0:
        pre_text = content[:first_header_start].strip()
        if pre_text:
            chunks.extend(split_text_simple(pre_text, filepath.name, max_chars, overlap_chars, {"source": filepath.name, "headers": "Introduction"}))
            
    # Process headers and content between them
    current_headers = [""] * 7  # Index 1 to 6 correspond to H1 to H6
    
    for i, match in enumerate(headers):
        level = len(match.group(1)) # Number of '#'
        header_text = match.group(2).strip()
        
        # Update current headers path
        current_headers[level] = header_text
        # Reset deeper header levels
        for l in range(level + 1, 7):
            current_headers[l] = ""
            
        # Construct header path
        header_path_list = [h for h in current_headers[1:level+1] if h]
        header_path = " > ".join(header_path_list)
        
        # Determine the end of the text block for this header
        start_pos = match.end()
        end_pos = headers[i+1].start() if i + 1 < len(headers) else len(content)
        
        section_text = content[start_pos:end_pos].strip()
        if not section_text:
            continue
            
        # Create metadata
        metadata = {
            "source": filepath.name,
            "headers": header_path,
        }
        for idx, h in enumerate(header_path_list, 1):
            metadata[f"h{idx}"] = h
            
        # Split section_text if it exceeds max_chars
        section_chunks = split_text_simple(section_text, filepath.name, max_chars, overlap_chars, metadata, header_path)
        chunks.extend(section_chunks)
        
    return chunks

def embed_with_retry(client, model, contents, max_retries=6, initial_delay=4):
    """Call the embedding API with exponential backoff for rate limits."""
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
                logger.warning(f"Rate limit hit (429/quota). Retrying in {delay} seconds (attempt {attempt + 1}/{max_retries})...")
                time.sleep(delay)
                delay *= 2
            else:
                raise e
        except Exception as e:
            logger.warning(f"Network error: {e}. Retrying in {delay} seconds (attempt {attempt + 1}/{max_retries})...")
            time.sleep(delay)
            delay *= 2
            
    # Final attempt that will propagate the exception if it fails
    return client.models.embed_content(model=model, contents=contents)

def main():
    parser = argparse.ArgumentParser(description="Index cybersecurity books into Qdrant Cloud.")
    parser.add_argument(
        "--reset", 
        action="store_true", 
        help="Delete and recreate the cybersecurity_books collection in Qdrant Cloud to start fresh"
    )
    args = parser.parse_args()
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        logger.error("GEMINI_API_KEY or GOOGLE_API_KEY environment variable is not set. Please set it in your .env file.")
        print("\n[ERROR] No API key found. Please create a .env file containing:")
        print("GEMINI_API_KEY=your_gemini_api_key_here\n")
        sys.exit(1)
        
    qdrant_url = os.environ.get("QDRANT_URL")
    qdrant_api_key = os.environ.get("QDRANT_API_KEY")
    if not qdrant_url or not qdrant_api_key:
        logger.error("QDRANT_URL or QDRANT_API_KEY environment variable is not set. Please set it in your .env file.")
        print("\n[ERROR] Qdrant credentials not found. Please add to your .env file:")
        print("QDRANT_URL=your_qdrant_cluster_url")
        print("QDRANT_API_KEY=your_qdrant_api_key_here\n")
        sys.exit(1)
        
    try:
        from qdrant_client import QdrantClient
        from qdrant_client.models import Distance, VectorParams, PointStruct, Filter, FieldCondition, MatchValue
        from google import genai
    except ImportError:
        logger.error("Required libraries (qdrant-client, google-genai) are not fully installed.")
        sys.exit(1)
        
    # Initialize Gemini Client
    client = genai.Client()
    
    # Initialize Qdrant Client
    qdrant_client = QdrantClient(url=qdrant_url, api_key=qdrant_api_key)
    collection_name = "cybersecurity_books"
    
    # Create or verify collection
    if args.reset and qdrant_client.collection_exists(collection_name):
        logger.info(f"Reset flag set. Deleting existing collection '{collection_name}' in Qdrant Cloud to start fresh...")
        qdrant_client.delete_collection(collection_name)
        
    if not qdrant_client.collection_exists(collection_name):
        logger.info(f"Creating collection '{collection_name}' in Qdrant Cloud with dimension 3072...")
        qdrant_client.create_collection(
            collection_name=collection_name,
            vectors_config=VectorParams(size=3072, distance=Distance.COSINE)
        )
    else:
        logger.info(f"Collection '{collection_name}' already exists in Qdrant Cloud. Resuming indexing...")
    
    input_dir = Path(os.path.join(BASE_DIR, "data", "dataset_markdown"))
    if not input_dir.exists():
        logger.error(f"Markdown directory does not exist: {input_dir}. Have you run convert_books.py?")
        sys.exit(1)
        
    md_files = list(input_dir.rglob("*.md"))
    if not md_files:
        logger.error(f"No markdown files found in {input_dir}")
        sys.exit(1)
        
    logger.info(f"Found {len(md_files)} Markdown files to process.")
    
    # Process files
    for file_idx, md_path in enumerate(md_files, 1):
        # Check if this book is already indexed in Qdrant Cloud
        try:
            count_result = qdrant_client.count(
                collection_name=collection_name,
                count_filter=Filter(
                    must=[
                        FieldCondition(
                            key="source",
                            match=MatchValue(value=md_path.name)
                        )
                    ]
                )
            )
            if count_result.count > 0:
                logger.info(f"[{file_idx}/{len(md_files)}] Skipping {md_path.name} (already indexed {count_result.count} chunks in Qdrant Cloud)")
                continue
        except Exception as e:
            logger.warning(f"Failed to check Qdrant index status for {md_path.name}: {e}. Indexing anyway.")

        logger.info(f"[{file_idx}/{len(md_files)}] Chunking: {md_path.name}")
        chunks = chunk_markdown_file(md_path)
        total_chunks = len(chunks)
        logger.info(f"Created {total_chunks} chunks for {md_path.name}")
        
        if total_chunks == 0:
            continue
            
        # Batch upload to Qdrant Cloud
        batch_size = 50
        for i in range(0, total_chunks, batch_size):
            batch = chunks[i:i+batch_size]
            batch_texts = [c["text"] for c in batch]
            batch_metadatas = [c["metadata"] for c in batch]
            batch_ids = [str(uuid.uuid4()) for _ in batch]
            
            logger.info(f"Generating embeddings for batch {i//batch_size + 1}/{(total_chunks + batch_size - 1)//batch_size} ({len(batch)} chunks)...")
            
            try:
                # Call Gemini embedding API with retry logic
                response = embed_with_retry(
                    client=client,
                    model="gemini-embedding-2",
                    contents=batch_texts
                )
                
                # Extract embeddings
                batch_embeddings = [emb.values for emb in response.embeddings]
                
                # Prepare points for Qdrant
                points = []
                for idx, (text, vector, meta) in enumerate(zip(batch_texts, batch_embeddings, batch_metadatas)):
                    points.append(
                        PointStruct(
                            id=batch_ids[idx],
                            vector=vector,
                            payload={
                                "text": text,
                                **meta
                            }
                        )
                    )
                
                # Upsert points to Qdrant Cloud
                qdrant_client.upsert(
                    collection_name=collection_name,
                    points=points
                )
                
                # Add a short delay after each batch to avoid spamming the free tier quota
                time.sleep(2)
                
            except Exception as e:
                logger.error(f"Error indexing batch {i} to {i+len(batch)} of {md_path.name}: {e}", exc_info=True)
                
        logger.info(f"Finished indexing {md_path.name} to Qdrant Cloud.")
        
    logger.info(f"Successfully chunked and indexed all books. Qdrant Cloud collection populated!")
    print(f"\n[SUCCESS] Qdrant Cloud collection '{collection_name}' populated.")

if __name__ == "__main__":
    main()
