"""Central configuration shared by the application modules."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
try:
    from dotenv import load_dotenv
    load_dotenv(BASE_DIR / ".env")
except ImportError:
    pass

SYNTHETIC_DATA_DIR = BASE_DIR / "data" / "synthetic"
OUTPUT_DIR = Path(os.getenv("CONTRACT_OUTPUT_DIR", str(BASE_DIR / "output")))
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

EMBEDDING_MODEL = os.getenv("CONTRACT_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
CHUNK_SIZE_TOKENS = int(os.getenv("CONTRACT_CHUNK_SIZE_TOKENS", "400"))
CHUNK_OVERLAP_RATIO = float(os.getenv("CONTRACT_CHUNK_OVERLAP_RATIO", "0.15"))
RETRIEVAL_TOP_K = int(os.getenv("CONTRACT_RETRIEVAL_TOP_K", "4"))
SIMILARITY_THRESHOLD = float(os.getenv("CONTRACT_SIMILARITY_THRESHOLD", "0.16"))
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
OLLAMA_TIMEOUT_SECONDS = int(os.getenv("OLLAMA_TIMEOUT_SECONDS", "120"))
USE_LOCAL_EMBEDDINGS = os.getenv("CONTRACT_USE_LOCAL_EMBEDDINGS", "true").lower()
CHROMA_HOST = os.getenv("CONTRACT_CHROMA_HOST", "").strip()
CHROMA_PORT = int(os.getenv("CONTRACT_CHROMA_PORT", "8000"))
CHROMA_COLLECTION_PREFIX = os.getenv("CONTRACT_CHROMA_COLLECTION_PREFIX", "contract-playbook")
CHROMA_ALLOWED_HOSTS = tuple(
    host.strip().casefold()
    for host in os.getenv("CONTRACT_CHROMA_ALLOWED_HOSTS", "").split(",")
    if host.strip()
)
OLLAMA_ALLOWED_HOSTS = tuple(
    host.strip().casefold()
    for host in os.getenv("CONTRACT_OLLAMA_ALLOWED_HOSTS", "").split(",")
    if host.strip()
)
