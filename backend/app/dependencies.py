from fastapi import Request

from app.config import get_settings
from app.services.llm import LLMService


def get_llm_service(request: Request) -> LLMService:
    settings = get_settings()
    return LLMService(
        client=request.app.state.http_client,
        api_url=settings.llm_api_url,
        timeout_seconds=settings.llm_timeout_seconds,
        network_max_attempts=settings.llm_network_max_attempts,
        retry_backoff_seconds=settings.llm_retry_backoff_seconds,
    )
