# LLM 结构化问答演示

一个基于 **FastAPI + React + Tailwind CSS** 的结构化问答应用。后端通过异步 HTTP 调用模拟 LLM，并对模型输出进行严格校验、有限重试和友好降级；前端负责提问及正常、错误、加载和兜底状态展示。

## 核心能力

- FastAPI 提供异步问答接口
- `httpx.AsyncClient` 调用模拟 LLM API
- Pydantic 严格校验模型输出
- 网络超时、有限重试和指数退避
- 格式错误后仅重试一次
- 连续失败时返回结构稳定的兜底结果
- React 页面明确区分正常结果与兜底状态

## 快速开始

运行环境：Python 3.11+、Node.js 和 npm。

### 1. 启动后端

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
uvicorn app.main:app --reload
```

后端启动后可访问：

- API 文档：`http://localhost:8000/docs`
- 健康检查：`http://localhost:8000/api/health`

### 2. 启动前端

另开一个终端：

```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

浏览器访问 `http://localhost:5173`。

## 处理流程

```text
用户提交问题
    ↓
FastAPI 校验请求
    ↓
httpx 异步调用模拟 LLM
    ↓
网络失败？── 是 ──→ 有限重试 ──→ 仍失败则返回网络兜底
    ↓ 否
Pydantic 校验模型输出
    ↓
格式错误？── 是 ──→ 再调用一次 ──→ 仍错误则返回格式兜底
    ↓ 否
返回结构化结果
```

网络重试和格式重试彼此独立：前者处理超时、连接失败及临时 HTTP 错误；后者处理请求成功但模型数据不符合契约的情况。

## API 与数据契约

### 接口

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| `GET` | `/api/health` | 健康检查 |
| `POST` | `/api/questions` | 提交问题并获取结构化结果 |
| `POST` | `/api/mock-llm` | 本地模拟 LLM API |

### 提问请求

```json
{
  "question": "异步请求有什么优点？"
}
```

`question` 去除首尾空格后不能为空，最大长度为 2,000 个字符，未声明的额外字段会被拒绝。

### LLM 输出

```json
{
  "answer": "异步请求可以避免等待 I/O 时阻塞事件循环。",
  "key_points": ["提高并发能力", "改善资源利用率"]
}
```

- `answer`：必填、非空，最多 4,000 个字符
- `key_points`：必填，最多五条，每条最多 300 个字符；没有要点时返回 `[]`
- 未声明的额外字段会被拒绝

### 正常响应

```json
{
  "status": "success",
  "result": {
    "answer": "异步请求可以避免等待 I/O 时阻塞事件循环。",
    "key_points": ["提高并发能力", "改善资源利用率"]
  },
  "message": null
}
```

### 兜底响应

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

正常和兜底结果使用相同的外层结构，前端只需根据 `status` 切换展示方式。后端契约位于 `backend/app/schemas.py`，对应的前端类型位于 `frontend/src/types/api.ts`。

## 配置与演示模式

复制 `backend/.env.example` 为 `backend/.env` 后，可调整以下配置：

| 配置项 | 默认值 | 说明 |
| --- | --- | --- |
| `LLM_API_URL` | `http://localhost:8000/api/mock-llm` | LLM 接口地址 |
| `LLM_TIMEOUT_SECONDS` | `10` | 单次请求超时秒数 |
| `LLM_NETWORK_MAX_ATTEMPTS` | `2` | 单轮网络请求最大尝试次数 |
| `LLM_RETRY_BACKOFF_SECONDS` | `0.2` | 指数退避初始等待秒数 |
| `MOCK_LLM_MODE` | `success` | 模拟 LLM 运行模式 |

`MOCK_LLM_MODE` 支持：

| 模式 | 行为 | 页面结果 |
| --- | --- | --- |
| `success` | 首次返回合法数据 | 正常结果 |
| `invalid_once` | 首次格式错误，第二次合法 | 重试后正常结果 |
| `always_invalid` | 连续两次格式错误 | 兜底结果 |

修改模式后需要重启后端。例如：

```env
MOCK_LLM_MODE=always_invalid
```

前端通过 `frontend/.env.local` 中的 `VITE_API_BASE_URL` 指定后端地址，默认使用 `http://localhost:8000`。

## 测试与检查

后端测试：

```bash
cd backend
source .venv/bin/activate
python -m pytest
```

前端构建和代码检查：

```bash
cd frontend
npm run build
npm run lint
```

后端测试覆盖请求校验、正常返回、格式重试、格式兜底、网络超时和网络重试。前端已通过生产构建、静态检查及真实浏览器联调。

## 项目结构

```text
.
├── backend/
│   ├── app/
│   │   ├── api/             # API 路由
│   │   ├── services/        # LLM 调用与容错逻辑
│   │   ├── dependencies.py  # FastAPI 依赖注入
│   │   ├── main.py          # 应用入口
│   │   └── schemas.py       # 请求与响应模型
│   ├── tests/               # 后端自动化测试
│   └── pyproject.toml
└── frontend/
    ├── src/
    │   ├── lib/api.ts       # API 请求与运行时校验
    │   ├── types/api.ts     # TypeScript 数据契约
    │   └── App.tsx          # 页面与交互状态
    └── package.json
```

## 设计说明

- 共享 `httpx.AsyncClient`，复用 HTTP 连接并在应用关闭时统一释放。
- 对超时、连接异常、408、429 和部分 5xx 状态码进行有限网络重试。
- 格式校验失败后固定再调用一次，避免无上限重试带来的延迟和成本。
- 兜底属于业务降级，接口返回 HTTP 200，并通过 `status: "fallback"` 明确标记。
- 模拟 LLM 与业务 API 位于同一 FastAPI 服务，但仍通过真实 HTTP 调用；接入真实 LLM 时可替换地址和请求适配层。

本项目聚焦结构化问答与模型输出容错，不包含用户认证、数据库、历史记录或真实 LLM 密钥。
