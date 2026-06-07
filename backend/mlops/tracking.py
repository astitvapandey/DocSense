import mlflow
from loguru import logger
from backend.core.config import settings

def setup_mlflow():
    """
    Configure MLflow tracking URI and experiment.
    Called once at application startup.
    """
    mlflow.set_tracking_uri(settings.mlflow_tracking_uri)
    mlflow.set_experiment(settings.mlflow_experiment_name)
    logger.info(
        f"MLflow tracking configured: "
        f"{settings.mlflow_tracking_uri} | "
        f"experiment: {settings.mlflow_experiment_name}"
    )

def log_query_run(
        question: str,
        answer: str,
        sources: list,
        metadata: dict,
) -> str:
    """
    Log a single RAG query as an MLflow run.
    Returns the run ID for reference.

    Each run captures:
    - Parameters: the RAG configuration used
    - Metrics: latency, number of chunks
    - Tags: the question and answer for human review
    """
    with mlflow.start_run() as run:
        # Parameters - the configuration that produced this result
        mlflow.log_params({
            "llm_model": metadata.get("llm_model", "unknown"),
            "embedding_model": metadata.get("embedding_model", "unknown"),
            "chunks_retrieved": metadata.get("chunks_retrieved", 0),
            "chunks_after_rerank": metadata.get("chunks_after_rerank", 0),
            "chunk_size": metadata.get("chunk_size", settings.chunk_size),
            "chunk_overlap": metadata.get("chunk_overlap", settings.chunk_overlap),
            "retrieval_top_k": settings.retrieval_top_k,
            "rerank_top_n": settings.rerank_top_n,
        })

        # Metrics - numbers we can plot and compare over time
        mlflow.log_metrics({
            "latency_ms": metadata.get("latency_ms", 0),
            "num_sources": len(sources),
            "avg_rerank_score": sum(
                s.get("rerank_score", 0) for s in sources
            ) / len(sources) if sources else 0,
            "top_source_score": sources[0].get("rerank_score", 0) if sources else 0,
        })

        # Tags - text data for human review in the UI
        mlflow.set_tags({
            "question": question[:250],
            "answer_preview": answer[:250],
            "top_source": sources[0].get("filename", "none") if sources else "none",
        })

        run_id = run.info.run_id
        logger.info(f"MLflow run logged: {run_id}")
        return run_id