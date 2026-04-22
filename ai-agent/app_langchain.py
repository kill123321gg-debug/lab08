# -*- coding: utf-8 -*-
"""
数字人Agent - LangChain重构版本
使用LangChain组件实现：
1. ChatOllama 替换 requests.post
2. @tool 装饰器定义工具
3. LCEL Chain
4. RunnableWithMessageHistory 会话记忆
5. JsonOutputParser 输出解析
"""

import os
import json
import re
import asyncio
import smtplib
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr
from typing import Optional

import requests
import edge_tts
from flask import Flask, request, jsonify, Response, send_from_directory

from langchain_ollama import ChatOllama
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage
from langchain_core.tools import tool
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_core.output_parsers import JsonOutputParser

# ============================================================
# 配置
# ============================================================
print("正在启动 LangChain Agent...")

app = Flask(__name__, static_folder="public")

HOST = os.environ.get("HOST", "0.0.0.0")
PORT = int(os.environ.get("PORT", "5000"))
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434/api/chat")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen3:8b")
DINGTALK_WEBHOOK = os.environ.get("DINGTALK_WEBHOOK", "")

PUBLIC_DIR = os.path.join(os.path.dirname(__file__), "public")
RESOURCES_DIR = os.path.join(os.path.dirname(__file__), "resources")

# TTS配置
EDGE_TTS_RATE = os.environ.get("EDGE_TTS_RATE", "+0%")
EDGE_TTS_VOLUME = os.environ.get("EDGE_TTS_VOLUME", "+0%")
EDGE_TTS_PITCH = os.environ.get("EDGE_TTS_PITCH", "+0Hz")

LANGUAGE_PROMPTS = {
    "zh-CN": "你是一个友善的数字人助手。",
    "en-US": "You are a friendly digital assistant.",
}

LANGUAGE_TTS_VOICES = {
    "zh-CN": "zh-CN-XiaoxiaoNeural",
    "en-US": "en-US-JennyNeural",
    "ja-JP": "ja-JP-NanamiNeural",
    "ru-RU": "ru-RU-SvetlanaNeural",
}

# 城市代码映射
CITY_CODE_MAP: dict[str, str] = {}
FALLBACK_CITY_CODE_MAP = {
    "北京": "101010100",
    "上海": "101020100",
    "广州": "101280101",
    "深圳": "101280601",
    "杭州": "101210101",
    "重庆": "101040100",
    "成都": "101270101",
    "武汉": "101200101",
}


# ============================================================
# 步骤1: 加载城市代码
# ============================================================
def load_city_codes() -> None:
    """加载城市代码映射"""
    try:
        response = requests.get("http://cdn.sojson.com/_city.json", timeout=5)
        response.raise_for_status()
        for city in response.json():
            city_name = city.get("city_name")
            city_code = city.get("city_code")
            if city_name and city_code:
                CITY_CODE_MAP[city_name] = city_code
    except Exception:
        CITY_CODE_MAP.update(FALLBACK_CITY_CODE_MAP)


load_city_codes()


# ============================================================
# 步骤2: 使用 @tool 装饰器定义工具
# ============================================================
@tool
def get_time() -> str:
    """
    获取当前系统时间。
    当用户询问当前时间、时间时必须调用此工具，禁止自己回答。

    Returns:
        str: JSON格式的时间信息，包含当前时间、日期、星期
    """
    now = datetime.now()
    weekdays = ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"]
    result = {
        "code": 200,
        "msg": "查询成功",
        "data": {
            "current_time": now.strftime("%H:%M:%S"),
            "current_date": now.strftime("%Y-%m-%d"),
            "weekday": now.strftime("%A"),
            "weekday_cn": weekdays[now.weekday()],
            "full_datetime": now.strftime("%Y-%m-%d %H:%M:%S"),
        },
    }
    return json.dumps(result, ensure_ascii=False)


@tool
def get_weather(city_name: str) -> str:
    """
    查询指定城市的天气信息。
    当用户询问天气时必须调用此工具，需要传入明确的城市名称，禁止编造数据。

    Args:
        city_name: 城市名称，例如：北京、上海、广州、深圳

    Returns:
        str: JSON格式的天气信息，包含温度、湿度、天气状况
    """
    if not CITY_CODE_MAP:
        load_city_codes()

    city_name = (city_name or "").strip()
    if city_name not in CITY_CODE_MAP:
        return json.dumps({"code": 404, "msg": f"未找到城市：{city_name}", "data": None}, ensure_ascii=False)

    try:
        response = requests.get(
            f"http://t.weather.sojson.com/api/weather/city/{CITY_CODE_MAP[city_name]}",
            timeout=5,
        )
        response.raise_for_status()
        data = response.json()
        result = {
            "code": 200,
            "msg": "查询成功",
            "data": {
                "city": data["cityInfo"]["city"],
                "temperature": data["data"]["wendu"],
                "humidity": data["data"]["shidu"],
                "today_weather": data["data"]["forecast"][0]["type"],
                "low_temperature": data["data"]["forecast"][0]["low"],
                "high_temperature": data["data"]["forecast"][0]["high"],
            },
        }
        return json.dumps(result, ensure_ascii=False)
    except Exception as error:
        return json.dumps({"code": 500, "msg": f"天气查询失败：{error}", "data": None}, ensure_ascii=False)


