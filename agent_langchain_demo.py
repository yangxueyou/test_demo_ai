"""
LangChain Agent 命令行示例：与项目 agent.ts / chat.py 一致使用通义千问 qwen-plus（DashScope OpenAI 兼容）。
"""
import os

from langgraph.checkpoint.postgres import PostgresSaver

from travel_agent_core import (
    DEFAULT_POSTGRES_URI,
    build_agent,
    collect_tool_messages_since_last_user,
)


def _print_tool_messages_since_last_user(messages: list) -> None:
    for item in collect_tool_messages_since_last_user(messages):
        print(f"工具[{item['name']}]返回: {item['content']}")


if __name__ == "__main__":
    db_uri = os.getenv("POSTGRES_URI", DEFAULT_POSTGRES_URI)

    print("=" * 60)
    print("Agent 记忆与多轮对话 — 通义千问 qwen-plus（DashScope）+ PostgresSaver")
    print(f"PostgreSQL: {db_uri.split('@')[-1]}")
    print("=" * 60)

    with PostgresSaver.from_conn_string(db_uri) as checkpointer:
        checkpointer.setup()
        agent = build_agent(checkpointer)

        config = {"configurable": {"thread_id": "demo-conversation"}}

        conversations = [
            """
我想在春节期间从北京去上海玩3天，请帮我：
1.查看两地天气
2.推荐上海的景点
3.估算交通时间
4.给出一个简单的出行建议
""".strip(),
        ]

        for i, question in enumerate(conversations, 1):
            print(f"\n{'=' * 60}")
            print(f"第{i}轮对话")
            print(f"{'=' * 60}")
            print(f"用户: {question}\n")

            result = agent.invoke(
                {"messages": [{"role": "user", "content": question}]},
                config,
            )
            _print_tool_messages_since_last_user(result["messages"])

            last = result["messages"][-1]
            final = getattr(last, "content", "") if last else ""
            print(f"\nAgent: {final}")

        print(f"\n{'=' * 60}")
        print("完整消息条数:", len(result["messages"]))
        print("=" * 60)


# cd /Users/svf/myapp/AI/my-first-agent && docker compose up -d
# pip3 install "langchain>=1.0" langchain-openai langchain-core langgraph python-dotenv \
#   langgraph-checkpoint-postgres "psycopg[binary,pool]"
# python3 agent_langchain_demo.py
