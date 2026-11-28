import type { QuestionRequest, QuestionResponse } from "../types/api";

const apiBaseUrl = (
  import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000"
).replace(/\/$/, "");

function isQuestionResponse(value: unknown): value is QuestionResponse {
  if (typeof value !== "object" || value === null) return false;

  const response = value as Record<string, unknown>;
  const result = response.result;

  if (response.status !== "success" && response.status !== "fallback") {
    return false;
  }
  if (typeof result !== "object" || result === null) return false;

  const structuredResult = result as Record<string, unknown>;
  if (
    typeof structuredResult.answer !== "string" ||
    !Array.isArray(structuredResult.key_points) ||
    !structuredResult.key_points.every((item) => typeof item === "string")
  ) {
    return false;
  }

  return response.status === "success"
    ? response.message === null
    : typeof response.message === "string";
}

export async function askQuestion(
  payload: QuestionRequest,
): Promise<QuestionResponse> {
  let response: Response;
  try {
    response = await fetch(`${apiBaseUrl}/api/questions`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
  } catch {
    throw new Error("无法连接到后端服务。");
  }

  if (!response.ok) {
    throw new Error(`接口请求失败（${response.status}）`);
  }

  const data: unknown = await response.json();
  if (!isQuestionResponse(data)) {
    throw new Error("接口返回了无法识别的数据格式");
  }

  return data;
}
