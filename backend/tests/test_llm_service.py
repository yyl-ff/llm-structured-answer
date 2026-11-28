import httpx
import pytest

from app.schemas import AnswerStatus
from app.services.llm import LLMService


def make_service(
    handler: httpx.MockTransport,
    *,
    network_max_attempts: int = 2,
) -> tuple[LLMService, httpx.AsyncClient]:
    client = httpx.AsyncClient(transport=handler)
    service = LLMService(
        client=client,
        api_url="https://llm.test/generate",
        timeout_seconds=1,
        network_max_attempts=network_max_attempts,
        retry_backoff_seconds=0,
    )
    return service, client


@pytest.mark.asyncio
async def test_valid_payload_returns_success() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(
            200,
            json={"answer": "有效回答", "key_points": ["要点一"]},
        )

    service, client = make_service(httpx.MockTransport(handler))
    async with client:
        response = await service.answer_question("测试问题")

    assert response.status is AnswerStatus.SUCCESS
    assert response.result.answer == "有效回答"
    assert calls == 1


@pytest.mark.asyncio
async def test_invalid_payload_is_retried_once_then_succeeds() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(200, json={"text": "错误结构"})
        return httpx.Response(200, json={"answer": "修复后的回答", "key_points": []})

    service, client = make_service(httpx.MockTransport(handler))
    async with client:
        response = await service.answer_question("测试问题")

    assert response.status is AnswerStatus.SUCCESS
    assert response.result.answer == "修复后的回答"
    assert calls == 2


@pytest.mark.asyncio
async def test_two_invalid_payloads_return_fallback() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return httpx.Response(200, json={"text": "错误结构"})

    service, client = make_service(httpx.MockTransport(handler))
    async with client:
        response = await service.answer_question("测试问题")

    assert response.status is AnswerStatus.FALLBACK
    assert response.message == "模型返回格式暂时不可用"
    assert calls == 2


@pytest.mark.asyncio
async def test_network_timeout_retries_then_returns_fallback() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        raise httpx.ReadTimeout("模拟超时", request=request)

    service, client = make_service(
        httpx.MockTransport(handler),
        network_max_attempts=2,
    )
    async with client:
        response = await service.answer_question("测试问题")

    assert response.status is AnswerStatus.FALLBACK
    assert response.message == "模型服务暂时不可用"
    assert calls == 2
