from fastapi import APIRouter

router = APIRouter()

@router.get("/query/health")
async def query_health():
    return {"status": "query router online"}