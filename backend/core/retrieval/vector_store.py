from functools import lru_cache
from typing import List
from loguru import logger
from langchain.schema import Document
from langchain_chroma import Chroma
import chromadb
from chromadb.config import Settings as ChromaSettings

from backend.core.config import settings
from backend.core.retrieval.embedder import get_embeddings

@lru_cache()
def get_vector_store() -> Chroma:
    """
    Returns a cached ChromaDB vector store instance.
    On first call: connects to existing collection or creates a new one.
    On subsequent calls: returns the same instance.
    """
    logger.info(
        f"Connecting to ChromaDB collection: "
        f"{settings.chroma_collection_name}"
    )

    client = chromadb.PersistentClient(
        path = str(settings.chroma_persist_path),
        settings = ChromaSettings(anonymized_telemetry = False),
    )
    return Chroma(
        client = client,
        collection_name = settings.chroma_collection_name,
        embedding_function = get_embeddings(),
    )

def add_chunks_to_store(chunks: List[Document]) -> List[str]:
    """
    Embed chunks and store them in ChromaDB.
    Returns the list of IDs assigned to each chunk.
    """
    store = get_vector_store()

    logger.info(f"Adding {len(chunks)} chunks to vector store...")
    ids = store.add_documents(chunks)
    logger.info(f"Successfully stored {len(ids)} chunks")

    return ids

def similarity_search(
        query: str,
        k: int = None,
) -> List[Document]:
    """
    Find the k most semanctically similar chunks to the query.
    Returns documents with their similarity scores in metadata.
    """
    k = k or settings.retrieval_top_k
    store = get_vector_store()

    results = store.similarity_search_with_relevance_scores(
        query = query,
        k = k,
    )

    # results is a list of (Document, score) tuples
    # Add the score into each document's metadata
    documents = []
    for doc, score in results:
        doc.metadata["similarity_score"] = round(score, 4)
        documents.append(doc)

    logger.info(
        f"Retrieved {len(documents)} chunks for query: "
        f"'{query[:50]}...'"
    )

    return documents

def get_collection_stats() -> dict:
    """
    Returns statics about the current vector store collection.
    Used by the monitoring dashboard.
    """
    store = get_vector_store()
    collection = store._collection
    count = collection.count()

    return {
        "collection_name": settings.chroma_collection_name,
        "total_chunks": count,
        "embedding_model": settings.embedding_model,
        "persist_directory": str(settings.chroma_persist_path),
    }


