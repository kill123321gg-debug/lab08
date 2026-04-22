# AI Agent 数字人

基于 Ollama 本地大语言模型和 Edge-TTS 语音合成的数字人对话系统。

## 功能特性

- **本地大模型对话**：集成 Ollama，支持 Qwen3、DeepSeek-R1 等本地模型
- **语音合成播报**：使用 Microsoft Edge-TTS 进行语音输出
- **语音识别输入**：支持浏览器 Web Speech API 语音输入
- **智能工具调用**：
  - 获取当前时间
  - 查询天气（支持国内主要城市）
  - 查询 A 股股票价格
  - 发送电子邮件
  - 发送钉钉消息
- **多语言支持**：支持普通话、粤语、英语、日语、韩语等 14 种语言
- **会话记忆**：支持多轮对话上下文记忆
- **LangChain重构版**：使用LangChain组件实现，包含LCEL Chain、@tool装饰器、JsonOutputParser

## 技术栈

- **后端**：Python Flask
- **前端**：原生 HTML/CSS/JavaScript
- **AI 模型**：Ollama (Qwen3/DeepSeek-R1)
- **语音合成**：Microsoft Edge-TTS
- **框架**：LangChain (可选重构版本)

## 版本说明

### 原版 (app.py)
- 使用 `requests.post` 调用 Ollama API
- JSON Schema 形式的工具定义

### LangChain重构版 (app_langchain.py)
- 使用 `langchain_ollama.ChatOllama` 替换 `requests.post`
- 使用 `@tool` 装饰器重新定义工具函数
- 构建 LCEL Chain
- 使用 `RunnableWithMessageHistory` 添加会话记忆
- 使用 `JsonOutputParser` 解析输出

## 环境要求

- Python 3.8+
- Ollama 服务（本地运行）
- 支持 Web Speech API 的现代浏览器

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt

# 额外安装 LangChain 相关依赖
pip install langchain langchain-core langchain-community langchain-ollama
```

### 2. 配置环境变量

创建 `.env` 文件，配置以下内容：

```bash
# 邮件服务配置（如需发送邮件功能）
SMTP_SERVER=smtp.qq.com
SMTP_PORT=587
SMTP_USERNAME=your_email@qq.com
SMTP_PASSWORD=your_authorization_code
FROM_EMAIL=your_email@qq.com
FROM_NAME=AI Agent

# Ollama 服务地址
OLLAMA_URL=http://127.0.0.1:11434/api/chat

# 钉钉Webhook（可选）
DINGTALK_WEBHOOK=https://oapi.dingtalk.com/robot/send?access_token=xxx

# Edge-TTS 语音参数
EDGE_TTS_RATE=+0%
EDGE_TTS_VOLUME=+0%
EDGE_TTS_PITCH=+0Hz

# 服务器配置
HOST=127.0.0.1
PORT=3000
```

### 3. 启动 Ollama

确保 Ollama 服务正在运行：

```bash
# 启动 Ollama 服务
ollama serve

# 下载模型（根据需要选择）
ollama pull qwen3:8b
ollama pull deepseek-r1:7b
```

### 4. 启动应用

#### 原版
```bash
python app.py
```

#### LangChain重构版
```bash
python app_langchain.py
```

### 5. 访问界面

打开浏览器访问：`http://127.0.0.1:3000`

## 使用说明

### 对话交互

1. 在文本框中输入想说的话
2. 点击"发送"按钮或按 Enter 键提交
3. 数字人会自动回答并进行语音播报

### 工具调用示例

- **查询时间**："现在几点了？"
- **查询天气**："北京天气怎么样？"
- **查询股票**："600519现在价格多少？"
- **发送邮件**：发送邮件到 xxx@xxx.com，主题是...
- **发送钉钉**：发钉钉消息给...

## LangChain重构细节

### 1. 替换Ollama调用方式
```python
# 原版
response = requests.post(OLLAMA_URL, json=payload, timeout=120)

# LangChain版
from langchain_ollama import ChatOllama
llm = ChatOllama(model="qwen3:8b", temperature=0.2)
```

### 2. 使用@tool装饰器定义工具
```python
from langchain_core.tools import tool

@tool
def get_time() -> str:
    """获取当前系统时间"""
    # 实现逻辑
    return json.dumps(result)

@tool
def get_weather(city_name: str) -> str:
    """查询指定城市的天气信息"""
    # 实现逻辑
    return json.dumps(result)

# 绑定工具到模型
llm_with_tools = llm.bind_tools(TOOLS)
```

### 3. 构建LCEL Chain
```python
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables.history import RunnableWithMessageHistory

prompt = ChatPromptTemplate.from_messages([
    ("system", SYSTEM_PROMPT),
    MessagesPlaceholder(variable_name="history", optional=True),
    ("human", "{input}"),
    MessagesPlaceholder(variable_name="agent_scratchpad", optional=True),
])

chain = prompt | llm_with_tools
```

### 4. 添加会话记忆
```python
from langchain_community.chat_message_histories import ChatMessageHistory

chain_with_history = RunnableWithMessageHistory(
    chain,
    get_session_history,
    input_messages_key="input",
    history_messages_key="history",
)
```

### 5. 添加输出解析
```python
from langchain_core.output_parsers import JsonOutputParser

output_parser = JsonOutputParser()
```

## API接口

### POST /api/chat
聊天接口

```json
{
    "model": "qwen3:8b",
    "language": "zh-CN",
    "session_id": "user123",
    "messages": [
        {"role": "user", "content": "你好"}
    ]
}
```

### POST /api/tts
语音合成接口

```json
{
    "text": "你好，我是数字人",
    "language": "zh-CN"
}
```

## 效果截图

详见 GitHub 仓库：https://github.com/kill123321gg-debug/lab08

## License

MIT
