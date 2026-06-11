from typing import List
from loguru import logger
from langchain.schema import Document
from langchain_chroma import Chroma
import chromadb
from chromadb.config import Settings as ChromaSettings

from backend.core.config import settings
from backend.core.retrieval.embedder import get_embeddings

def get_vector_store(collection_name: str = None) -> Chroma:
    """
    Returns a new ChromaDB vector store instance for the given collection.
    Each session gets its own isolated collection.
    """

    if collection_name is None:
        collection_name = settings.chroma_collection_name

    logger.info(
        f"Connecting to ChromaDB collection: "
        f"{collection_name}"
    )

    client = chromadb.PersistentClient(
        path = str(settings.chroma_persist_path),
        settings = ChromaSettings(anonymized_telemetry = False),
    )
    return Chroma(
        client = client,
        collection_name = collection_name,
        embedding_function = get_embeddings(),
    )

def add_chunks_to_store(chunks: List[Document], collection_name: str = None) -> List:
    """
    Embed chunks and store them in ChromaDB.
    Returns the list of IDs assigned to each chunk.
    """
    store = get_vector_store(collection_name = collection_name)

    logger.info(f"Adding {len(chunks)} chunks to vector store...")
    ids = store.add_documents(chunks)
    logger.info(f"Successfully stored {len(ids)} chunks")

    return ids

def similarity_search(
        query: str,
        k: int = None,
        collection_name: str = None,
) -> List:
    """
    Find the k most semantically similar chunks to the query.
    """
    k = k or settings.retrieval_top_k
    store = get_vector_store(collection_name = collection_name)

    results = store.similarity_search_with_relevance_scores(
        query = query,
        k = k,
    )

    documents = []
    for doc, score in results:
        doc.metadata["similarity_score"] = round(score, 4)
        documents.append(doc)

    logger.info(
        f"Retrieved {len(documents)} chunks for query: "
        f"{query[:50]}..."
    )

    return documents

def hybrid_search(
        query: str,
        k: int = None,
        collection_name: str = None,
        alpha: float = 0.5,
) -> List:
    """
    Hybrid search combining dense vector search (ChromaDB) and sparse
    keyword search (BM25). Results are combined using Reciprocal Rank Fusion.

    alpha controls the blend:
    - alpha=1.0: pure vector search
    - alpha=0.0: pure BM25
    - alpha=0.5: equal blend (default)

    RRF score = alpha * (1/(k + dense_rerank)) + (1 - alpha) * (1/(k + sparse_rank))
    """
    from rank_bm25 import BM25Okapi

    k = k or settings.retrieval_top_k
    
    # step 1: Dense retrieval - get all chunks from the collection    
    store = get_vector_store(collection_name = collection_name)
    collection = store._collection
    all_results = collection.get()

    if not all_results["documents"]:
        return []
    
    all_texts = all_results["documents"]
    all_metadata = all_results["metadatas"]

    # step 2: BM25 sparse retrieval
    tokenised = [text.lower().split() for text in all_texts]
    bm25 = BM25Okapi(tokenised)
    bm25_scores = bm25.get_scores(query.lower().split())

    # rank by BM25 score
    bm25_ranked = sorted(
        range(len(all_texts)),
        key = lambda i: bm25_scores[i],
        reverse = True,
    )
    bm25_rank = {idx: rank for rank, idx in enumerate(bm25_ranked)}

    # step 3: dense retrieval - get top k by vector similarity
    dense_results = similarity_search(query, k = len(all_texts), collection_name = collection_name)

    # map page_content to dense rank
    dense_rank = {doc.page_content: rank for rank, doc in enumerate(dense_results)}

    # step 4: reciprocal rank fusion
    rrf_k = 60 # RRF constant, standard value
    scores = []
    for i, (text, metadata) in enumerate(zip(all_texts, all_metadata)):
        d_rank = dense_rank.get(text, len(all_texts))
        b_rank = bm25_rank.get(i, len(all_texts))
        rrf_score = (
            alpha * (1 / (rrf_k + d_rank)) + (1 - alpha) * (1 / (rrf_k + b_rank))
        )
        scores.append((rrf_score, text, metadata))
    
    # sort by RRF score and take top k
    scores.sort(reverse = True, key = lambda x: x[0])
    top = scores[:k]
    
    # results is a list of (Document, score) tuples
    # Add the score into each document's metadata
    documents = []
    for rrf_score, text, metadata in top:
        doc = Document(
            page_content = text,
            metadata = {
                **metadata,
                "similarity_score": round(rrf_score, 6),
            }
        )
        documents.append(doc)

    logger.info(
        f"Hybrid search retrieved {len(documents)} chunks for query: "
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