@tool
def get_stock_price(ticker: str) -> str:
    """
    查询中国A股股票的实时价格信息。
    当用户询问股票价格、股价或行情时必须调用此工具，需要传入明确的股票代码。

    Args:
        ticker: 股票代码，例如：600519（茅台）、000001（平安）、300750（宁德时代）

    Returns:
        str: JSON格式的股票信息，包含当前价格、涨跌幅等
    """
    ticker = str(ticker or "").strip()
    if not ticker:
        return json.dumps({"code": 400, "msg": "股票代码不能为空", "data": None}, ensure_ascii=False)

    try:
        if ticker.startswith("6"):
            code = f"sh{ticker}"
        else:
            code = f"sz{ticker}"

        url = f"https://hq.sinajs.cn/list={code}"
        headers = {"Referer": "https://finance.sina.com/"}
        res = requests.get(url, headers=headers, timeout=5)
        res.raise_for_status()

        data = res.text.split('"')[1].split(',')

        if len(data) < 3:
            return json.dumps({"code": 404, "msg": f"未找到股票：{ticker}", "data": None}, ensure_ascii=False)

        result = {
            "name": data[0],
            "ticker": ticker,
            "current_price": float(data[3]),
            "open": float(data[1]),
            "last_close": float(data[2]),
            "high": float(data[4]),
            "low": float(data[5]),
            "change_percent": round((float(data[3]) - float(data[2])) / float(data[2]) * 100, 2),
        }
        return json.dumps({"code": 200, "msg": "查询成功", "data": result}, ensure_ascii=False)
    except Exception as error:
        return json.dumps({"code": 500, "msg": f"股价查询失败：{error}", "data": None}, ensure_ascii=False)


