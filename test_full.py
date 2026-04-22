import sys
import os
sys.path.insert(0, r"D:\智能应用系统设计\实验8 LangChain框架（2）\lab08\ai-agent")
os.chdir(r"D:\智能应用系统设计\实验8 LangChain框架（2）\lab08\ai-agent")

print("=== 测试1: 导入所有模块 ===")

# 模拟app.py的导入
import json
import re
import asyncio
import smtplib
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr

print("基础模块OK")

import requests
print("requests OK")

import edge_tts
print("edge_tts OK")

from flask import Flask
print("Flask OK")

from langchain_ollama import ChatOllama
print("ChatOllama OK")

from langchain_core.messages import HumanMessage, AIMessage
print("messages OK")

from langchain_core.tools import tool
print("tool OK")

from langchain_core.runnables.history import RunnableWithMessageHistory
print("RunnableWithMessageHistory OK")

from langchain_core.output_parsers import JsonOutputParser
print("JsonOutputParser OK")

from langchain_community.chat_message_histories import ChatMessageHistory
print("ChatMessageHistory OK")

print("=== 测试2: 加载工具 ===")

# 加载工具
@tool
def get_time():
    return json.dumps({"code": 200, "data": {}})

print("get_time OK")

@tool
def get_weather(city_name: str):
    return json.dumps({"code": 200, "data": {}})

print("get_weather OK")

print("=== 测试3: 创建Flask app ===")

app = Flask(__name__)
print("Flask app创建成功!")

print("=== 所有测试通过! ===")
