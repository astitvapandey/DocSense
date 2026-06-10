from functools import lru_cache
from loguru import logger
from langchain_ollama import ChatOllama
from langchain_google_genai import ChatGoogleGenerativeAI

from backend.core.config import settings

def get_llm(provider: str = None):
    """
    Returns an LLM instance for the specified provider
    ChatOllama wraps Ollama's API in LangChain's chat model interface.

    Supported providers:
    - "mistral" or "ollama": local Mistral via Ollama
    - "gemini": Google Gemini via API
    """
    if provider is None:
        provider = settings.llm_model

    if provider in {"mistral", "ollama"} or provider.startswith("mistral"):
        logger.info(f"Initialising LLM: Ollama/{settings.llm_model}")
        return ChatOllama(
            model = settings.llm_model,
            base_url = settings.ollama_base_url,
            temperature = 0.1,
        )
    
    elif provider.startswith("gemini"):
        if not settings.google_api_key:
            raise ValueError(
                "GOOGLE_API_KEY not set in .env - "
                "get a free key at aistudio.google.com"
            )
        logger.info(f"Initialising LLM: Google/{provider}")
        return ChatGoogleGenerativeAI(
            model=provider,
            google_api_key = settings.google_api_key,
        )
    
    else:
        raise ValueError(
            f"Unknown provider: {provider}. "
            f"Supported: 'mistral' (local), or any Gemini model string "
            f"e.g. 'gemini-2.5-flash', 'gemini-2.5-pro', 'gemini-3.5-flash'"
        )