from pathlib import Path
from typing import List
from loguru import logger
from langchain.schema import Document

from backend.core.ingestion.loader import load_document, load_all_documents
from backend.core.ingestion.chunker import chunk_documents
from backend.core.retrieval.vector_store import add_chunks_to_store
from backend.core.config import Settings, settings

def ingest_file(file_path: Path, session_id: str = None) -> dict:
    """
    Full ingestion pipeline for a single file:
    Load -> Chunk -> Embed -> Store
    Returns a summary of what was ingested.
    """
    import time
    start = time.time()

    logger.info(f"Starting ingestion pipeline for: {file_path.name}")

    # step 1: load
    documents = load_document(file_path)

    # step 2: Chunk
    extraction_method = documents[0].metadata.get("extraction_method", "text")
    if extraction_method == "vision":
        chunks = chunk_documents(
            documents,
            chunk_size = settings.vision_chunk_size,
            chunk_overlap = settings.vision_chunk_overlap,
            method = "semantic",
        )
    else:
        chunks = chunk_documents(documents)

    # step 3: Embed and store
    ids = add_chunks_to_store(chunks, collection_name = session_id)

    latency_ms = (time.time() - start) * 1000

    result = {
        "filename": file_path.name,
        "pages_loaded": len(documents),
        "chunks_created": len(chunks),
        "chunks_stored": len(ids),
        "latency_ms": round(latency_ms, 2),
        "status": "success",
    }

    logger.info(
        f"Ingestion complete: {file_path.name} -> "
        f"{len(chunks)} chunks in {latency_ms:.0f}ms"
    )

    return result

def ingest_all(directory: Path = None) -> List[dict]:
    """
    Ingest all documents in the document directory.
    Returns a list of results, one per line.
    """
    if directory is None:
        directory = Settings.documents_dir

    results = []

    for file_path in directory.iterdir():
        if file_path.suffix.lower() in {".pdf", ".txt", ".md"}:
            try:
                result = ingest_file(file_path)
                results.append(result)
            except Exception as e:
                logger.error(f"Filed to ingest {file_path.name}: {e}")
                results.append({
                    "filename": file_path.name,
                    "status": "failed",
                    "error": str(e),
                })

    return results


