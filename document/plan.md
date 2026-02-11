# Gen AI Orchestrator - Intent Recognition Service 设计文档

> **📋 Document Status**: Original Design Document (Reference)
>
> **Last Updated**: 2024-01-XX (Original POC Phase)
>
> **Current Status**: This document represents the original design plan for the Orchestrator POC phase with Mock Agents.
>
> **Implementation Status**: ✅ Orchestrator fully implemented with real agents
>
> **See**: [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md) for current system status and what was actually implemented.

---

## 1. 概述

### 1.1 项目背景
根据 AD_118 和 AD - Gen AI Orchestrator 的决策，我们需要构建一个 Orchestrator 服务作为 DSCore AI Agent 生态系统的入口点。该服务负责：
- 接收用户自然语言输入
- 识别用户意图 (Intent Recognition)
- 通过 A2A 协议将请求转发到对应的 AI Agent

### 1.2 技术栈选择
| 组件 | 技术选型 | 理由 |
|------|---------|------|
| 编程语言 | Python 3.11+ | AD_127 决定支持 Python 构建 AI Agent |
| Web 框架 | FastAPI | 高性能、原生异步支持、OpenAPI 自动生成 |
| LLM 框架 | LangChain 1.0+ | 官方首个长期稳定版本，生态完善 |
| LLM 模型 | Google Gemini (国际) / 阿里云通义 (中国) | 公司 GCP 部署标准 + 中国区兼容 |
| 通信协议 | HTTP/JSON-RPC (A2A) | AD_127 决定 AI Agent 使用 HTTP 实现 A2A |
| Intent 配置 | JSON | 类型安全，适合程序生成和验证 |

### 1.3 核心设计原则
1. **可扩展性**: 新增 Intent 和 Agent 不需要修改 Orchestrator 代码
2. **可靠性**: 通过测试驱动保证 Intent 识别准确率
3. **可追溯性**: 每个 Intent 决策都可解释和追踪

---

## 2. 系统架构

### 2.1 整体架构
```
┌─────────────────────────────────────────────────────────────────┐
│                        Frontend (Flutter)                        │
└─────────────────────────────────────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────┐
│                        IBS Gateway                               │
│              (Authentication, S2S Auth, Routing)                │
└─────────────────────────────────────────────────────────────────┘
                                 │
                                 ▼
┌─────────────────────────────────────────────────────────────────┐
│                     Orchestrator Service                         │
│  ┌─────────────┐  ┌──────────────┐  ┌─────────────────────────┐ │
│  │   FastAPI   │  │Intent Engine │  │   A2A Client            │ │
│  │   Server    │◄─┤  (LangChain) ├──┤   (Agent Dispatcher)    │ │
│  └─────────────┘  └──────────────┘  └─────────────────────────┘ │
│         │                 │                      │               │
│         ▼                 ▼                      ▼               │
│  ┌─────────────┐  ┌──────────────┐  ┌─────────────────────────┐ │
│  │   Context   │  │    Intent    │  │    Agent Registry       │ │
│  │   Manager   │  │   Registry   │  │    (Agent Cards)        │ │
│  └─────────────┘  └──────────────┘  └─────────────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                                 │
                    ┌────────────┼────────────┐
                    ▼            ▼            ▼
              ┌─────────┐  ┌─────────┐  ┌─────────┐
              │ Agent A │  │ Agent B │  │ Agent N │
              │ (A2A)   │  │ (A2A)   │  │ (A2A)   │
              └─────────┘  └─────────┘  └─────────┘
```

### 2.2 模块职责

| 模块 | 职责 |
|------|------|
| FastAPI Server | HTTP 端点、请求验证、响应格式化 |
| Intent Engine | 调用 LLM 进行意图识别和置信度评分 |
| Context Manager | 管理会话上下文、用户/患者信息 |
| Intent Registry | 存储和管理所有 Intent 定义 |
| Agent Registry | 存储和管理 Agent Cards |
| A2A Client | 实现 A2A 协议，与 Agent 通信 |

---

## 3. Intent 设计 (核心)

### 3.1 Intent 结构定义

根据 AD - Gen AI Orchestrator 的 Q3 决策，Intent 采用 **Advanced Flat** 结构，使用 Category 进行分类。

