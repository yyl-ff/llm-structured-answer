from collections.abc import AsyncIterator

import pytest
from fastapi.testclient import TestClient

from app.dependencies import get_llm_service
from app.main import app
from app.schemas import AnswerStatus, QuestionResponse, StructuredAnswer


class FakeLLMService:
    async def answer_question(self, question: str) -> QuestionResponse:
        return QuestionResponse(
            status=AnswerStatus.SUCCESS,
            result=StructuredAnswer(answer=f"收到：{question}", key_points=[]),
            message=None,
        )


async def fake_service_dependency() -> AsyncIterator[FakeLLMService]:
    yield FakeLLMService()


def test_questions_endpoint() -> None:
    app.dependency_overrides[get_llm_service] = fake_service_dependency
    try:
        with TestClient(app) as client:
            response = client.post("/api/questions", json={"question": "测试问题"})
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {
        "status": "success",
        "result": {"answer": "收到：测试问题", "key_points": []},
        "message": None,
    }


def test_questions_endpoint_rejects_blank_question() -> None:
    with TestClient(app) as client:
        response = client.post("/api/questions", json={"question": "   "})

    assert response.status_code == 422


@pytest.mark.parametrize(
    "origin",
    ["http://localhost:5173", "http://127.0.0.1:5173"],
)
def test_cors_allows_local_frontend_origins(origin: str) -> None:
    with TestClient(app) as client:
        response = client.get("/api/health", headers={"Origin": origin})

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == origin
