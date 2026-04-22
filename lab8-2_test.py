"""
lab8-2 测试脚本：验证多轮对话Agent
"""
import sys
import os
from langchain_ollama import ChatOllama
from langchain_tavily import TavilySearch
from langchain.tools import tool
from langchain.agents import create_agent

# 步骤1: 导入模块（已在上方导入）

# 步骤2: 连接本地大模型
os.environ["OLLAMA_HOST"] = "127.0.0.1:11434"
os.environ["TAVILY_API_KEY"] = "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"

llm = ChatOllama(
    model="qwen3:8b",
    temperature=0.2
)

# 步骤3: 添加工具
# 搜索工具（Tavily）
search_tool = TavilySearch(max_results=3)

# 计算器工具
@tool
def calculator(expression: str) -> str:
    """用于数学计算，例如 2+2, 10*5, 3**2"""
    try:
        return str(eval(expression))
    except Exception:
        return "计算错误"

tools = [search_tool, calculator]

# 步骤4: 创建Agent
agent = create_agent(
    model=llm,
    tools=tools
)

# 步骤5: 系统提示词
SYSTEM_PROMPT = """
你是一个严谨的AI助手，请严格遵守以下规则：

1. 对于事实性问题（时间、地点、人物、事件）：
   - 优先使用工具获取信息
   - 如果没有可靠依据，不要猜测

2. 如果不确定，请明确回答：
   "我不确定，需要进一步查询资料"

3. 禁止编造事实或给出未经验证的信息

4. 回答要简洁、准确、基于已知信息
"""

# 步骤6: 强制搜索机制
def need_search(query: str) -> bool:
    keywords = ["什么时候", "哪里", "谁", "时间", "地点", "发布", "哪年", "哪天"]
    return any(k in query for k in keywords)

# 输出到文件
output_lines = []

def log(msg):
    print(msg)
    output_lines.append(msg)

# 步骤7: 多轮对话测试
messages = [("system", SYSTEM_PROMPT)]

log("="*60)
log("AI Agent 测试开始")
log("="*60)

# 测试用例
test_questions = [
    "qwen3.6模型什么时候发布的？",  # 事实性问题 - 需搜索
    "2+3*5等于多少？",             # 数学计算
    "中国首都是哪里？",              # 事实性问题 - 需搜索
]

for question in test_questions:
    log(f"\n{'='*40}")
    log(f"测试问题: {question}")
    log(f"{'='*40}")
    
    messages.append(("user", question))
    
    # 强制搜索检测
    if need_search(question):
        log("[触发强制搜索...]")
        try:
            search_result = search_tool.run(question)
            log(f"[搜索结果: {search_result[:100]}...]")
            messages.append(("system", f"参考信息：{search_result}"))
        except Exception as e:
            log(f"[搜索出错: {e}]")
    
    # 调用Agent
    response = agent.invoke({"messages": messages})
    ai_msg = response["messages"][-1].content
    log(f"AI回答: {ai_msg}")
    
    messages.append(("assistant", ai_msg))
    
    # 清空上下文，测试下一个问题
    messages = messages[:1]

log("\n" + "="*60)
log("测试完成！")
log("="*60)

# 写入文件
with open("lab8-2_output.txt", "w", encoding="utf-8") as f:
    f.write("\n".join(output_lines))
print("\n结果已保存到 lab8-2_output.txt")