```python
from pydantic import BaseModel
from typing import Optional, Dict, Any, List

class IntentDefinition(BaseModel):
    """Intent 定义模型"""
    id: str                          # 唯一标识符，如 "create_order"
    name: str                        # Intent 名称，verb_noun 格式
    category: str                    # 分类标签，用于 LLM 筛选
    description: str                 # 详细描述，LLM 用此推断意图
    prerequisite: Optional[str]      # 前置条件，如 "需要提供 patient_id"
    agent_id: str                    # 对应的 Agent ID
    capabilities: List[str]          # 所需能力，映射到 Agent Card
    input_template: Dict[str, Any]   # 输入参数模板
    output_template: Dict[str, Any]  # 输出格式模板
    examples: List[str]              # 示例用户输入（用于 Few-shot）
    negative_examples: List[str]     # 反例（用于区分相似 Intent）
```

### 3.2 Intent 粒度原则

采用 **Use Case 级别** 粒度：
- Intent 代表一个完整的用户任务/工作流
- 命名使用 `verb_noun` 格式
- 每个 Intent 映射到 1 个 Agent

| 粒度 | 示例 | 采纳 |
|------|------|------|
| Domain (粗) | order, treatment, patient | ❌ 不可操作 |
| **Use Case (中)** | create_order, list_patients | ✅ 采纳 |
| Operation (细) | create_order_draft, confirm_order | ❌ 难以维护 |

### 3.3 Intent Category 设计

Category 用于帮助 LLM 快速筛选候选 Intent：

```json
{
  "categories": [
    {
      "name": "order",
      "description": "订单相关操作，包括创建、修改、查询订单"
    },
    {
      "name": "patient",
      "description": "患者相关操作，包括查询患者信息、病历"
    },
    {
      "name": "treatment",
      "description": "治疗计划相关操作"
    },
    {
      "name": "assistant",
      "description": "通用助手功能，如问答、帮助"
    }
  ]
}
```

### 3.4 Intent 示例 (POC 阶段使用 Mock Agent)

POC 阶段使用 Mock Agent 验证架构，后续集成真实 Agent。

```json
{
  "intents": [
    {
      "id": "create_order",
      "name": "create_order",
      "category": "order_management",
      "description": "创建新的订单。用户想要下单购买产品或服务时触发此意图。通常包含产品类型、数量、患者信息等要素。",
      "prerequisite": "需要已选择患者",
      "agent_id": "mock-order-agent",
      "capabilities": ["order.create", "order.draft"],
      "input_template": {
        "patient_id": {"type": "string", "required": true},
        "product_type": {"type": "string", "required": false},
        "quantity": {"type": "integer", "required": false}
      },
      "output_template": {
        "order_id": "string",
        "status": "string",
        "message": "string"
      },
      "examples": [
        "帮我下一个冠修复的订单",
        "我想为这位患者订购一个牙冠",
        "创建一个新订单"
      ],
      "negative_examples": [
        "查看我的订单状态",
        "修改订单地址"
      ]
    },
    {
      "id": "show_patient_info",
      "name": "show_patient_info",
      "category": "patient_management",
      "description": "展示患者信息。用户想要查看某位患者的详细信息、病历、治疗记录时触发。",
      "prerequisite": "需要提供患者标识",
      "agent_id": "mock-showme-agent",
      "capabilities": ["patient.read", "treatment.read"],
      "input_template": {
        "patient_id": {"type": "string", "required": false},
        "query": {"type": "string", "required": true}
      },
      "output_template": {
        "patient_info": "object",
        "treatments": "array"
      },
      "examples": [
        "显示这位患者的信息",
        "查看患者的治疗记录",
        "这个病人的病历是什么"
      ],
      "negative_examples": [
        "创建新患者"
      ]
    },
    {
      "id": "dscore_assistant",
      "name": "dscore_assistant",
      "category": "assistant",
      "description": "通用对话。用户进行闲聊、问候、或询问系统无法处理的问题时触发。",
      "prerequisite": null,
      "agent_id": "mock-chat-agent",
      "capabilities": ["chat.general"],
      "input_template": {
        "message": {"type": "string", "required": true}
      },
      "output_template": {
        "response": "string"
      },
      "examples": [
        "你好",
        "今天天气怎么样",
        "DSCore能做什么",
        "如何注册一个账号"
      ],
      "negative_examples": []
    }
  ]
}
```

### 3.5 Intent 存储与管理

Intent 定义存储在 JSON 文件中，支持：
1. **版本控制**: Git 管理变更历史
2. **热加载**: 支持运行时更新（不重启服务）
3. **验证**: 启动时使用 JSON Schema 验证完整性
4. **类型安全**: Pydantic 模型自动解析和验证

