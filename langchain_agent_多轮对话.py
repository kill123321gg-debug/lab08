import os
from re import search
from langchain_ollama import ChatOllama
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_tavily import TavilySearch
from langchain.tools import tool
from langchain.agents import create_agent

# 1. 基础配置
os.environ["OLLAMA_HOST"] = "127.0.0.1:11434"
os.environ["TAVILY_API_KEY"] = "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"

llm = ChatOllama(
    model="qwen3:0.6b",
    temperature=0.2
)

# 2. 工具定义
# search_tool = DuckDuckGoSearchRun()
search_tool = TavilySearch(max_results=3)

@tool
def calculator(expression: str) -> str:
    """用于数学计算，例如 2+2, 10*5"""
    try:
        return str(eval(expression))
    except Exception:
        return "计算错误"

tools = [search_tool, calculator]

# 3. 系统提示词
SYSTEM_PROMPT = """
你是一个严谨的AI助手，请严格遵守：

1. 对于事实性问题（时间、地点、人物、事件）：
   - 优先使用工具获取信息
   - 如果没有可靠依据，不要猜测

2. 如果不确定，请明确回答：
   “我不确定，需要进一步查询资料”

3. 禁止编造事实或给出未经验证的信息

4. 回答要简洁、准确、基于已知信息
"""

# 4. 创建 Agent
agent = create_agent(
    model=llm,
    tools=tools
)

# 5. 简单搜索触发器（降低幻觉）
def need_search(query: str) -> bool:
    keywords = ["什么时候", "哪里", "谁", "时间", "地点", "发布", "哪年"]
    return any(k in query for k in keywords)

# 6. 多轮对话
messages = [("system", SYSTEM_PROMPT)]

print("AI Agent 已启动（输入 exit 退出）\n")

while True:
    user_input = input("你：")

    if user_input.lower() == "exit":
        break

    messages.append(("user", user_input))

    # 如果是事实性问题，先强制搜索
    if need_search(user_input):
        try:
            result = search_tool.run(user_input)
            messages.append(("system", f"参考信息：{result}"))
        except Exception:
            pass

    # 调用 Agent
    response = agent.invoke({
        "messages": messages
    })

    ai_msg = response["messages"][-1].content
    print("AI：", ai_msg)

    messages.append(("assistant", ai_msg))