@tool
def send_email_tool(to_email: str, subject: str, body: str) -> str:
    """
    发送电子邮件。
    当用户要求发送邮件时调用此工具。

    Args:
        to_email: 收件人邮箱地址，例如：example@example.com
        subject: 邮件主题
        body: 邮件正文内容

    Returns:
        str: JSON格式的发送结果
    """
    # 邮箱格式验证
    if not re.match(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$", to_email or ""):
        return json.dumps({"code": 400, "msg": f"邮箱格式不合法：{to_email}", "data": None}, ensure_ascii=False)
    
    if not subject or not body:
        return json.dumps({"code": 400, "msg": "邮件主题和正文不能为空", "data": None}, ensure_ascii=False)

    smtp_server = os.environ.get("SMTP_SERVER", "smtp.qq.com")
    smtp_port = int(os.environ.get("SMTP_PORT", "587"))
    smtp_username = os.environ.get("SMTP_USERNAME", "")
    smtp_password = os.environ.get("SMTP_PASSWORD", "")
    from_email = os.environ.get("FROM_EMAIL", "")
    from_name = os.environ.get("FROM_NAME", "AI Agent")

    if not smtp_username or not smtp_password or not from_email:
        return json.dumps({"code": 500, "msg": "邮件服务配置不完整", "data": None}, ensure_ascii=False)

    try:
        message = MIMEMultipart()
        message["From"] = formataddr((from_name, from_email))
        message["To"] = to_email
        message["Subject"] = subject
        message.attach(MIMEText(body, "plain", "utf-8"))

        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(smtp_username, smtp_password)
        server.sendmail(from_email, [to_email], message.as_string())
        server.quit()

        result = {
            "code": 200,
            "msg": "邮件发送成功",
            "data": {
                "to_email": to_email,
                "subject": subject,
                "sent_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            },
        }
        return json.dumps(result, ensure_ascii=False)
    except Exception as error:
        return json.dumps({"code": 500, "msg": f"邮件发送失败：{error}", "data": None}, ensure_ascii=False)


@tool
def send_dingtalk(content: str) -> str:
    """
    发送钉钉消息。
    当用户要求发送钉钉消息时，只有拿到明确的正文内容才调用此工具。

    Args:
        content: 钉钉消息内容

    Returns:
        str: JSON格式的发送结果
    """
    if not DINGTALK_WEBHOOK:
        return json.dumps({"code": 500, "msg": "钉钉Webhook未配置", "data": None}, ensure_ascii=False)
    
    if not content or not content.strip():
        return json.dumps({"code": 400, "msg": "消息内容不能为空", "data": None}, ensure_ascii=False)

    # 处理内容，添加前缀
    text = content.strip()
    if not text.startswith("AI Agent："):
        text = f"AI Agent：{text}"

    try:
        response = requests.post(
            DINGTALK_WEBHOOK,
            json={
                "msgtype": "text",
                "text": {"content": text},
            },
            timeout=10,
        )
        response.raise_for_status()
        result = response.json()

        if result.get("errcode") == 0:
            return json.dumps({
                "code": 200,
                "msg": "钉钉消息发送成功",
                "data": {"sent_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S")},
            }, ensure_ascii=False)

        return json.dumps({
            "code": 500,
            "msg": f"钉钉消息发送失败：{result.get('errmsg', '未知错误')}",
            "data": result,
        }, ensure_ascii=False)
    except Exception as error:
        return json.dumps({"code": 500, "msg": f"钉钉消息发送失败：{error}", "data": None}, ensure_ascii=False)


# 工具列表
TOOLS = [get_time, get_weather, get_stock_price, send_email_tool, send_dingtalk]


# ============================================================
# 步骤3: 创建ChatOllama模型
# ============================================================
llm = ChatOllama(
    model=OLLAMA_MODEL,
    temperature=0.2,
    base_url=OLLAMA_URL,
)

# 绑定工具到模型
llm_with_tools = llm.bind_tools(TOOLS)


# ============================================================
# 步骤4: 系统提示词
# ============================================================
SYSTEM_PROMPT = """你是一个友善的数字人助手。

你现在以 '本地智能聊天数字人' 的身份与用户对话。要求：
- 回答自然，不要机械列条目，除非用户明确需要。
- 默认简洁，适当体现情绪和陪伴感。
- 如果用户在做口语聊天，就像真人一样接话。

工具使用规则：
- 用户询问时间时必须调用 get_time，禁止自己回答。
- 用户询问天气时必须调用 get_weather，并传入明确城市名，禁止编造数据。
- 用户询问股票价格、股价或行情时必须调用 get_stock_price，并传入明确股票代码，禁止编造数据。
- 用户要求发送邮件时必须调用 send_email_tool。
- 用户要求发送钉钉消息时，只有拿到明确正文才调用 send_dingtalk。
"""


# ============================================================
# 步骤5: 构建LCEL Chain
# ============================================================
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder

# 创建提示词模板
prompt = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    MessagesPlaceholder(variable_name="history", optional=True),
    ("human", "{input}"),
    MessagesPlaceholder(variable_name="agent_scratchpad", optional=True),
])

# 构建Chain: prompt -> llm_with_tools
chain = prompt | llm_with_tools


# ============================================================
# 步骤6: 添加会话记忆 (RunnableWithMessageHistory)
# ============================================================
from langchain_community.chat_message_histories import ChatMessageHistory

# 会话历史存储
session_history_store = {}


def get_session_history(session_id: str) -> ChatMessageHistory:
    """获取指定会话的历史记录"""
    if session_id not in session_history_store:
        session_history_store[session_id] = ChatMessageHistory()
    return session_history_store[session_id]


# 带记忆的Chain
chain_with_history = RunnableWithMessageHistory(
    chain,
    get_session_history,
    input_messages_key="input",
    history_messages_key="history",
)


# ============================================================
# 步骤7: 输出解析器 (JsonOutputParser)
# ============================================================
output_parser = JsonOutputParser()


# ============================================================
# 辅助函数
# ============================================================
def strip_think_tags(text: str) -> str:
    """移除<think>标签"""
    return re.sub(r"</?think>", "", text or "")


def extract_dingtalk_content(text: str) -> str:
    """提取钉钉消息内容"""
    cleaned = (text or "").strip()
    for separator in ("：", ":"):
        if separator in cleaned:
            _, content = cleaned.split(separator, 1)
            content = content.strip()
            if content:
                return content
    return cleaned


def should_send_direct_dingtalk(message: str) -> bool:
    """判断是否直接发送钉钉"""
    lowered = message.lower()
    return "钉钉" in message or "dingtalk" in lowered


def should_block_dingtalk(content: str) -> bool:
    """判断是否需要阻止发送钉钉"""
    cleaned = content.strip()
    generic_commands = {"发钉钉", "发送钉钉", "发个钉钉", "发送钉钉消息", "发钉钉消息", "dingtalk"}
    return not cleaned or cleaned.lower() in generic_commands


