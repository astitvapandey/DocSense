from pydantic_settings import BaseSettings
from pydantic import Field
from functools import lru_cache
from pathlib import Path

ROOT_DIR = Path(__file__).parent.parent.parent

class Settings(BaseSettings):

    # LLM
    ollama_base_url: str = Field(default="http://localhost:11434")
    llm_model: str = Field(default="mistral")
    embedding_model: str = Field(default="nomic-embed-text")

    # RAG
    chunk_size: int = Field(default=512)
    chunk_overlap: int = Field(default=64)
    retrieval_top_k: int = Field(default=20)
    rerank_top_n: int = Field(default=4)
    vision_chunk_size: int = Field(default=1024)
    vision_chunk_overlap: int = Field(default=200)

    # ChromaDB
    chroma_persist_dir: str = Field(default="./chroma_db")
    chroma_collection_name: str = Field(default="docsense")

    # MLflow
    mlflow_tracking_uri: str = Field(default="http://localhost:5001")
    mlflow_experiment_name: str = Field(default="docsense-rag")

    # Backend
    backend_host: str = Field(default="0.0.0.0")
    backend_port: int = Field(default=8000)
    log_level: str = Field(default="INFO")

    # Database
    database_url: str = Field(default="sqlite+aiosqlite:///./docsense.db")

    # API Keys - set in .env
    google_api_key: str = Field(default="")

    @property
    def chroma_persist_path(self) -> Path:
        return ROOT_DIR / self.chroma_persist_dir
    
    @property
    def documents_dir(self) -> Path:
        return ROOT_DIR / "data" / "documents"
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False

@lru_cache()
def get_settings() -> Settings:
    return Settings()

settings = get_settings()

