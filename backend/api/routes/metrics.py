from fastapi import APIRouter

router = APIRouter()

@router.get("/metrics/health")
async def metrics_health():
    return {"status": "metrics router online"}