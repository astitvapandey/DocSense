from fastapi import APIRouter, HTTPException
from loguru import logger

from backend.core.retrieval.vector_store import get_collection_stats
from backend.api.models.schemas import CollectionStats

router = APIRouter()

@router.get("/metrics/stats", response_model = CollectionStats)
async def get_stats():
    """
    Returns statistics about the current vector store collection.
    Used by the monitoring dashboard.
    """
    try:
        stats = get_collection_stats()
        return CollectionStats(**stats)
    except Exception as e:
        logger.error(f"Failed to get status: {e}")
        raise HTTPException(
            status_code = 500,
            detail = f"Failed to get stats: {str(e)}"
        )