from pydantic import BaseModel
from typing import List, Optional

class IngestResponse(BaseModel):
    filename: str
    pages_loaded: int
    chunks_created: int
    chunks_stored: int
    latency_ms: float
    status: str

class QueryRequest(BaseModel):
    question: str
    top_k: Optional[int] = None
    top_n: Optional[int] = None
    provider: Optional[str] = None
    session_id: Optional[str] = None

class SourceDocument(BaseModel):
    filename: str
    chunk_index: int
    rerank_score: float
    preview: str

class QueryResponse(BaseModel):
    question: str
    answer: str
    sources: List[SourceDocument]
    metadata: dict

class CollectionStats(BaseModel):
    collection_name: str
    total_chunks: int
    embedding_model: str
    persist_directory: str

class FeedbackRequest(BaseModel):
    query_id: str
    feedback: int # 1 = thumbs up, -1 = thumbs down