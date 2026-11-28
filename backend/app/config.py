from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "LLM Structured Answer API"
    frontend_origin: str = "http://localhost:5173"
    frontend_alternate_origin: str = "http://127.0.0.1:5173"
    llm_api_url: str = "http://localhost:8000/api/mock-llm"
    llm_timeout_seconds: float = Field(default=10.0, gt=0, le=60)
    llm_network_max_attempts: int = Field(default=2, ge=1, le=5)
    llm_retry_backoff_seconds: float = Field(default=0.2, ge=0, le=5)
    mock_llm_mode: Literal["success", "invalid_once", "always_invalid"] = "success"

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
