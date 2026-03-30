# 让 AI 拥有记忆，从零⼿搓⼀个会"记事"的 Agent
import os
from dotenv import load_dotenv
from openai import OpenAI
import json
import gradio as gr

load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY"),
    base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
)

MODEL = "qwen-plus"


agent_memory = {
    "human": "",
    "persona": ""
}

def core_memory_save(section: str, memory: str):
    """保存信息到 Agent 的⻓期记忆"""
    if section in agent_memory:
        if agent_memory[section]:
            agent_memory[section] += f"\n{memory}"
        else: 
            agent_memory[section] = memory
    return f"已保存到 [{section}]: {memory}"

tools = [
    {
        "type": "function",
        "function": {
            "name": "core_memory_save",
            "description": "保存关于你自己（Agent）或者你正在聊天的用户的重要信息到长期记忆中。当你从对话中了解到新的重要信息时，应该调用这个工具。",
            "parameters": {
                "type": "object",
                "properties": {
                    "section": {
                        "type": "string",
                        "description": "要保存到的记忆区域。'human' 表示关于用户的信息，'persona' 表示关于你自己的信息。",
                        "enum": ["human", "persona"]
                    },
                    "memory": {
                        "type": "string",
                        "description": "要保存的具体信息"
                    }
                },
                "required": ["section", "memory"]
            }
        }
    }
]

SYSTEM_PROMPT = """你是⼀个有记忆能⼒的智能助⼿。

<memory>
{memory}
</memory>


## ⾏为规范
- 当你从对话中了解到新的重要信息时，先调⽤ core_memory_save 保存
- 保存完记忆后，再回复⽤⼾
- 不要重复执⾏相同的⼯具调⽤
- 使⽤记忆来个性化对话"""

def compile_memory():
    parts = []
    for section, content in agent_memory.items():
        if content:
            parts.append(f"[{section}]: {content}")
    return "\n".join(parts) if parts else "（暂⽆记忆）"


# ========== Agentic Loop =========
def agent_step(user_message: str):
    system = SYSTEM_PROMPT.format(memory=compile_memory())
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": user_message}
    ]

    while True:
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=tools
        )

        msg = response.choices[0].message
        messages.append(msg)

        if response.choices[0].finish_reason != "tool_calls":
            return msg.content

        for tc in msg.tool_calls:
            args = json.loads(tc.function.arguments)
            print(f" [⼯具] {tc.function.name}({args})")

            if tc.function.name == "core_memory_save":
                result = core_memory_save(**args)
            else:
                result = f"未知⼯具: {tc.function.name}"

            messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": result
            })


tool_logs = []

_original_agent_step = agent_step

def agent_step_with_logs(user_message: str):
    tool_logs.clear()
    original_print = __builtins__.__dict__.get("print") if isinstance(__builtins__, dict) else getattr(__builtins__, "print")

    def capture_print(*args, **kwargs):
        text = " ".join(str(a) for a in args)
        if "[⼯具]" in text:
            tool_logs.append(text.strip())
        original_print(*args, **kwargs)

    import builtins
    builtins.print = capture_print
    try:
        result = _original_agent_step(user_message)
    finally:
        builtins.print = original_print
    return result


def run_agent(question):
    if not question.strip():
        return "请输入问题", "", ""
    reply = agent_step_with_logs(question)
    memory_str = "\n".join(
        f"[{k}]: {v}" for k, v in agent_memory.items() if v
    ) or "（暂无记忆）"
    tool_str = "\n".join(tool_logs) if tool_logs else "（无工具调用）"
    return reply, memory_str, tool_str


def clear_memory():
    agent_memory["human"] = ""
    agent_memory["persona"] = ""
    return "", "", "", ""


if __name__ == "__main__":
    with gr.Blocks(title="AI Agent 对话") as demo:
        gr.Markdown("# 🤖 AI Agent 对话助手")
        gr.Markdown("输入问题，点击运行，查看 Agent 的回复、记忆和工具调用日志。")

        with gr.Row():
            with gr.Column(scale=1):
                question_input = gr.Textbox(
                    label="输入问题",
                    placeholder="例如：你好，我叫XXX，是个做 AI Agent 的开发者。",
                    lines=3,
                )
                with gr.Row():
                    run_btn = gr.Button("▶ 运行", variant="primary", scale=2)
                    clear_btn = gr.Button("🗑 清除记忆", variant="secondary", scale=1)

            with gr.Column(scale=1):
                reply_output = gr.Textbox(label="Agent 回复", lines=6, interactive=False)
                memory_output = gr.Textbox(label="当前记忆", lines=3, interactive=False)
                tool_output = gr.Textbox(label="工具调用日志", lines=2, interactive=False)

        run_btn.click(
            fn=run_agent,
            inputs=question_input,
            outputs=[reply_output, memory_output, tool_output],
        )
        clear_btn.click(
            fn=clear_memory,
            inputs=None,
            outputs=[question_input, reply_output, memory_output, tool_output],
        )

    demo.launch(theme=gr.themes.Soft())