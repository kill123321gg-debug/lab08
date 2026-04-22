"""
实验8-1: 对比直接调用ollama本地大模型回答和Agent调用工具回答的区别
问题：qwen3.6模型什么时候发布的？

运行方式：
1. 确保已安装必要的库：
   pip install langchain langchain-ollama langchain-tavily tavily

2. 运行脚本：
   python lab8-1.py
"""

import os
from langchain_ollama import ChatOllama
from langchain_tavily import TavilySearch
from langchain.agents import create_agent

# 设置环境变量
os.environ["OLLAMA_HOST"] = "127.0.0.1:11434"
os.environ["TAVILY_API_KEY"] = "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"

# 定义 Ollama 模型
llm = ChatOllama(model="qwen3:0.6b")

# 问题
question = "qwen3.6模型什么时候发布的？"

# ============================================================
# 方法1: 直接调用Ollama本地大模型回答
# ============================================================
print("=" * 60)
print("方法1: 直接调用Ollama本地大模型回答")
print("=" * 60)

direct_response = llm.invoke(question)
direct_answer = direct_response.content
print(f"问题: {question}")
print(f"回答: {direct_answer}")
print()

# ============================================================
# 方法2: Agent调用工具(Tavily搜索)回答
# ============================================================
print("=" * 60)
print("方法2: Agent调用工具(Tavily搜索)回答")
print("=" * 60)

# 定义工具
tools = [TavilySearch(max_results=3)]

# 构建ReAct Agent
agent = create_agent(llm, tools)

# Agent问答
agent_response = agent.invoke({"messages": [("user", question)]})
agent_answer = agent_response["messages"][-1].content
print(f"问题: {question}")
print(f"回答: {agent_answer}")
print()

# ============================================================
# 输出结果对比到txt文件
# ============================================================
output_content = f"""========================================
实验8-1: 直接调用大模型 vs Agent调用工具回答对比
========================================

问题: {question}

----------------------------------------
方法1: 直接调用Ollama本地大模型回答
----------------------------------------
{direct_answer}

----------------------------------------
方法2: Agent调用工具(Tavily搜索)回答
----------------------------------------
{agent_answer}

----------------------------------------
对比分析
----------------------------------------
直接调用方式: 模型基于训练数据回答，可能无法获取最新信息
Agent调用工具方式: 模型能够使用搜索工具获取实时信息，答案更准确
"""

# 写入txt文件
output_file = "lab8-1_output.txt"
with open(output_file, "w", encoding="utf-8") as f:
    f.write(output_content)

print("=" * 60)
print(f"结果已保存到: {output_file}")
print("=" * 60)
