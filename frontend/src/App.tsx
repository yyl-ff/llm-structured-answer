import { type FormEvent, useState } from "react";

import { askQuestion } from "./lib/api";
import type { QuestionResponse } from "./types/api";

const MAX_QUESTION_LENGTH = 2_000;

function App() {
  const [question, setQuestion] = useState("");
  const [submittedQuestion, setSubmittedQuestion] = useState("");
  const [response, setResponse] = useState<QuestionResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const trimmedQuestion = question.trim();
  const canSubmit = trimmedQuestion.length > 0 && !isLoading;

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!canSubmit) return;

    setIsLoading(true);
    setError(null);
    setResponse(null);
    setSubmittedQuestion(trimmedQuestion);

    try {
      const result = await askQuestion({ question: trimmedQuestion });
      setResponse(result);
    } catch (requestError) {
      setError(
        requestError instanceof Error
          ? requestError.message
          : "请求没有成功，请稍后重试。",
      );
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <div className="min-h-screen text-slate-950">
      <header className="border-b border-slate-200/80 bg-white/80 backdrop-blur-xl">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-5 py-4 sm:px-8">
          <div className="flex items-center gap-3">
            <div className="grid size-9 place-items-center rounded-xl bg-slate-950 text-sm font-bold text-white shadow-sm">
              AI
            </div>
            <div>
              <p className="text-sm font-bold tracking-tight">Structured Answer</p>
              <p className="text-xs text-slate-500">FastAPI · React</p>
            </div>
          </div>
          <span className="rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-semibold text-emerald-700">
            结构化输出
          </span>
        </div>
      </header>

      <main className="mx-auto grid max-w-6xl gap-12 px-5 py-12 sm:px-8 sm:py-16 lg:grid-cols-[0.8fr_1.2fr] lg:items-start lg:gap-20 lg:py-24">
        <section className="pt-2 lg:sticky lg:top-12">
          <p className="mb-5 text-xs font-bold tracking-[0.22em] text-teal-700 uppercase">
            Reliable by design
          </p>
          <h1 className="max-w-lg text-4xl leading-[1.08] font-bold tracking-[-0.04em] text-balance sm:text-5xl">
            提问，然后获得可靠的结构化回答。
          </h1>
          <p className="mt-6 max-w-lg text-base leading-8 text-slate-600">
            系统会校验模型输出；当返回格式不可用时自动重试，并在仍然失败时提供清晰、稳定的兜底结果。
          </p>

          <div className="mt-10 grid gap-4 text-sm text-slate-600 sm:grid-cols-3 lg:grid-cols-1">
            {[
              ["01", "异步调用", "等待模型时不阻塞服务"],
              ["02", "严格校验", "确保回答符合数据契约"],
              ["03", "友好降级", "异常时仍返回可用结果"],
            ].map(([number, title, description]) => (
              <div key={number} className="flex items-start gap-4">
                <span className="mt-0.5 font-mono text-xs font-bold text-teal-700">
                  {number}
                </span>
                <div>
                  <p className="font-semibold text-slate-900">{title}</p>
                  <p className="mt-1 leading-6">{description}</p>
                </div>
              </div>
            ))}
          </div>
        </section>

        <section className="overflow-hidden rounded-[2rem] border border-slate-200 bg-white shadow-[0_24px_80px_-32px_rgba(15,23,42,0.28)]">
          <form onSubmit={handleSubmit} className="p-6 sm:p-8">
            <div className="flex items-end justify-between gap-4">
              <div>
                <p className="text-xs font-bold tracking-[0.18em] text-teal-700 uppercase">
                  Ask a question
                </p>
                <label
                  htmlFor="question"
                  className="mt-2 block text-xl font-bold tracking-tight"
                >
                  你想了解什么？
                </label>
              </div>
              <span className="text-xs tabular-nums text-slate-400">
                {question.length}/{MAX_QUESTION_LENGTH}
              </span>
            </div>

            <textarea
              id="question"
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              maxLength={MAX_QUESTION_LENGTH}
              rows={6}
              placeholder="例如：异步请求相比同步请求有什么优势？"
              className="mt-5 w-full resize-none rounded-2xl border border-slate-200 bg-slate-50 px-5 py-4 text-base leading-7 text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-teal-600 focus:bg-white focus:ring-4 focus:ring-teal-600/10"
            />

            <div className="mt-5 flex flex-col-reverse items-stretch gap-3 sm:flex-row sm:items-center sm:justify-between">
              <p className="text-xs leading-5 text-slate-400">
                提交后，后端会验证模型返回的数据格式。
              </p>
              <button
                type="submit"
                disabled={!canSubmit}
                className="inline-flex min-w-36 items-center justify-center gap-2 rounded-xl bg-slate-950 px-5 py-3 text-sm font-bold text-white shadow-sm transition hover:bg-teal-800 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-teal-700 disabled:cursor-not-allowed disabled:bg-slate-300"
              >
                {isLoading ? (
                  <>
                    <span className="size-4 animate-spin rounded-full border-2 border-white/40 border-t-white" />
                    正在生成
                  </>
                ) : (
                  <>
                    提交问题
                    <span aria-hidden="true">→</span>
                  </>
                )}
              </button>
            </div>
          </form>

          <div
            className="min-h-52 border-t border-slate-200 bg-slate-50/80 p-6 sm:p-8"
            aria-live="polite"
            aria-busy={isLoading}
          >
            {isLoading && <LoadingState question={submittedQuestion} />}
            {!isLoading && error && <ErrorState message={error} />}
            {!isLoading && response && (
              <AnswerState response={response} question={submittedQuestion} />
            )}
            {!isLoading && !error && !response && <EmptyState />}
          </div>
        </section>
      </main>
    </div>
  );
}

