"""Self-hosted LLM and embedding models, served by Ollama and configured through env variables.

Import this after the .env file has been loaded.
"""
import logging
import os

import httpx

logger = logging.getLogger("models")

# Comma-separated. The first server is used; the others are backups.
LLM_URLS = [
    url.strip().rstrip("/")
    for url in os.environ.get("LLM_URLS", "http://localhost:11434").split(",")
    if url.strip()
]
LLM_MODEL = os.environ.get("LLM_MODEL", "qwen3.5:2b")
LLM_CONTEXT = int(os.environ.get("LLM_CONTEXT", "8192"))
LLM_MAX_TOKENS = int(os.environ.get("LLM_MAX_TOKENS", "800"))
LLM_TIMEOUT = float(os.environ.get("LLM_TIMEOUT", "120"))

EMBED_URL = os.environ.get("EMBED_URL", "http://localhost:11434").rstrip("/")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "qwen3-embedding:0.6b")
EMBED_TIMEOUT = float(os.environ.get("EMBED_TIMEOUT", "300"))
# Qwen3-Embedding expects an instruction on questions, but not on stored documents.
# Set to an empty string for models that do not use one.
EMBED_QUERY_PREFIX = os.environ.get(
    "EMBED_QUERY_PREFIX",
    "Instruct: Given a cybersecurity question, retrieve book passages that answer it\nQuery:",
)

COLLECTION_NAME = os.environ.get("COLLECTION_NAME", "cybersecurity_books")


class ModelError(Exception):
    """A model server could not be reached or returned an error."""


def _post(url: str, body: dict, timeout: float) -> dict:
    response = httpx.post(url, json=body, timeout=httpx.Timeout(timeout, connect=10))
    response.raise_for_status()
    return response.json()


def embed_documents(texts: list[str]) -> list[list[float]]:
    try:
        data = _post(f"{EMBED_URL}/api/embed", {"model": EMBED_MODEL, "input": texts, "keep_alive": -1}, EMBED_TIMEOUT)
        vectors = data["embeddings"]
    except (httpx.HTTPError, ValueError, KeyError) as e:
        raise ModelError(f"Embedding model failed: {e!r}") from e
    if len(vectors) != len(texts):
        raise ModelError(f"Embedding model returned {len(vectors)} vectors for {len(texts)} texts")
    return vectors


def embed_query(text: str) -> list[float]:
    return embed_documents([EMBED_QUERY_PREFIX + text])[0]


def generate(system: str, prompt: str) -> str:
    """Generate an answer, moving on to the next LLM server if one fails."""
    body = {
        "model": LLM_MODEL,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": prompt},
        ],
        "stream": False,
        "think": False,
        "keep_alive": -1,
        "options": {"num_ctx": LLM_CONTEXT, "num_predict": LLM_MAX_TOKENS, "temperature": 0.2},
    }
    for url in LLM_URLS:
        try:
            answer = _post(f"{url}/api/chat", body, LLM_TIMEOUT)["message"]["content"].strip()
            if answer:
                return answer
            logger.warning(f"LLM server {url} returned an empty answer")
        except (httpx.HTTPError, ValueError, KeyError) as e:
            logger.warning(f"LLM server {url} failed: {e!r}")
    raise ModelError("No LLM server could answer the request")


def has_model(url: str, model: str) -> bool:
    """Check that a server is reachable and has the model downloaded."""
    try:
        response = httpx.get(f"{url}/api/tags", timeout=5)
        response.raise_for_status()
        return model in [m["name"] for m in response.json()["models"]]
    except (httpx.HTTPError, ValueError, KeyError):
        return False
