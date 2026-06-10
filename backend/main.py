from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from loguru import logger

from backend.core.config import settings
from backend.database.logger import init_db
from backend.mlops.tracking import setup_mlflow

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("DocSense backend starting up...")
    await init_db()
    logger.info("Database initialised")

    setup_mlflow()

    import httpx
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{settings.ollama_base_url}/api/tags",
                timeout = 5.0
            )
            models = [m["name"] for m in response.json().get("models", [])]
            logger.info(f"Ollama connected. Available models: {models}")
    except Exception as e:
        logger.warning(f"Ollama not reachable: {e}")
    
    yield

    logger.info("DocSense backend shutting down...")

app = FastAPI(
    title = "DocSense API",
    description = "Production-grade RAG system for technical documentation",
    version = "1.0.0",
    lifespan = lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins = [
        "http://localhost:5173",
        "http://localhost:3000",
    ],
    allow_credentials = True,
    allow_methods = ["*"],
    allow_headers = ["*"],
)

from backend.api.routes import ingest, query, metrics

app.include_router(ingest.router, prefix = "/api/v1", tags = ["ingestion"])
app.include_router(query.router, prefix = "/api/v1", tags = ["query"])
app.include_router(metrics.router, prefix = "/api/v1", tags = ["metrics"])


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "version": "1.0.0",
        "llm_model": settings.llm_model,
        "embedding_model": settings.embedding_model,
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host = settings.backend_host,
        port = settings.backend_port,
        reload = True,
        reload_dirs = ["backend"],
        log_level = settings.log_level.lower(),
    )
    