```
/config
  /intents
    order_intents.json
    patient_intents.json
    treatment_intents.json
  /categories
    categories.json
  /agents                     # 每个 Agent 一个文件，便于独立更新
    mock-order-agent.json
    mock-showme-agent.json
    mock-chat-agent.json
  /schemas
    intent_schema.json        # Intent JSON Schema
    agent_schema.json         # Agent Card JSON Schema
```

---

## 4. Intent Recognition 流程

### 4.1 识别流程

```
用户输入
    │
    ▼
┌─────────────────┐
│  数据预处理     │  ← 清洗、纠错、格式化
└─────────────────┘
    │
    ▼
┌─────────────────┐
│  Category 筛选  │  ← 使用 LLM 确定相关 Category
└─────────────────┘
    │
    ▼
┌─────────────────┐
│  Intent 匹配    │  ← Few-shot + CoT 推理
└─────────────────┘
    │
    ▼
┌─────────────────┐
│  置信度评分     │  ← 返回 Score 和 Reasoning
└─────────────────┘
    │
    ▼
┌─────────────────┐
│  意图切换检测   │  ← 多轮对话场景
└─────────────────┘
    │
    ▼
输出: {intent_id, score, reasoning, parameters}
```

### 4.2 Prompt Engineering 策略

#### 4.2.1 System Prompt

```python
INTENT_RECOGNITION_SYSTEM_PROMPT = """
You are an Intent Recognition Engine for a dental healthcare system.

Your task is to analyze user input and determine the most appropriate intent
from the available intent definitions.

Guidelines:
1. Consider the conversation context when determining intent
2. Return a confidence score between 0.0 and 1.0
3. Provide reasoning for your decision
4. If no intent matches with confidence > 0.6, return "unknown_intent"
5. Extract any relevant parameters from the user input

Available Categories:
{categories}

Available Intents (filtered by relevant categories):
{intents}

Response Format (JSON):
{
  "intent_id": "string",
  "confidence": float,
  "reasoning": "string",
  "extracted_parameters": {},
  "alternative_intents": [
    {"intent_id": "string", "confidence": float}
  ]
}
"""
```

#### 4.2.2 Few-shot Examples

每个 Intent 定义中的 `examples` 和 `negative_examples` 用于构建 few-shot prompt。

### 4.3 置信度阈值与行为

根据 AD - Gen AI Orchestrator Q7 决策，采用 **Score-based switching**:

| 置信度范围 | 行为 |
|-----------|------|
| >= 0.8 | 直接执行，转发到 Agent |
| 0.6 - 0.8 | 执行，但记录低置信度日志 |
| 0.4 - 0.6 | 返回备选 Intent 供前端确认 |
| < 0.4 | 返回 unknown_intent，触发 fallback |

### 4.4 多轮对话上下文管理

```python
class ConversationContext(BaseModel):
    """对话上下文"""
    conversation_id: str
    user_context: UserContext       # account_id, user_id
    patient_context: Optional[PatientContext]  # patient_id
    intent_context: IntentContext   # current_intent, reasoning, score, progress
    history: List[Message]          # 对话历史（有长度限制）

class IntentContext(BaseModel):
    """Intent 上下文"""
    current_intent: Optional[str]
    previous_intents: List[str]
    reasoning: str
    confidence: float
    progress: str  # in_progress, completed, failed
```

#### 上下文管理策略

| 策略 | 描述 | 采纳 |
|------|------|------|
| Selective Context | 清理无关/冗长的 Agent 输出 | ✅ Phase 1 |
| Memory Architecture | 存储 Intent/Reasoning/Score | ✅ 必须 |
| Context Quarantine | 按 Intent 分组历史 | ✅ 必须 |
| Hard Cut-off | 限制历史长度 | ✅ 必须 |
| Context Compression | 使用 LLM 摘要历史 | 🔄 Phase 2 |

---

## 5. A2A 协议实现

### 5.1 Agent Card 结构

```python
class AgentCard(BaseModel):
    """A2A Agent Card 定义"""
    id: str
    name: str
    description: str
    version: str
    capabilities: List[str]
    endpoint: str
    input_schema: Dict[str, Any]
    output_schema: Dict[str, Any]
    supported_modalities: List[str]  # text, image, audio
    metadata: Dict[str, Any]
```

