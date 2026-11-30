# LLM 结构化问答演示

一个基于 **FastAPI + React + Tailwind CSS** 的结构化问答应用。后端异步调用模拟 LLM，并对模型输出进行严格校验、有限重试和友好降级；前端展示加载、成功、兜底和连接失败状态。

## 功能概览

- FastAPI 提供异步问答接口
- `httpx.AsyncClient` 调用模拟 LLM，支持超时、网络重试和指数退避
- Pydantic 严格校验模型输出，拒绝缺失、错误类型和额外字段
- 模型格式错误时只重试一次，仍失败则返回结构稳定的兜底结果
- React + Tailwind 页面区分正常结果、兜底结果与请求失败
- 17 个后端测试覆盖数据契约、格式重试、网络重试和兜底逻辑

## 快速开始

运行环境：Python 3.11+、Node.js 和 npm。

### 后端

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
uvicorn app.main:app --reload
```

- API 文档：`http://localhost:8000/docs`
- 健康检查：`http://localhost:8000/api/health`

### 前端

另开一个终端：

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

浏览器访问 `http://localhost:5173`。

## 模型不可用数据的处理

LLM 输出不能被直接信任。本项目要求模型返回：

```json
{
  "answer": "非空回答",
  "key_points": ["最多五条非空要点"]
}
```

缺少字段、类型错误、空字符串、超过长度限制、包含额外字段或不是 JSON 对象，都视为不可用数据。处理流程如下：

```text
调用 LLM
  ├─ 网络失败 → 有限重试 → 仍失败 → 网络兜底
  └─ 请求成功 → Pydantic 校验
                   ├─ 合法 → 返回 success
                   └─ 非法 → 再调用一次
                                ├─ 合法 → 返回 success
                                └─ 仍非法 → 返回 fallback
```

格式重试固定只有一次，避免无限重试带来的延迟和成本。第二次仍失败时，后端不会把校验异常直接暴露给用户，而是返回：

```json
{
  "status": "fallback",
  "result": {
    "answer": "暂时无法生成可靠回答，请稍后重试。",
    "key_points": []
  },
  "message": "模型返回格式暂时不可用"
}
```

正常和兜底结果使用相同的外层结构，前端只需根据 `status` 切换显示状态。网络重试与格式重试相互独立：前者处理超时、连接失败、408、429 和部分 5xx；后者处理 HTTP 成功但内容不符合数据契约的情况。

HTTP 状态约定：

- 正常结果和业务兜底都返回 HTTP 200，通过响应体中的 `status: "success"` 或 `status: "fallback"` 区分。
- 问题为空、字段缺失等非法输入由 FastAPI 返回 HTTP 422。
- 浏览器无法连接 FastAPI 时，请求没有到达后端，因此没有可供读取的 HTTP 响应。

## 模拟 LLM 与手动验证

项目没有接入真实语言模型。正常模式使用固定模板引用用户的问题，并返回固定要点，所以页面上的正常回答会看起来像在重复问题，而不会生成真实的知识性答案。这是有意设计，用于稳定复现合法数据、格式错误和连续失败。

| `MOCK_LLM_MODE` | 模拟行为 | 页面结果 |
| --- | --- | --- |
| `success` | 首次返回合法数据 | 校验通过 |
| `invalid_once` | 首次格式错误，第二次合法 | 重试后校验通过 |
| `always_invalid` | 连续两次格式错误 | 兜底结果 |

### 通用操作

验证前三种模拟模式前，先确认 `backend/.env` 使用默认模型地址：

```env
LLM_API_URL=http://localhost:8000/api/mock-llm
```

`MOCK_LLM_MODE` 也在 `backend/.env` 中设置，不是在页面的问题输入框中填写。每次修改配置后，都按以下步骤验证：

1. 在后端终端按 `Control + C` 停止服务。
2. 重新运行 `uvicorn app.main:app --reload`。
3. 保持前端运行，在页面提交任意非空问题。

### 1. 正常回答

```env
MOCK_LLM_MODE=success
```

模拟 LLM 第一次就返回合法数据。接口返回 `status: "success"`，页面显示“校验通过”和引用用户问题的模拟回答。

### 2. 首次格式错误，重试后成功

```env
MOCK_LLM_MODE=invalid_once
```

