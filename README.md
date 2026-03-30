# my-first-agent

基于 **LangChain / LangGraph** 与阿里百炼（通义千问，OpenAI 兼容接口）的 Agent 示例项目，包含 TypeScript 命令行 Demo、Python 记忆对话（Gradio）、以及带 **PostgreSQL 检查点** 的旅行规划 Agent（CLI + FastAPI Web）。

## 功能概览

| 入口 | 说明 |
|------|------|
| `npm start` / `index.ts` | TypeScript Agent：天气（模拟）、计算器，使用 `createAgent` |
| `chat.py` | Python + Gradio：带 `core_memory_save` 的长期记忆对话 |
| `agent_langchain_demo.py` | Python CLI：旅行规划多轮对话，Postgres 持久化线程状态 |
| `app.py` + `static/index.html` | FastAPI 旅行规划 Web，与 CLI 共用 `travel_agent_core.py` |

LLM 默认模型为 `qwen-plus`，API 基址为 `https://dashscope.aliyuncs.com/compatible-mode/v1`。

## 环境要求

- **Node.js**（用于 TypeScript 示例）
- **Python 3.10+**
- **Docker**（可选，用于本地 PostgreSQL，供 LangGraph 检查点使用）

## 配置

在项目根目录创建 `.env`（可参考下方变量名，勿将真实密钥提交到版本库）：

| 变量 | 说明 |
|------|------|
| `OPENAI_API_KEY` | 阿里百炼 API Key（[控制台](https://bailian.console.aliyun.com/cn-beijing?tab=model#/api-key)） |
| `SENIVERSE_UID` / `SENIVERSE_KEY` | 心知天气 API（[心知天气](https://www.seniverse.com/)），**旅行规划** Python 示例在导入 `travel_agent_core` 时需要 |
| `POSTGRES_URI` | PostgreSQL 连接串；使用本仓库 `docker-compose.yml` 时示例：`postgresql://postgres:postgres@localhost:5442/postgres?sslmode=disable` |

启动数据库（端口 **5442** 映射到容器内 5432，避免与本机 5432 冲突）：

```bash
docker compose up -d
```

## 安装依赖

**Node.js**

```bash
npm install
```

**Python（旅行规划 Web / CLI 与检查点）**

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**Python 记忆对话（`chat.py`）** 另需：

```bash
pip install openai gradio
```

## 运行方式

**TypeScript Agent（默认问题可在 `index.ts` 中修改）**

```bash
npm start
```

**Python 旅行规划 CLI**

```bash
python3 agent_langchain_demo.py
```

**Python 旅行规划 Web（需 PostgreSQL 已就绪且 `.env` 配置正确）**

```bash
npm run web:travel
```

浏览器访问：`http://localhost:8765/`（API：`POST /api/chat`，健康检查：`GET /api/health`）。

**Gradio 记忆对话**

```bash
npm run chat
```

## 项目结构（主要文件）

- `agent.ts` / `tools.ts` / `index.ts` — TypeScript LangChain Agent
- `travel_agent_core.py` — 旅行 Agent 核心（工具、LLM、`create_agent`）
- `app.py` — FastAPI 服务与静态页
- `static/index.html` — 旅行助手前端
- `docker-compose.yml` — 本地 PostgreSQL

## 许可证

ISC（见 `package.json`）。
