from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    env: str = "development"
    log_level: str = "INFO"
    api_host: str = "0.0.0.0"
    api_port: int = 8000

    database_url: str = "postgresql+psycopg://jobcopilot:jobcopilot@db:5432/jobcopilot"

    llm_provider: Literal["anthropic", "ollama"] = "ollama"
    llm_model_parsing: str = "gemma4:e2b"
    llm_model_generation: str = "gemma4:e2b"
    anthropic_api_key: str = ""
    ollama_base_url: str = "http://host.docker.internal:11434"

    embedding_provider: Literal["openai", "voyage", "local"] = "local"
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-mpnet-base-v2"
    embedding_dim: int = 768
    openai_api_key: str = ""
    voyage_api_key: str = ""

    gmail_credentials_path: str = "./secrets/gmail_credentials.json"
    gmail_token_path: str = "./secrets/gmail_token.json"
    # Gate 6 explicitly requires sending to the user's own test inbox, not a real
    # company — most ATS applications happen through apply_url, not raw email.
    test_recipient_email: str = ""

    match_top_k: int = 20
    match_min_score: int = 60
    follow_up_after_days: int = 5

    fetch_delay_seconds: float = 1.0


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
