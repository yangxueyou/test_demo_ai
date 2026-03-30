"""
旅行规划助手 Web 后端：FastAPI + LangGraph Agent（与 agent_langchain_demo 同一套工具与记忆）。
"""
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from langgraph.checkpoint.postgres import PostgresSaver

from travel_agent_core import (
    DEFAULT_POSTGRES_URI,
    build_agent,
    collect_tool_messages_since_last_user,
)

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, description="用户输入")
    thread_id: str = Field(
        default="web-session",
        min_length=1,
        max_length=256,
        description="会话 ID，同一 ID 共享多轮上下文",
    )


class ChatResponse(BaseModel):
    reply: str
    tool_logs: list[dict]


@asynccontextmanager
async def lifespan(app: FastAPI):
    db_uri = os.getenv("POSTGRES_URI", DEFAULT_POSTGRES_URI)
    with PostgresSaver.from_conn_string(db_uri) as checkpointer:
        checkpointer.setup()
        app.state.agent = build_agent(checkpointer)
        yield


app = FastAPI(title="旅行规划助手", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health():
    return {"ok": True, "service": "travel-agent"}


@app.post("/api/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    message = req.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="message 不能为空")
    agent = getattr(app.state, "agent", None)
    if agent is None:
        raise HTTPException(status_code=503, detail="Agent 未就绪")

    config = {"configurable": {"thread_id": req.thread_id}}
    try:
        result = agent.invoke(
            {"messages": [{"role": "user", "content": message}]},
            config,
        )
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Agent 调用失败: {e!s}") from e

    messages = result.get("messages") or []
    last = messages[-1] if messages else None
    reply = getattr(last, "content", "") if last else ""
    if isinstance(reply, list):
        reply = "".join(
            getattr(b, "text", str(b)) for b in reply if b is not None
        )
    tool_logs = collect_tool_messages_since_last_user(messages)
    return ChatResponse(reply=str(reply or ""), tool_logs=tool_logs)


@app.get("/")
def index():
    index_path = STATIC_DIR / "index.html"
    if not index_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="未找到 static/index.html，请确认前端文件已部署。",
        )
    return FileResponse(index_path)
