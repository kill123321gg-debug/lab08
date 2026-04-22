# 测试脚本
import sys
import os
sys.path.insert(0, r"D:\智能应用系统设计\实验8 LangChain框架（2）\lab08\ai-agent")
os.chdir(r"D:\智能应用系统设计\实验8 LangChain框架（2）\lab08\ai-agent")

print("开始测试...")
print(f"当前目录: {os.getcwd()}")
print(f"Python: {sys.executable}")

# 测试导入Flask
try:
    from flask import Flask
    print("Flask导入成功")
except Exception as e:
    print(f"Flask导入失败: {e}")

# 测试导入LangChain
try:
    from langchain_ollama import ChatOllama
    print("ChatOllama导入成功")
except Exception as e:
    print(f"ChatOllama导入失败: {e}")

print("测试完成")
