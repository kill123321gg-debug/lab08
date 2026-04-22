# 测试导入
try:
    from langchain_ollama import ChatOllama
    from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
    from langchain_core.tools import tool
    from langchain_core.runnables.history import RunnableWithMessageHistory
    from langchain_core.output_parsers import JsonOutputParser
    print("所有LangChain模块导入成功!")
except Exception as e:
    print(f"导入错误: {e}")
