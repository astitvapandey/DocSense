from functools import lru_cache
from loguru import logger
from langchain_ollama import ChatOllama

from backend.core.config import settings

@lru_cache()
def get_llm() -> ChatOllama:
    """
    Returns a cached ChatOllama instance.
    ChatOllama wraps Ollama's API in LangChain's chat model interface.
    """

    logger.info(f"Initialising LLM: {settings.llm_model}")
    return ChatOllama(
        model = settings.llm_model,
        base_url = settings.ollama_base_url,
        temperature = 0.1,
    )