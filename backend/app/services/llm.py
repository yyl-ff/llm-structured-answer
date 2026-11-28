"""Asynchronous LLM calls, network retries, validation, and fallback handling."""

import asyncio
import logging
from typing import Any

import httpx
from pydantic import ValidationError

from app.schemas import AnswerStatus, QuestionResponse, StructuredAnswer

logger = logging.getLogger(__name__)

RETRYABLE_STATUS_CODES = {408, 429, 500, 502, 503, 504}
FALLBACK_ANSWER = "暂时无法生成可靠回答，请稍后重试。"


class LLMUnavailableError(Exception):
    """Raised after a request cannot obtain an upstream response."""


class LLMService:
    def __init__(
        self,
        client: httpx.AsyncClient,
        api_url: str,
        timeout_seconds: float,
        network_max_attempts: int,
        retry_backoff_seconds: float,
    ) -> None:
        self._client = client
        self._api_url = api_url
        self._timeout = httpx.Timeout(timeout_seconds)
        self._network_max_attempts = network_max_attempts
        self._retry_backoff_seconds = retry_backoff_seconds

    async def answer_question(self, question: str) -> QuestionResponse:
        """Return a validated answer, retrying invalid model data exactly once."""

        for format_attempt in range(2):
            try:
                payload = await self._request_llm(
                    question=question,
                    format_retry=format_attempt == 1,
                )
            except LLMUnavailableError:
                logger.warning("LLM request failed after network retries")
                return self._fallback("模型服务暂时不可用")

            try:
                result = StructuredAnswer.model_validate(payload)
            except ValidationError:
                logger.info(
                    "LLM returned invalid structured data on format attempt %s",
                    format_attempt + 1,
                )
                if format_attempt == 0:
                    continue
                return self._fallback("模型返回格式暂时不可用")

            return QuestionResponse(
                status=AnswerStatus.SUCCESS,
                result=result,
                message=None,
            )

        raise RuntimeError("unreachable format retry state")

    async def _request_llm(self, question: str, format_retry: bool) -> Any:
        last_error: Exception | None = None

        for network_attempt in range(1, self._network_max_attempts + 1):
            try:
                response = await self._client.post(
                    self._api_url,
                    json={"question": question, "format_retry": format_retry},
                    timeout=self._timeout,
                )

                if (
                    response.status_code in RETRYABLE_STATUS_CODES
                    and network_attempt < self._network_max_attempts
                ):
                    await self._wait_before_retry(network_attempt)
                    continue

                response.raise_for_status()
                try:
                    return response.json()
                except ValueError:
                    return response.text
            except httpx.RequestError as exc:
                last_error = exc
                if network_attempt == self._network_max_attempts:
                    break
                await self._wait_before_retry(network_attempt)
            except httpx.HTTPStatusError as exc:
                last_error = exc
                break

        raise LLMUnavailableError from last_error

    async def _wait_before_retry(self, network_attempt: int) -> None:
        delay = self._retry_backoff_seconds * (2 ** (network_attempt - 1))
        if delay > 0:
            await asyncio.sleep(delay)

    @staticmethod
    def _fallback(message: str) -> QuestionResponse:
        return QuestionResponse(
            status=AnswerStatus.FALLBACK,
            result=StructuredAnswer(answer=FALLBACK_ANSWER, key_points=[]),
            message=message,
        )
