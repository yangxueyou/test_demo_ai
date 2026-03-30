"""
旅行规划 Agent 核心：工具、LLM、create_agent 构建（供 CLI 与 Web 服务共用）。
"""
import base64
import hashlib
import hmac
import json
import os
import time
from datetime import datetime
from urllib import parse
from urllib.request import Request, urlopen

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from langchain_core.tools import tool
from langchain.agents import create_agent
from langgraph.checkpoint.postgres import PostgresSaver

load_dotenv()

SENIVERSE_UID = os.getenv("SENIVERSE_UID")
SENIVERSE_KEY = os.getenv("SENIVERSE_KEY")
if not SENIVERSE_UID or not SENIVERSE_KEY:
    raise RuntimeError(
        "请设置环境变量 SENIVERSE_UID 与 SENIVERSE_KEY（可在项目根目录 .env 中配置）。"
    )
SENIVERSE_API_URL = "https://api.seniverse.com/v3/weather/now.json"

MODEL = "qwen-plus"
OPENAI_API_BASE = "https://dashscope.aliyuncs.com/compatible-mode/v1"

llm = ChatOpenAI(
    temperature=0.6,
    model=MODEL,
    openai_api_key=os.getenv("OPENAI_API_KEY"),
    openai_api_base=OPENAI_API_BASE,
)


@tool
def get_weather(city: str) -> str:
    """查询指定城市的实时天气情况，支持中文城市名如北京、上海等"""
    try:
        ts = int(time.time())
        params_str = f"ts={ts}&uid={SENIVERSE_UID}"
        key = bytes(SENIVERSE_KEY, "UTF-8")
        raw = bytes(params_str, "UTF-8")
        digester = hmac.new(key, raw, hashlib.sha1).digest()
        sig = parse.quote(base64.b64encode(digester).decode("utf8"))
        url = (
            f"{SENIVERSE_API_URL}?location={parse.quote(city)}&"
            f"{params_str}&sig={sig}"
        )
        req = Request(url, headers={"User-Agent": "langchain-agent/1.0"})
        with urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if "results" in data:
            result = data["results"][0]
            location = result["location"]["name"]
            now = result["now"]
            return f"{location}：{now['text']}，温度{now['temperature']}°C"
        return f"未找到{city}的天气信息"
    except Exception as e:
        return f"获取天气失败: {str(e)}"


@tool
def get_current_time() -> str:
    """获取当前时间"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


@tool
def search_attractions(city: str) -> str:
    """搜索城市的热门景点"""
    attractions = {
        "北京": "故宫、长城、颐和园、天坛、南锣鼓巷",
        "上海": "外滩、东方明珠、豫园、南京路、迪士尼",
        "杭州": "西湖、灵隐寺、宋城、西溪湿地、千岛湖",
        "成都": "宽窄巷子、锦里、大熊猫基地、都江堰、青城山",
    }
    return attractions.get(city, f"{city}暂无景点信息")


@tool
def estimate_travel_time(from_city: str, to_city: str) -> str:
    """估算两个城市之间的交通时间"""
    times = {
        ("北京", "上海"): "高铁约4.5小时，飞机约2小时",
        ("上海", "杭州"): "高铁约1小时，自驾约2小时",
        ("北京", "杭州"): "高铁约5小时，飞机约2小时",
        ("成都", "北京"): "高铁约8小时，飞机约2.5小时",
    }
    key = (from_city, to_city)
    reverse_key = (to_city, from_city)
    return (
        times.get(key)
        or times.get(reverse_key)
        or f"{from_city}到{to_city}的交通信息暂无"
    )


tools = [get_weather, get_current_time, search_attractions, estimate_travel_time]

AGENT_SYSTEM_PROMPT = (
    "你是一个旅行助手。用户问天气时调用 get_weather；问时间调用 get_current_time；"
    "问某城市景点时调用 search_attractions；问两地交通时间时调用 estimate_travel_time。"
    "城市名用中文即可。用中文简要、分点回答。"
)

DEFAULT_POSTGRES_URI = (
    "postgresql://postgres:postgres@localhost:5442/postgres?sslmode=disable"
)


def build_agent(checkpointer):
    return create_agent(
        llm,
        tools,
        system_prompt=AGENT_SYSTEM_PROMPT,
        checkpointer=checkpointer,
    )


def collect_tool_messages_since_last_user(messages: list) -> list[dict]:
    """本轮用户消息之后出现的工具调用结果，用于 Web 展示。"""
    last_human_idx = -1
    for i, msg in enumerate(messages):
        if type(msg).__name__ == "HumanMessage":
            last_human_idx = i
    out: list[dict] = []
    for msg in messages[last_human_idx + 1 :]:
        if type(msg).__name__ == "ToolMessage":
            name = getattr(msg, "name", "") or ""
            out.append({"name": name, "content": getattr(msg, "content", "")})
    return out