### 5.2 A2A 通信实现

使用 HTTP/JSON-RPC 实现 A2A 协议（根据 AD_127 决策）：

```python
from a2a import A2AClient, Task, Message

class AgentDispatcher:
    """Agent 调度器"""

    async def dispatch(
        self,
        intent: RecognizedIntent,
        context: ConversationContext,
        user_passport: str
    ) -> AgentResponse:
        """
        将识别的 Intent 转发到对应的 Agent
        """
        agent_card = await self.registry.get_agent(intent.agent_id)

        task = Task(
            task_id=str(uuid.uuid4()),
            intent=intent.intent_id,
            input=intent.extracted_parameters,
            context={
                "conversation_id": context.conversation_id,
                "user_context": context.user_context.dict(),
                "patient_context": context.patient_context.dict() if context.patient_context else None
            }
        )

        # A2A JSON-RPC 调用
        response = await self.a2a_client.run_task(
            endpoint=agent_card.endpoint,
            task=task,
            passport=user_passport
        )

        return response
```

---

## 6. API 设计

### 6.1 主要端点

```python
from fastapi import FastAPI, Depends
from pydantic import BaseModel

app = FastAPI(title="Gen AI Orchestrator")

class ChatRequest(BaseModel):
    conversation_id: str
    message: str
    patient_id: Optional[str] = None

class ChatResponse(BaseModel):
    conversation_id: str
    intent: Optional[RecognizedIntent]
    response: AgentResponse
    suggestions: Optional[List[str]] = None

@app.post("/api/v1/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    passport: str = Depends(get_passport)
):
    """
    主聊天端点
    """
    pass

@app.get("/api/v1/intents", response_model=List[IntentSummary])
async def list_intents():
    """
    列出所有可用 Intent（用于调试）
    """
    pass

@app.get("/api/v1/agents", response_model=List[AgentCardSummary])
async def list_agents():
    """
    列出所有注册的 Agent
    """
    pass

@app.get("/health")
async def health_check():
    """
    健康检查
    """
    pass
```

### 6.2 SSE 流式响应

根据 AD_122 Q8 决策，使用 SSE 实现流式响应：

```python
from fastapi.responses import StreamingResponse
from sse_starlette.sse import EventSourceResponse

@app.post("/api/v1/chat/stream")
async def chat_stream(request: ChatRequest):
    """
    流式聊天端点
    """
    async def event_generator():
        # 发送 Intent 识别进度
        yield {"event": "intent", "data": {"status": "recognizing"}}

        # 识别完成
        intent = await recognize_intent(request)
        yield {"event": "intent", "data": intent.dict()}

        # 流式 Agent 响应
        async for chunk in dispatch_to_agent_stream(intent):
            yield {"event": "response", "data": chunk}

        yield {"event": "done", "data": {}}

    return EventSourceResponse(event_generator())
```

---

## 7. 项目结构