function LoadingState({ question }: { question: string }) {
  return (
    <div role="status">
      <div className="flex items-center gap-3">
        <span className="size-2 animate-pulse rounded-full bg-teal-600" />
        <p className="text-sm font-semibold text-slate-700">正在校验并生成回答</p>
      </div>
      <p className="mt-3 line-clamp-2 text-sm leading-6 text-slate-500">
        “{question}”
      </p>
      <div className="mt-6 space-y-3" aria-hidden="true">
        <div className="h-3 w-full animate-pulse rounded-full bg-slate-200" />
        <div className="h-3 w-5/6 animate-pulse rounded-full bg-slate-200" />
        <div className="h-3 w-2/3 animate-pulse rounded-full bg-slate-200" />
      </div>
    </div>
  );
}

function ErrorState({ message }: { message: string }) {
  return (
    <div role="alert" className="rounded-2xl border border-rose-200 bg-rose-50 p-5">
      <p className="text-sm font-bold text-rose-900">请求未完成</p>
      <p className="mt-2 text-sm leading-6 text-rose-700">
        {message} 请确认后端服务已经启动，然后重新提交。
      </p>
    </div>
  );
}

function AnswerState({
  response,
  question,
}: {
  response: QuestionResponse;
  question: string;
}) {
  const isFallback = response.status === "fallback";

  return (
    <article>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="text-xs font-bold tracking-[0.16em] text-slate-400 uppercase">
            Answer
          </p>
          <p className="mt-1 line-clamp-1 text-sm text-slate-500">{question}</p>
        </div>
        <span
          className={`rounded-full border px-3 py-1 text-xs font-bold ${
            isFallback
              ? "border-amber-300 bg-amber-100 text-amber-800"
              : "border-emerald-200 bg-emerald-100 text-emerald-800"
          }`}
        >
          {isFallback ? "兜底结果" : "校验通过"}
        </span>
      </div>

      {isFallback && (
        <div className="mt-5 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm leading-6 text-amber-900">
          {response.message}
        </div>
      )}

      <p className="mt-6 text-base leading-8 text-slate-800">
        {response.result.answer}
      </p>

      {response.result.key_points.length > 0 && (
        <div className="mt-7">
          <p className="text-xs font-bold tracking-[0.16em] text-slate-400 uppercase">
            Key points
          </p>
          <ul className="mt-3 space-y-3">
            {response.result.key_points.map((point) => (
              <li key={point} className="flex gap-3 text-sm leading-6 text-slate-700">
                <span className="mt-2 size-1.5 shrink-0 rounded-full bg-teal-600" />
                {point}
              </li>
            ))}
          </ul>
        </div>
      )}
    </article>
  );
}

function EmptyState() {
  return (
    <div className="flex min-h-36 flex-col items-center justify-center text-center">
      <div className="grid size-11 place-items-center rounded-2xl border border-slate-200 bg-white text-lg text-teal-700 shadow-sm">
        ✦
      </div>
      <p className="mt-4 text-sm font-semibold text-slate-700">回答将在这里显示</p>
      <p className="mt-1 text-xs leading-5 text-slate-400">
        正常结果和兜底状态会有明确区分。
      </p>
    </div>
  );
}

export default App;
