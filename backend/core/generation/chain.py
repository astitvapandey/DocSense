import time
from typing import List
from loguru import logger
from langchain.schema import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough

from backend.core.generation.llm import get_llm
from backend.core.generation.prompts import RAG_PROMPT
from backend.core.retrieval.vector_store import hybrid_search
from backend.core.retrieval.reranker import rerank
from backend.core.config import settings
from backend.mlops.tracking import log_query_run

def format_context(documents: List[Document]) -> str:
    """
    Format retrieved documents into a single context string that gets injected into the prompt.
    """
    sections = []
    for i, doc in enumerate(documents):
        filename = doc.metadata.get("filename", "unknown")
        score = doc.metadata.get("rerank_score",
                                 doc.metadata.get("similarity_score", 0))
        sections.append(
            f"[Source {i+1}: {filename} | relevance: {score:.3f}]\n"
            f"{doc.page_content}"
        )
    return "\n\n---\n\n".join(sections)


def query(
        question: str,
        top_k: int = None,
        top_n: int = None,
        provider: str = None,
        session_id: str = None,
) -> dict:
    """
    Full RAG pipeline:
    1. Embed the question
    2. Retrieve similar chunks from ChromaDB
    3. Rerank with cross-encoder
    4. Format context
    5. Generate answer with Mistral
    6. Return answer + sources + metadata
    """
    start = time.time()
    top_k = top_k or settings.retrieval_top_k
    top_n = top_n or settings.rerank_top_n

    logger.info(f"Processing query: '{question[:80]}'")

    # step 1 + 2: Retrieval
    retrieved_chunks = hybrid_search(question, k = top_k, collection_name = session_id)

    # step 3: Rerank
    reranked_chunks = rerank(question, retrieved_chunks, top_n = top_n)

    # step 4: Format context
    context = format_context(reranked_chunks)

    # step 5: Generate
    llm = get_llm(provider = provider)
    chain = RAG_PROMPT | llm | StrOutputParser()

    answer = chain.invoke({
        "context": context,
        "question": question,
    })

    latency_ms = (time.time() - start) * 1000

    # Build sources list for the response
    sources = [
        {
            "filename": doc.metadata.get("filename", "unknown"),
            "chunk_index": doc.metadata.get("chunk_index", 0),
            "rerank_score": doc.metadata.get("rerank_score", 0),
            "preview": doc.page_content,
            "chunk_size": doc.metadata.get("chunk_size", settings.chunk_size),
            "chunk_overlap": doc.metadata.get("chunk_overlap", settings.chunk_overlap),
        }
        for doc in reranked_chunks
    ]

    logger.info(
        f"Query complete in {latency_ms:.0f}ms | "
        f"retrieved = {len(retrieved_chunks)} | "
        f"reranked = {len(reranked_chunks)}"
    )

    metadata = {
            "latency_ms": round(latency_ms, 2),
            "chunks_retrieved": len(retrieved_chunks),
            "chunks_after_rerank": len(reranked_chunks),
            "llm_model": provider or settings.llm_model,
            "embedding_model": settings.embedding_model,
            "chunk_size": sources[0]["chunk_size"] if sources else settings.chunk_size,
            "chunk_overlap": sources[0]["chunk_overlap"] if sources else settings.chunk_overlap,
        }

    # Log to MLflow
    try:
        log_query_run(
            question = question,
            answer = answer,
            sources = sources,
            metadata = metadata,
        )
    except Exception as e:
        logger.warning(f"MLflow logging failed: {e}")

    return {
        "question": question,
        "answer": answer,
        "sources": sources,
        "metadata": metadata,
    }