# ============================================================
# TTS功能
# ============================================================
async def generate_speech(text: str, voice: str) -> bytes:
    """生成语音"""
    communicate = edge_tts.Communicate(
        text,
        voice,
        rate=EDGE_TTS_RATE,
        volume=EDGE_TTS_VOLUME,
        pitch=EDGE_TTS_PITCH,
    )
    chunks = []
    async for chunk in communicate.stream():
        if chunk.get("type") == "audio":
            chunks.append(chunk["data"])
    return b"".join(chunks)


# ============================================================
# API路由
# ============================================================
@app.route("/api/chat", methods=["POST"])
def api_chat():
    """聊天接口"""
    try:
        body = request.get_json(silent=True) or {}
        model = body.get("model") or OLLAMA_MODEL
        language = body.get("language") or "zh-CN"
        messages = body.get("messages") if isinstance(body.get("messages"), list) else []
        session_id = body.get("session_id", "default")

        # 获取最新用户消息
        user_message = ""
        for msg in reversed(messages):
            if msg.get("role") == "user":
                user_message = str(msg.get("content", "")).strip()
                break

        # 处理直接发送钉钉
        if should_send_direct_dingtalk(user_message):
            content = extract_dingtalk_content(user_message)
            if should_block_dingtalk(content):
                return jsonify({"reply": "请告诉我你要发送到钉钉群的具体内容，我确认后再发送。"})

            result = send_dingtalk.invoke({"content": content})
            result_dict = json.loads(result)
            if result_dict.get("code") == 200:
                return jsonify({"reply": "钉钉消息已发送。"})
            return jsonify({"reply": f"钉钉消息发送失败：{result_dict.get('msg', '未知错误')}"})

        # 转换消息格式
        chat_messages = []
        for msg in messages:
            role = msg.get("role", "user")
            content = msg.get("content", "")
            if role == "user":
                chat_messages.append(HumanMessage(content=content))
            elif role == "assistant":
                chat_messages.append(AIMessage(content=content))

        # 调用Chain
        response = chain_with_history.invoke(
            {"input": chat_messages[-1].content if chat_messages else ""},
            config={"configurable": {"session_id": session_id}}
        )

        # 检查是否需要调用工具
        if hasattr(response, "tool_calls") and response.tool_calls:
            # 工具调用逻辑
            tool_messages = []
            for tool_call in response.tool_calls:
                tool_name = tool_call["name"]
                tool_args = tool_call.get("args", {})
                
                # 执行工具
                for t in TOOLS:
                    if t.name == tool_name:
                        tool_result = t.invoke(tool_args)
                        tool_messages.append(
                            {"role": "tool", "content": tool_result, "tool_call_id": tool_call["id"]}
                        )
                        break

            # 将工具结果加入上下文，再次调用
            # 简化处理：直接返回工具结果让用户知道
            last_tool_result = tool_messages[-1] if tool_messages else {}
            return jsonify({"reply": f"已执行工具: {tool_name}，结果: {last_tool_result.get('content', '')}"})

        # 直接返回回答
        return jsonify({"reply": strip_think_tags(response.content)})

    except Exception as error:
        return jsonify({"error": "INTERNAL_ERROR", "message": str(error)}), 500


@app.route("/api/tts", methods=["POST"])
def api_tts():
    """TTS接口"""
    try:
        body = request.get_json(silent=True) or {}
        text = body.get("text", "")
        language = body.get("language", "zh-CN")
        voice = LANGUAGE_TTS_VOICES.get(language, LANGUAGE_TTS_VOICES["zh-CN"])

        if not text:
            return jsonify({"error": "TEXT_REQUIRED", "message": "Text is required."}), 400

        audio_data = asyncio.run(generate_speech(text, voice))
        return Response(audio_data, mimetype="audio/mpeg")
    except Exception as error:
        return jsonify({"error": "TTS_ERROR", "message": str(error)}), 500


@app.route("/api/tts-status")
def api_tts_status():
    """TTS状态"""
    return jsonify({"ready": True, "voice": "Microsoft Edge-TTS"})


@app.route("/")
def index():
    return send_from_directory(PUBLIC_DIR, "index.html")


@app.route("/resources/<path:filename>")
def resources(filename: str):
    return send_from_directory(RESOURCES_DIR, filename)


@app.route("/<path:filename>")
def public_files(filename: str):
    return send_from_directory(PUBLIC_DIR, filename)


if __name__ == "__main__":
    app.run(host=HOST, port=PORT, debug=False)
