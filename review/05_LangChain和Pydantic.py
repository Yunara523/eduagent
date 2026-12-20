import os
import asyncio

from langchain.chat_models import init_chat_model
from langchain_core.messages import SystemMessage,HumanMessage
from pydantic import BaseModel,Field

# 建立与大模型的连接
llm = init_chat_model(
    model="deepseek-chat",
    model_provider="openai",
    api_key=os.getenv("DEEPSEEK_API_KEY", ""),
    base_url="https://api.deepseek.com/v1",
    temperature=0,
)

# 定义类，约束模型的输出
class PersonInfo(BaseModel):
    name: str = Field(description="姓名")
    age:  int = Field(description="年龄（整数）")
    city: str = Field(description="所在城市")

# 准备提示词
messages = [
    SystemMessage(content="你负责从文本中抽取人物信息。"),
    HumanMessage(content="我叫小明，今年 25 岁，住在上海。"),
]

# 设置结构化约束类
# 注意：只要是使用DeepSeek，method都设置为function_calling。意思是允许DeepSeek运行过程中调用其他工具
structured_llm = llm.with_structured_output(PersonInfo, method="function_calling")

async def main():
    response = await structured_llm.ainvoke(messages)
    print(type(response))
    print(response.name)
    print(response.age)
    print(response.city)


print("演示流式输出")
async def main2():
    messages = [HumanMessage(content="用三句话介绍一下 Python。")]
    async for chunk in llm.astream(messages):   # 逐块接收
        print(chunk.text, end="", flush=True)    # 拼接打印，形成打字机效果

if __name__ == '__main__':
    # asyncio.run(main())
    asyncio.run(main2())