```
orchestrator/
├── pyproject.toml              # 项目配置 (uv/pip)
├── uv.lock                     # 依赖锁定文件
├── README.md
├── Dockerfile
├── docker-compose.yml
│
├── config/
│   ├── intents/                # Intent 定义 (JSON)
│   │   ├── order_intents.json
│   │   ├── patient_intents.json
│   │   └── poc_intents.json    # POC 阶段测试用
│   ├── categories/
│   │   └── categories.json
│   ├── agents/                 # 每个 Agent 一个文件，便于独立更新
│   │   ├── mock-order-agent.json
│   │   ├── mock-showme-agent.json
│   │   └── mock-chat-agent.json
│   ├── schemas/
│   │   ├── intent_schema.json  # Intent JSON Schema
│   │   └── agent_schema.json   # Agent Card JSON Schema
│   └── settings.json           # 应用配置
│
├── src/
│   └── orchestrator/
│       ├── __init__.py
│       ├── main.py             # FastAPI 入口
│       │
│       ├── api/                # API 层
│       │   ├── __init__.py
│       │   ├── routes/
│       │   │   ├── chat.py         # 聊天端点
│       │   │   ├── chat_stream.py  # SSE 流式端点
│       │   │   ├── intents.py      # Intent 管理端点
│       │   │   └── health.py       # 健康检查
│       │   ├── dependencies.py     # FastAPI 依赖注入
│       │   └── middleware.py       # 中间件 (日志、错误处理)
│       │
│       ├── core/               # 核心业务逻辑
│       │   ├── __init__.py
│       │   ├── intent_engine.py      # Intent 识别引擎
│       │   ├── context_manager.py    # 上下文管理
│       │   ├── agent_dispatcher.py   # Agent 调度
│       │   └── prompt_builder.py     # Prompt 构建
│       │
│       ├── models/             # Pydantic 数据模型
│       │   ├── __init__.py
│       │   ├── intent.py           # IntentDefinition, RecognizedIntent
│       │   ├── context.py          # ConversationContext, IntentContext
│       │   ├── agent.py            # AgentCard, AgentResponse
│       │   └── request.py          # ChatRequest, ChatResponse
│       │
│       ├── registry/           # 注册表管理
│       │   ├── __init__.py
│       │   ├── intent_registry.py  # Intent 加载和管理
│       │   └── agent_registry.py   # Agent Card 管理
│       │
│       ├── llm/                # LLM Provider 抽象层
│       │   ├── __init__.py
│       │   ├── base.py             # LLMProvider 基类
│       │   ├── gemini.py           # Google Gemini Provider
│       │   ├── qwen.py             # 阿里云通义千问 Provider
│       │   ├── factory.py          # Provider 工厂
│       │   └── prompts/
│       │       ├── __init__.py
│       │       ├── intent_recognition.py
│       │       └── parameter_extraction.py
│       │
│       ├── a2a/                # A2A 协议实现
│       │   ├── __init__.py
│       │   ├── client.py           # A2A HTTP/JSON-RPC 客户端
│       │   ├── models.py           # Task, Message 等 A2A 模型
│       │   └── mock_agent.py       # POC 用 Mock Agent
│       │
│       └── utils/              # 工具函数
│           ├── __init__.py
│           ├── logging.py          # 结构化日志
│           ├── config.py           # 配置加载
│           └── validation.py       # JSON Schema 验证
│
├── tests/                      # 测试
│   ├── conftest.py             # pytest fixtures
│   ├── unit/
│   │   ├── test_intent_engine.py
│   │   ├── test_context_manager.py
│   │   ├── test_llm_providers.py
│   │   └── ...
│   ├── integration/
│   │   ├── test_chat_api.py
│   │   └── test_agent_dispatch.py
│   └── evaluation/             # Intent 识别评估
│       ├── test_data/
│       │   ├── order_intents_test.json
│       │   ├── patient_intents_test.json
│       │   └── intent_switch_test.json
│       ├── evaluate_intents.py
│       └── report_generator.py
│
└── scripts/
    ├── setup_gcloud.sh         # GCloud 认证脚本
    ├── run_evaluation.sh       # 运行评估脚本
    └── start_mock_agents.py    # 启动 Mock Agent (POC)
```

---

## 8. 关键依赖

```toml
[project]
name = "orchestrator"
version = "0.1.0"
requires-python = ">=3.11"

dependencies = [
    # Web Framework
    "fastapi>=0.115.0",
    "uvicorn>=0.32.0",
    "pydantic>=2.10.0",
    "sse-starlette>=2.2.0",

    # LangChain 1.0+
    "langchain>=0.3.14",
    "langchain-core>=0.3.29",
    "langchain-google-genai>=2.0.8",      # Gemini (国际版)
    "langchain-community>=0.3.14",         # 包含通义千问等

    # Google Cloud
    "google-cloud-aiplatform>=1.76.0",
    "google-auth>=2.37.0",

    # HTTP Client
    "httpx>=0.28.0",

    # Observability
    "python-json-logger>=3.2.0",
    "ddtrace>=2.18.0",
    "structlog>=24.4.0",

    # Utils
    "jsonschema>=4.23.0",                  # JSON Schema 验证
]

[project.optional-dependencies]
china = [
    "dashscope>=1.20.0",                   # 阿里云通义千问 SDK
]

dev = [
    "pytest>=8.3.0",
    "pytest-asyncio>=0.24.0",
    "pytest-cov>=6.0.0",
    "black>=24.10.0",
    "ruff>=0.8.0",
    "mypy>=1.13.0",
]
```

---

## 9. LLM Provider 抽象层

为支持国际版（Google Gemini）和中国区（阿里云通义千问）的部署，设计 LLM Provider 抽象层。

### 9.1 Provider 接口设计

