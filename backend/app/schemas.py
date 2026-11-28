"""Public API and internal LLM data contracts."""

from enum import Enum
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

AnswerText = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=4_000,
        strict=True,
    ),
]
QuestionText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=2_000, strict=True),
]
KeyPointText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=300, strict=True),
]
MessageText = Annotated[
    str,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=300, strict=True),
]


class StrictModel(BaseModel):
    """Reject undeclared fields so malformed LLM payloads cannot pass silently."""

    model_config = ConfigDict(extra="forbid")


class QuestionRequest(StrictModel):
    """Payload accepted from the web client."""

    question: QuestionText = Field(description="用户提交的问题，去除首尾空格后不能为空")

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={"examples": [{"question": "异步请求有什么优点？"}]},
    )


class MockLLMRequest(StrictModel):
    """Payload sent by the backend to the simulated LLM endpoint."""

    question: QuestionText
    format_retry: bool = False


class StructuredAnswer(StrictModel):
    """Exact JSON shape expected from the simulated LLM."""

    answer: AnswerText = Field(description="对用户问题的简洁回答，最多 4,000 个字符")
    key_points: list[KeyPointText] = Field(
        max_length=5,
        description="必填，最多五条要点；没有要点时必须显式返回空数组",
    )

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "answer": "异步请求可以避免等待 I/O 时阻塞事件循环。",
                    "key_points": ["提高并发能力", "改善资源利用率"],
                }
            ]
        },
    )


class AnswerStatus(str, Enum):
    SUCCESS = "success"
    FALLBACK = "fallback"


class QuestionResponse(StrictModel):
    """Stable public response returned for both normal and fallback outcomes."""

    status: AnswerStatus
    result: StructuredAnswer
    message: MessageText | None = Field(
        default=None,
        description="正常结果为 null；兜底结果为最多 300 个字符的用户提示",
    )

    @model_validator(mode="after")
    def validate_status_message(self) -> Self:
        if self.status is AnswerStatus.SUCCESS and self.message is not None:
            raise ValueError("success response message must be null")
        if self.status is AnswerStatus.FALLBACK and self.message is None:
            raise ValueError("fallback response requires a non-empty message")
        return self

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "status": "success",
                    "result": {
                        "answer": "异步请求可以避免等待 I/O 时阻塞事件循环。",
                        "key_points": ["提高并发能力", "改善资源利用率"],
                    },
                    "message": None,
                },
                {
                    "status": "fallback",
                    "result": {
                        "answer": "暂时无法生成可靠回答，请稍后重试。",
                        "key_points": [],
                    },
                    "message": "模型返回格式暂时不可用",
                },
            ]
        },
    )
