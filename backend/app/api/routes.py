from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from app.config import Settings, get_settings
from app.dependencies import get_llm_service
from app.schemas import MockLLMRequest, QuestionRequest, QuestionResponse
from app.services.llm import LLMService

router = APIRouter()


@router.get("/health", tags=["system"])
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


@router.post("/questions", response_model=QuestionResponse, tags=["questions"])
async def ask_question(
    payload: QuestionRequest,
    llm_service: LLMService = Depends(get_llm_service),
) -> QuestionResponse:
    return await llm_service.answer_question(payload.question)


@router.post("/mock-llm", tags=["mock"])
async def mock_llm(
    payload: MockLLMRequest,
    settings: Settings = Depends(get_settings),
) -> JSONResponse:
    """Deterministic simulated LLM used for local development and demonstrations."""

    if settings.mock_llm_mode == "always_invalid":
        return JSONResponse({"text": "这不是约定的结构"})

    if settings.mock_llm_mode == "invalid_once" and not payload.format_retry:
        return JSONResponse({"text": "首次返回无效结构"})

    return JSONResponse(
        {
            "answer": f"这是对“{payload.question}”的模拟回答。",
            "key_points": ["响应来自模拟 LLM API", "返回内容符合结构化数据契约"],
        }
    )
