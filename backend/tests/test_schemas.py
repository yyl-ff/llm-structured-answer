import pytest
from pydantic import ValidationError

from app.schemas import (
    AnswerStatus,
    QuestionRequest,
    QuestionResponse,
    StructuredAnswer,
)


def test_question_is_trimmed() -> None:
    request = QuestionRequest(question="  什么是 FastAPI？  ")

    assert request.question == "什么是 FastAPI？"


def test_blank_question_is_rejected() -> None:
    with pytest.raises(ValidationError):
        QuestionRequest(question="   ")


def test_llm_contract_rejects_unknown_fields() -> None:
    with pytest.raises(ValidationError):
        StructuredAnswer.model_validate(
            {"answer": "有效回答", "key_points": [], "unexpected": True}
        )


def test_llm_contract_requires_key_points() -> None:
    with pytest.raises(ValidationError):
        StructuredAnswer.model_validate({"answer": "有效回答"})


def test_llm_contract_rejects_oversized_answer() -> None:
    with pytest.raises(ValidationError):
        StructuredAnswer(answer="答" * 4_001, key_points=[])


def test_success_response_requires_null_message() -> None:
    with pytest.raises(ValidationError):
        QuestionResponse(
            status=AnswerStatus.SUCCESS,
            result=StructuredAnswer(answer="有效回答", key_points=[]),
            message="不应存在",
        )


def test_fallback_response_requires_message() -> None:
    with pytest.raises(ValidationError):
        QuestionResponse(
            status=AnswerStatus.FALLBACK,
            result=StructuredAnswer(answer="请稍后重试", key_points=[]),
            message=None,
        )


def test_fallback_response_rejects_oversized_message() -> None:
    with pytest.raises(ValidationError):
        QuestionResponse(
            status=AnswerStatus.FALLBACK,
            result=StructuredAnswer(answer="请稍后重试", key_points=[]),
            message="提示" * 151,
        )


def test_fallback_response_is_valid() -> None:
    response = QuestionResponse(
        status=AnswerStatus.FALLBACK,
        result=StructuredAnswer(
            answer="暂时无法生成可靠回答，请稍后重试。",
            key_points=[],
        ),
        message="模型返回格式暂时不可用",
    )

    assert response.status is AnswerStatus.FALLBACK
    assert response.result.key_points == []