第一次调用返回 `{"text": "首次返回无效结构"}`。由于缺少 `answer` 和 `key_points`，Pydantic 校验失败，后端再次调用模拟 LLM。第二次返回合法数据，最终仍返回 `status: "success"`，页面显示“校验通过”。

### 3. 连续格式错误，返回格式兜底

```env
MOCK_LLM_MODE=always_invalid
```

模拟 LLM 连续两次返回错误结构。第二次校验失败后不再重试，接口返回 `status: "fallback"`；页面显示“兜底结果”、“模型返回格式暂时不可用”和稳定的兜底回答。

### 4. LLM 网络失败，返回网络兜底

把 LLM 地址临时改为没有服务监听的端口：

```env
MOCK_LLM_MODE=success
LLM_API_URL=http://localhost:9999/api/mock-llm
```

重启后端并提交问题。后端通过 `httpx` 调用模型接口；连接失败且有限网络重试耗尽后，后端返回 `status: "fallback"`，页面显示“模型服务暂时不可用”。测试完成后恢复默认地址并再次重启：

```env
LLM_API_URL=http://localhost:8000/api/mock-llm
```

### 5. FastAPI 后端未启动

保持前端运行，按 `Control + C` 停止后端，再提交问题。前端会显示“请求未完成”和“无法连接到后端服务”，不会显示模型兜底。

这是“前端 → 后端”的连接错误，请求没有到达 FastAPI，因此后端无法生成结构化响应；前面两种兜底处理的是 FastAPI 已运行时发生的模型格式错误或“后端 → LLM”网络错误。

## API 与数据契约

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/api/health` | 健康检查 |
| `POST` | `/api/questions` | 提交问题并获取结构化结果 |
| `POST` | `/api/mock-llm` | 本地模拟 LLM API |

请求：

```json
{
  "question": "异步请求有什么优点？"
}
```

`question` 去除首尾空格后不能为空，最大长度为 2,000 个字符。正常响应示例：

```json
{
  "status": "success",
  "result": {
    "answer": "这是对“异步请求有什么优点？”的模拟回答。",
    "key_points": ["响应来自模拟 LLM API", "返回内容符合结构化数据契约"]
  },
  "message": null
}
```

后端契约位于 `backend/app/schemas.py`，前端类型位于 `frontend/src/types/api.ts`。

## 配置

| 配置项 | 默认值 | 说明 |
| --- | --- | --- |
| `LLM_API_URL` | `http://localhost:8000/api/mock-llm` | LLM 接口地址 |
| `LLM_TIMEOUT_SECONDS` | `10` | 单次请求超时秒数 |
| `LLM_NETWORK_MAX_ATTEMPTS` | `2` | 单轮网络请求最大尝试次数 |
| `LLM_RETRY_BACKOFF_SECONDS` | `0.2` | 指数退避初始等待秒数 |
| `MOCK_LLM_MODE` | `success` | 模拟 LLM 运行模式 |

前端通过 `frontend/.env.local` 中的 `VITE_API_BASE_URL` 指定后端地址。

## 测试

```bash
# 后端测试
cd backend
source .venv/bin/activate
python -m pytest -v

# 前端检查
cd ../frontend
npm run lint
npm run build
```

后端测试覆盖请求校验、正常返回、格式重试、格式兜底、网络超时、网络重试和 CORS。前端已通过静态检查、生产构建及浏览器联调。

## 项目结构

```text
.
├── backend/
│   ├── app/
│   │   ├── api/             # API 路由
│   │   ├── services/        # LLM 调用与容错
│   │   ├── main.py          # FastAPI 入口
│   │   └── schemas.py       # Pydantic 数据契约
│   ├── tests/
│   └── pyproject.toml
└── frontend/
    ├── src/
    │   ├── lib/api.ts       # API 请求与运行时校验
    │   ├── types/api.ts     # TypeScript 数据契约
    │   └── App.tsx          # 页面与交互状态
    └── package.json
```

模拟 LLM 与业务 API 运行在同一个 FastAPI 服务中，但业务层仍通过真实 HTTP 请求调用它。接入真实 LLM 时，需要配置接口地址、鉴权信息和模型参数，并适配请求格式与响应解析。只要适配层最终输出仍符合 `StructuredAnswer` 数据契约，现有的数据校验、格式重试、网络兜底和前端展示流程即可继续复用。
