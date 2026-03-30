import { ChatOpenAI } from "@langchain/openai";
import { HumanMessage, AIMessage, BaseMessage } from "@langchain/core/messages";
import { createAgent } from "langchain";
import { weatherTool, calculatorTool } from "./tools.js";

// 1. 初始化 LLM（阿里百炼 OpenAI 兼容模式，华北2 北京）
const llm = new ChatOpenAI({
  modelName: "qwen-plus",
  temperature: 0, // Agent 场景建议 temperature 设低，减少随机性
  configuration: {
    baseURL: "https://dashscope.aliyuncs.com/compatible-mode/v1",
  },
});

// 2. 工具列表
const tools = [weatherTool, calculatorTool];

// 3. 组装 Agent（当前 langchain 使用 createAgent，无单独的 AgentExecutor）
const agent = createAgent({
  model: llm,
  tools,
  systemPrompt:
    "你是一个实用的助手，可以帮用户查天气和做数学计算。请用中文回答。",
});

/** 从 state.messages 中取最后一条 AI 回复的 content */
function getLastAIContent(messages: BaseMessage[]): string {
  for (let i = messages.length - 1; i >= 0; i--) {
    const m = messages[i] as { type?: string; content?: string | Array<{ text?: string }> };
    if (m.type === "ai" && m.content !== undefined) {
      if (typeof m.content === "string") return m.content;
      if (Array.isArray(m.content) && m.content.length > 0) {
        const first = m.content[0];
        return (first && typeof first === "object" && "text" in first ? first.text : String(first)) ?? "";
      }
    }
  }
  return "";
}

/**
 * 兼容 executor 调用方式：invoke({ input, chat_history }) => { output }
 */
const executor = {
  async invoke(
    opts: { input: string; chat_history?: BaseMessage[] },
    config?: { verbose?: boolean }
  ) {
    const messages: BaseMessage[] = [
      ...(opts.chat_history ?? []),
      new HumanMessage(opts.input),
    ];
    const state = await agent.invoke(
      { messages },
      { verbose: config?.verbose ?? true }
    );
    const output = getLastAIContent(state.messages);
    return { output, messages: state.messages };
  },
};

// 4. 调用示例（verbose 开启后可看到 Agent 的思考与工具调用过程）
export async function runAgent(userInput: string) {
  const result = await agent.invoke(
    {
      messages: [new HumanMessage(userInput)],
    },
    { verbose: true }
  );
  return result;
}

export { agent, tools, llm, executor };
