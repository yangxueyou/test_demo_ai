import { tool } from "@langchain/core/tools";
import { z } from "zod";

// 工具一：查天气
export const weatherTool = tool(
  async ({ city }) => {
    // 实际项目中这里调真实的天气 API
    // 这里用模拟数据演示
    const mockWeather: Record<string, string> = {
      北京: "晴，25°C，湿度 40%",
      上海: "多云，28°C，湿度 65%",
      深圳: "阵雨，30°C，湿度 80%",
    };
    return mockWeather[city] || `抱歉，暂不支持查询 ${city} 的天气`;
  },
  {
    name: "get_weather",
    description:
      "查询指定城市的当前天气。当用户询问天气相关问题时使用。",
    schema: z.object({
      city: z.string().describe("要查询天气的城市名称"),
    }),
  }
);

// 工具二：数学计算
export const calculatorTool = tool(
  async ({ expression }) => {
    try {
      // 注意：生产环境不要用 eval，这里仅做演示
      const result = Function(`"use strict"; return (${expression})`)();
      return `${expression} = ${result}`;
    } catch {
      return `无法计算表达式：${expression}`;
    }
  },
  {
    name: "calculator",
    description:
      "执行数学计算。当用户需要做加减乘除、百分比等数学运算时使用。",
    schema: z.object({
      expression: z
        .string()
        .describe("要计算的数学表达式，如 '2 + 3 * 4'"),
    }),
  }
);

// 导出工具数组，便于绑定到 Agent
export const tools = [weatherTool, calculatorTool];
