from fastapi import APIRouter

router = APIRouter()

@router.get("/ingest/health")
async def ingest_health():
    return {"status": "ingest router online"}