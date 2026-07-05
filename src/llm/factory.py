from src.config import Settings
from src.core.ports import LLMClient
from src.llm.ollama_client import OllamaClient


def get_llm_client(settings: Settings) -> LLMClient:
    if settings.llm_provider == "ollama":
        return OllamaClient(base_url=settings.ollama_base_url)
    raise ValueError(f"LLM provider not implemented: {settings.llm_provider}")
