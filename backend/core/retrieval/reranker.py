from typing import List
from loguru import logger
from langchain.schema import Document
from flashrank import Ranker, RerankRequest

from backend.core.config import settings

# load the reranker model once at module level
# FlashRank uses a small cross-encoder model that runs locally
_ranker = Ranker(model_name = "ms-marco-MultiBERT-L-12")

def rerank(
        query: str,
        documents: List[Document],
        top_n: int = None,
        min_score: float = 0.01,
) -> List[Document]:
    """
    Rerank retrieved documents using a cross-encoder model.

    Bi-encoder retrieval (ChromaDB) embeds query and documents separately and compares vectors. Fast but less accurate.

    Cross-encoder reranking (FlashRank) sees query AND document together, models theirs interaction directly. Slower but significantly more accurate for relevance scoring.

    Typical pattern: retrieve top 10 with ChromaDB, rerank to top 4 with FlashRank.
    """
    top_n = top_n or settings.rerank_top_n

    if not documents:
        return []
    
    # FlashRank expects a list of dicts with 'text' and 'meta' keys
    passages = [
        {
            "text": doc.page_content,
            "meta": doc.metadata,
        }
        for doc in documents
    ]

    rerank_request = RerankRequest(
        query = query,
        passages = passages,
    )

    results = _ranker.rerank(rerank_request)

    # take top_n results and convert back to Documents
    reranked_docs = []
    for result in results[:top_n]:
        score = round(result.get("score", 0), 4)
        if score < min_score:
            continue
        doc = Document(
            page_content = result.get("text", ""),
            metadata = {
                **result.get("meta", {}),
                "rerank_score": score,
            }
        )
        reranked_docs.append(doc)

    logger.info(
        f"Reranksed {len(documents)} -> {len(reranked_docs)} chunks "
        f"for query: '{query[:50]}'"
    )

    return reranked_docs