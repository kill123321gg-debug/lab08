import os
from langchain_ollama import ChatOllama
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_tavily import TavilySearch
from langchain.agents import create_agent

os.environ["OLLAMA_HOST"] = "127.0.0.1:11434"
os.environ["TAVILY_API_KEY"] = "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"

# 1. 定义 Ollama 模型
llm = ChatOllama(model="qwen3:0.6b")

# 2. 定义工具
# tools = [DuckDuckGoSearchRun()]
tools = [TavilySearch(max_results=3)]

# 3. 构建 ReAct Agent
agent = create_agent(llm, tools)

# 4. 应用ReAct Agent问答
question = "2026世界杯在哪里举办？"
response = agent.invoke({"messages": [("user", question)]})
# print(response)
print("Agent调用工具回答:", response["messages"][-1].content)