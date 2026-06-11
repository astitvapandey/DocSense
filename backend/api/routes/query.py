from fastapi import APIRouter, HTTPException
from loguru import logger

from backend.core.generation.chain import query as rag_query
from backend.api.models.schemas import QueryRequest, QueryResponse

router = APIRouter()

@router.post("/query", response_model = QueryResponse)
async def query_documents(request: QueryRequest):
    """
    Query the document collection using RAG.
    Returns an answer grounded in the ingested document, with source citations.
    """
    if not request.question.strip():
        raise HTTPException(
            status_code = 400,
            detail = "Question cannot be empty"
        )
    
    try:
        logger.info(f"Query received: '{request.question[:80]}'")

        result = rag_query(
            question = request.question,
            top_k = request.top_k,
            top_n = request.top_n,
            provider = request.provider,
            session_id = request.session_id,
        )

        return QueryResponse(**result)
    
    except Exception as e:
        logger.error(f"Query failed: {e}")
        raise HTTPException(
            status_code = 500,
            detail = f"Query failed: {str(e)}"
        )