```python
from abc import ABC, abstractmethod
from typing import AsyncIterator
from langchain_core.language_models import BaseChatModel

class LLMProvider(ABC):
    """LLM Provider 抽象基类"""

    @abstractmethod
    def get_chat_model(self, model_name: str = None) -> BaseChatModel:
        """获取 Chat 模型实例"""
        pass

    @abstractmethod
    async def generate(self, prompt: str, **kwargs) -> str:
        """生成响应"""
        pass

    @abstractmethod
    async def stream(self, prompt: str, **kwargs) -> AsyncIterator[str]:
        """流式生成响应"""
        pass


class GeminiProvider(LLMProvider):
    """Google Gemini Provider (国际版)"""

    def __init__(self):
        import google.auth
        from langchain_google_genai import ChatGoogleGenerativeAI

        self.credentials, self.project = google.auth.default()
        self.default_model = "gemini-2.0-flash"

    def get_chat_model(self, model_name: str = None) -> BaseChatModel:
        from langchain_google_genai import ChatGoogleGenerativeAI
        return ChatGoogleGenerativeAI(
            model=model_name or self.default_model,
            credentials=self.credentials
        )


class QwenProvider(LLMProvider):
    """阿里云通义千问 Provider (中国区)"""

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.default_model = "qwen-plus"

    def get_chat_model(self, model_name: str = None) -> BaseChatModel:
        from langchain_community.chat_models import ChatTongyi
        return ChatTongyi(
            model=model_name or self.default_model,
            dashscope_api_key=self.api_key
        )


def get_llm_provider(region: str = "international") -> LLMProvider:
    """根据区域获取 LLM Provider"""
    if region == "china":
        api_key = os.environ.get("DASHSCOPE_API_KEY")
        return QwenProvider(api_key)
    else:
        return GeminiProvider()
```

### 9.2 配置示例

```json
{
  "llm": {
    "provider": "gemini",
    "region": "international",
    "models": {
      "intent_recognition": "gemini-2.0-flash",
      "parameter_extraction": "gemini-2.0-flash"
    },
    "fallback": {
      "provider": "qwen",
      "models": {
        "intent_recognition": "qwen-plus",
        "parameter_extraction": "qwen-turbo"
      }
    }
  }
}
```

---

## 10. 认证与安全

### 10.1 GCloud 认证

使用 Application Default Credentials (ADC):

```python
import google.auth
from google.cloud import aiplatform

def init_vertex_ai():
    """初始化 Vertex AI，使用 gcloud auth 的凭证"""
    credentials, project = google.auth.default()
    aiplatform.init(
        project=project,
        location="us-central1",
        credentials=credentials
    )
```

### 10.2 Passport 传递

根据 AD_118 Q14，用户 Passport 在每次调用中传递：

```python
async def dispatch_to_agent(
    intent: RecognizedIntent,
    context: ConversationContext,
    passport: str  # 从请求头获取
):
    # Passport 传递给下游 Agent
    headers = {"X-User-Passport": passport}
    # ...
```

---

## 11. 可观测性

### 11.1 Logging

```python
import structlog
from ddtrace import tracer

logger = structlog.get_logger()

@tracer.wrap()
async def recognize_intent(request: ChatRequest) -> RecognizedIntent:
    logger.info(
        "intent_recognition_started",
        conversation_id=request.conversation_id,
        message_length=len(request.message)
    )
    # ...
    logger.info(
        "intent_recognition_completed",
        intent_id=result.intent_id,
        confidence=result.confidence
    )
    return result
```

### 11.2 Metrics

- `intent_recognition_duration_seconds`: Intent 识别耗时
- `intent_recognition_confidence`: 置信度分布
- `intent_distribution`: 各 Intent 调用频次
- `agent_dispatch_duration_seconds`: Agent 调用耗时
- `agent_dispatch_errors_total`: Agent 调用错误数

---

## 12. 测试策略

### 12.1 Intent 评估 (关键)

根据 AD - Gen AI Orchestrator Q1，评估是保证可靠性的关键：

```yaml
# tests/evaluation/test_data/order_intents_test.yaml
test_cases:
  - input: "我想下一个订单"
    expected_intent: "create_order"
    expected_confidence_min: 0.8

  - input: "帮我查一下订单状态"
    expected_intent: "query_order"
    expected_confidence_min: 0.8

  # 负面测试 - 相似但不同的 Intent
  - input: "取消这个订单"
    expected_intent: "cancel_order"
    not_expected_intent: "create_order"

  # Intent 切换测试
  - conversation:
      - user: "给这位患者下个订单"
        expected_intent: "create_order"
      - user: "等等，先让我看看他的治疗记录"
        expected_intent: "show_patient_info"
        intent_switch: true
```

