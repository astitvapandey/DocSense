from functools import lru_cache
from loguru import logger
from langchain_ollama import OllamaEmbeddings

from backend.core.config import settings

@lru_cache()
def get_embeddings() -> OllamaEmbeddings:
    """
    Returns a cached embeddings instance.
    lru_cache ensures we create this once and reuse it - 
    creating it repeatedly would reconnect to Ollama each time.
    """
    logger.info(f"Initialising embeddings model: {settings.embedding_model}")
    return OllamaEmbeddings(
        model = settings.embedding_model,
        base_url = settings.ollama_base_url,
    )

def embed_query(text: str) -> list[float]:
    """
    Embed a single query string into a vector.
    Used at retrieval time to embed the user's question.
    """
    embeddings = get_embeddings()
    return embeddings.embed_query(text)

def embed_documents(texts: list[str]) -> list[list[float]]:
    """
    Embed a list of document strings into vectors.
    Used during ingestion to embed all chunks.
    """

    embeddings = get_embeddings()
    return embeddings.embed_documents(texts)