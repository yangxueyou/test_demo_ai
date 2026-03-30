import "dotenv/config";
import { executor } from "./agent.js";

async function main() {
  const result = await executor.invoke({
    input: "北京今天天气怎么样？",
    chat_history: [],
  });
  console.log(result.output);
}

main().catch((err) => {
  console.error(err);
  process.exit(1);
});