### 12.2 评估指标

| 指标 | 目标阈值 | 说明 |
|------|---------|------|
| Accuracy | >= 95% | 正确识别率 |
| Precision | >= 90% | 每个 Intent 的精确率 |
| Recall | >= 90% | 每个 Intent 的召回率 |
| F1 Score | >= 0.9 | 综合评分 |
| Intent Switch Accuracy | >= 90% | 意图切换准确率 |

---

## 13. 实施计划

### Phase 0: 设计评审 (当前)
- [x] 项目结构设计
- [x] 技术方案文档
- [ ] 技术方案评审 (需要你的反馈)
- [ ] Intent 设计模板确认

### Phase 1: POC 核心实现
目标：验证 Intent Recognition 架构可行性

| 任务 | 描述 | 优先级 |
|------|------|--------|
| 项目初始化 | pyproject.toml, 目录结构 | P0 |
| FastAPI 框架 | 基础端点, 健康检查 | P0 |
| LLM Provider | Gemini Provider 实现 | P0 |
| Intent Registry | JSON 加载, Schema 验证 | P0 |
| Intent Engine | 基础识别逻辑 | P0 |
| Mock Agent | 简单 echo agent 用于测试 | P0 |
| 单元测试 | 核心模块测试覆盖 | P1 |

### Phase 2: A2A 集成 & 多 Provider
| 任务 | 描述 | 优先级 |
|------|------|--------|
| A2A 客户端 | HTTP/JSON-RPC 实现 | P0 |
| Qwen Provider | 阿里云通义千问集成 | P1 |
| Agent Dispatcher | 路由和调度逻辑 | P0 |
| 集成测试 | 端到端测试 | P1 |

### Phase 3: 高级功能
| 任务 | 描述 | 优先级 |
|------|------|--------|
| 上下文管理 | 多轮对话支持 | P0 |
| SSE 流式响应 | 流式输出 | P1 |
| Intent 切换 | Score-based 切换逻辑 | P1 |
| 评估系统 | 自动化评估框架 | P1 |

### Phase 4: 生产化
| 任务 | 描述 | 优先级 |
|------|------|--------|
| Datadog 集成 | APM, 日志, 指标 | P0 |
| 性能优化 | 响应时间优化 | P1 |
| K8S 部署 | Dockerfile, Helm charts | P0 |
| 文档完善 | API 文档, 运维手册 | P1 |

---

## 14. 待讨论问题

| # | 问题 | 状态 | 备注 |
|---|------|------|------|
| 1 | ~~Intent 初始集合~~ | ✅ 已确定 | POC 阶段使用 Mock Agent |
| 2 | ~~Intent 配置格式~~ | ✅ 已确定 | 使用 JSON 格式 |
| 3 | ~~中国区支持~~ | ✅ 已确定 | 设计 LLM Provider 抽象层 |
| 4 | ~~Agent Registry 集成~~ | ✅ 已确定 | Orchestrator 自管理，从 config/agents/ 加载 |
| 5 | ~~Passport 格式~~ | ✅ 已确定 | POC 阶段跳过，后续集成 |
| 6 | 部署环境 | 待确认 | K8S 集群和命名空间？ | POC 阶段跳过，后续集成 |
| 7 | LLM 配额 | 待确认 | Gemini API 配额限制？ | POC阶段不考虑 |
| 8 | ~~中国区 LLM 选型~~ | ✅ 已确定 | 先实现抽象层，具体供应商后续确定 |

---

## 15. 参考资料

- [AD_118 - Generative AI: Agent Ecosystem](https://wiki.dentsplysirona.com/pages/viewpage.action?pageId=397884676)
- [AD - Gen AI Orchestrator](https://wiki.dentsplysirona.com/pages/viewpage.action?pageId=420791780)
- [AD_122 - DSCore AI Agent Architecture](https://wiki.dentsplysirona.com/pages/viewpage.action?pageId=420783192)
- [AD_127 - GenAI Foundation: Python infrastructure](https://wiki.dentsplysirona.com/pages/viewpage.action?pageId=448102989)
- [A2A Protocol Specification](https://a2a-protocol.org/latest/)
- [LangChain 1.0 Documentation](https://python.langchain.com/)
