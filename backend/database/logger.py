from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy import Column, String, Float, Integer, DateTime, Text, JSON
from datetime import datetime, timezone
import uuid

from backend.core.config import settings

Base = declarative_base()

engine = create_async_engine(
    settings.database_url,
    echo = False,
)

AsyncSessionLocal = sessionmaker(
    engine,
    class_ = AsyncSession,
    expire_on_commit = False,
)

class QueryLog(Base):
    __tablename__ = "query_logs"

    id = Column(String, primary_key = True, default = lambda: str(uuid.uuid4()))
    timestamp = Column(DateTime, default = datetime.now(timezone.utc), index = True)
    query = Column(Text, nullable = False)
    response = Column(Text, nullable = False)
    sources = Column(JSON)
    retrieval_scores = Column(JSON)
    rerank_scores = Column(JSON)
    latency_ms = Column(Float)
    num_chunks_retrieved = Column(Integer)
    num_chunks_after_rerank = Column(Integer)
    llm_model = Column(String)
    embedding_model = Column(String)
    chunk_size = Column(Integer)
    feedback = Column(Integer, nullable = True)

class IngestLog(Base):
    __tablename__ = "ingest_logs"

    id = Column(String, primary_key = True, default = lambda: str(uuid.uuid4()))
    timestamp = Column(DateTime, default = datetime.now(timezone.utc), index = True)
    filename = Column(String, nullable = False)
    num_chunks = Column(Integer)
    chunk_size = Column(Integer)
    chunk_overlap = Column(Integer)
    embedding_model = Column(String)
    latency_ms = Column(Float)
    status = Column(String)
    error_message = Column(Text, nullable = True)

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise