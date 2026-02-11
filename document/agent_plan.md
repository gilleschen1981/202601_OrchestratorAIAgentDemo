# dscore_assistant RAG Agent 实现计划

> **📋 Document Status**: Original Plan → 🔄 **MODIFIED IMPLEMENTATION**
>
> **Last Updated**: 2024-02-03
>
> **Original Plan**: RAG-based agent with Playwright crawler and ChromaDB
>
> **Actual Implementation**: LLM-based conversational agent (simpler, faster POC)
>
> **Location**: `src/agents/dscore_assistant/`
>
> **Port**: 8004 (changed from planned 8010)
>
> **Reason for Change**: Faster time-to-value, simpler architecture for POC phase. RAG system can be added as Phase 2 enhancement.
>
> **See**: [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md) for details on what was actually implemented.

---

## 概述

在现有 Orchestrator 项目中实现 `dscore_assistant` RAG Agent，作为独立微服务通过 A2A 协议与 Orchestrator 通信。

**技术栈**: LangChain + ChromaDB + Playwright + FastAPI

**数据源**: https://app-d2-euw4.d.dscore.com (Flutter Web 应用，需登录)

**优先级**: 兜底/Fallback Agent（低于 DSCoreMCPAgent）

---

## Agent 优先级说明

在 Orchestrator 生态系统中，目前规划的 Agent 优先级如下：

1. **DSCoreMCPAgent** (最高优先级 - 端口 8011)
   - 处理具体的 DSCore 业务操作
   - 通过 MCP 协议调用 DSCore API
   - Intent 示例：`create_order`, `show_patient_info`, `list_patients`
   - 详见：[dscore_mcp_agent_plan.md](dscore_mcp_agent_plan.md)

2. **DScore Assistant Agent** (兜底/Fallback - 端口 8010)
   - 处理帮助文档、使用指南、通用对话
   - 基于 RAG 从 DSCore 应用爬取的文档回答问题
   - Intent 示例：`dscore_assistant`（"DScore怎么用"、"帮助"等）
   - 当没有其他明确的业务 Intent 匹配时触发

优先级控制通过 Intent 的 description、examples 和 negative_examples 实现。Intent Engine 会根据用户输入匹配最合适的 Intent，从而路由到对应的 Agent。

---

## 项目结构

```
Orchestrator/
├── src/
│   ├── orchestrator/           # 现有 Orchestrator (端口 8000)
│   └── agents/                 # 新增：独立 Agent 服务
│       ├── __init__.py
│       ├── base/               # Agent 基础组件
│       │   ├── __init__.py
│       │   └── server.py
│       └── dscore_assistant/   # dscore_assistant (端口 8010)
│           ├── __init__.py
│           ├── main.py         # FastAPI 入口
│           ├── config.py       # 配置管理
│           ├── crawler/        # 爬虫模块
│           │   ├── __init__.py
│           │   ├── flutter_crawler.py
│           │   └── content_extractor.py
│           ├── rag/            # RAG 模块
│           │   ├── __init__.py
│           │   ├── embeddings.py
│           │   ├── vectorstore.py
│           │   └── chain.py
│           ├── api/            # API 路由
│           │   ├── __init__.py
│           │   ├── routes/
│           │   │   ├── a2a.py
│           │   │   ├── health.py
│           │   │   └── admin.py
│           │   └── dependencies.py
│           └── data/           # 数据存储
│               ├── chroma/
│               └── crawled/
├── config/agents/
│   └── dscore-assistant.json   # 新增 Agent Card
├── scripts/
│   ├── start_all.py            # 启动所有服务
│   └── run_crawler.py          # 运行爬虫
└── pyproject.toml              # 更新依赖
```

---

## 实现步骤

### Step 1: 添加依赖

更新 `pyproject.toml`:
```toml
dependencies = [
    # ... 现有依赖 ...
    "playwright>=1.40.0",
    "chromadb>=0.4.22",
    "langchain-chroma>=0.1.0",
]
```

安装 Playwright 浏览器:
```bash
pip install -e ".[dev]"
playwright install chromium
```

### Step 2: 创建 Agent 基础结构

创建目录和基础文件：
- `src/agents/__init__.py`
- `src/agents/base/__init__.py`
- `src/agents/dscore_assistant/__init__.py`

### Step 3: 实现配置管理

**文件**: `src/agents/dscore_assistant/config.py`

环境变量配置：
- `DSCORE_ASSISTANT_PORT` (默认 8010)
- `DSCORE_ASSISTANT_DSCORE_URL`
- `DSCORE_ASSISTANT_DSCORE_USERNAME`
- `DSCORE_ASSISTANT_DSCORE_PASSWORD`
- `DSCORE_ASSISTANT_LLM_MODEL` (默认 gemini-2.0-flash)

### Step 4: 实现爬虫模块

**文件**: `src/agents/dscore_assistant/crawler/flutter_crawler.py`

关键功能：
- 使用 Playwright 处理 Flutter Web SPA
- 支持登录认证
- 递归爬取页面
- 等待 `flt-glass-pane` 元素确认 Flutter 加载完成
- 提取语义文本内容

**文件**: `src/agents/dscore_assistant/crawler/content_extractor.py`

- 清理和规范化文本
- 按标题分割文档
- 生成文档 ID

### Step 5: 实现 RAG 模块

**文件**: `src/agents/dscore_assistant/rag/embeddings.py`
- 使用 Google Gemini embedding 模型 (`embedding-001`)

**文件**: `src/agents/dscore_assistant/rag/vectorstore.py`
- ChromaDB 持久化存储
- 文档添加、检索、重建索引

**文件**: `src/agents/dscore_assistant/rag/chain.py`
- LangChain RAG Chain
- 系统提示词设计
- 支持流式输出

### Step 6: 实现 A2A API

**文件**: `src/agents/dscore_assistant/api/routes/a2a.py`

端点：`POST /agent/task`

请求格式 (A2A Task):
```json
{
  "task_id": "string",
  "intent": "dscore_assistant",
  "input": {"message": "用户问题"},
  "context": {"conversation_id": "..."}
}
```

响应格式 (A2A TaskResult):
```json
{
  "task_id": "string",
  "status": "completed",
  "result": {"response": "...", "sources": [...]},
  "message": "回答内容"
}
```

**文件**: `src/agents/dscore_assistant/main.py`
- FastAPI 应用入口
- 启动时加载向量存储

### Step 7: 添加 Agent Card

**文件**: `config/agents/dscore-assistant.json`

```json
{
  "id": "dscore-assistant",
  "name": "DScore Assistant",
  "description": "RAG-based assistant for DScore application help and documentation.",
  "version": "1.0.0",
  "capabilities": ["chat.general", "help.documentation", "help.faq"],
  "endpoint": "http://localhost:8010/agent/task",
  "input_schema": {
    "type": "object",
    "properties": {
      "message": {"type": "string"}
    },
    "required": ["message"]
  },
  "output_schema": {
    "type": "object",
    "properties": {
      "response": {"type": "string"},
      "sources": {"type": "array"}
    }
  },
  "supported_modalities": ["text"],
  "metadata": {
    "owner": "GenAI Foundation Team",
    "environment": "poc",
    "agent_type": "rag"
  }
}
```

### Step 8: 更新 Intent 配置

**文件**: `config/intents/poc_intents.json`

更新 `dscore_assistant` intent:
- 将 `agent_id` 改为 `dscore-assistant`
- 更新 description 和 examples

```json
{
  "id": "dscore_assistant",
  "name": "dscore_assistant",
  "category": "assistant",
  "description": "DScore 系统帮助助手。当用户询问 DScore 系统的功能、使用方法、操作指南、常见问题时触发。",
  "prerequisite": null,
  "agent_id": "dscore-assistant",
  "capabilities": ["chat.general", "help.documentation", "help.faq"],
  "input_template": {
    "message": {"type": "string", "required": true}
  },
  "output_template": {
    "response": "string",
    "sources": "array"
  },
  "examples": [
    "DScore 怎么用",
    "如何创建新患者",
    "怎么查看订单历史",
    "DScore 有什么功能",
    "如何设置账号",
    "帮助",
    "使用指南"
  ],
  "negative_examples": [
    "帮我下一个订单",
    "创建订单"
  ]
}
```

### Step 9: 修改 Orchestrator 支持真实 Agent

**文件**: `src/orchestrator/api/routes/chat.py`

修改 `_dispatch_to_agent` 函数：
- 检查是否有 Mock Agent
- 如果没有，使用 A2A Client 调用真实 Agent 端点

```python
async def _dispatch_to_agent(
    recognized,
    request: ChatRequest,
    agent_registry: AgentRegistry,
) -> AgentResponse:
    """Dispatch to agent - mock or real based on availability."""
    agent_id = recognized.agent_id
    agent_card = agent_registry.get_agent(agent_id)

    # 检查是否是 Mock Agent
    mock_agent = get_mock_agent(agent_id)

    if mock_agent:
        return await _dispatch_to_mock_agent(recognized, request)
    else:
        # 使用 A2A 客户端调用真实 Agent
        async with A2AClient() as client:
            task = Task(
                task_id=str(uuid.uuid4()),
                intent=recognized.intent_id,
                input={
                    **recognized.extracted_parameters,
                    "message": request.message,
                },
                context={"conversation_id": request.conversation_id},
            )
            return await client.run_task(agent_card, task)
```

### Step 10: 创建启动脚本

**文件**: `scripts/start_all.py`
- 启动 Orchestrator (端口 8000)
- 启动 DScore Assistant (端口 8010)
- 信号处理，优雅关闭

**文件**: `scripts/run_crawler.py`
- 运行爬虫填充向量库

---

## 关键文件清单

| 文件 | 说明 |
|------|------|
| `src/agents/dscore_assistant/rag/chain.py` | 核心 RAG 逻辑 |
| `src/agents/dscore_assistant/crawler/flutter_crawler.py` | Playwright 爬虫 |
| `src/agents/dscore_assistant/api/routes/a2a.py` | A2A 协议端点 |
| `src/agents/dscore_assistant/main.py` | FastAPI 入口 |
| `config/agents/dscore-assistant.json` | Agent Card |
| `src/orchestrator/api/routes/chat.py` | 需修改支持真实 Agent |

---

## 验证方案

### 1. 运行爬虫构建索引
```bash
export DSCORE_ASSISTANT_DSCORE_USERNAME="your_username"
export DSCORE_ASSISTANT_DSCORE_PASSWORD="your_password"
python scripts/run_crawler.py
```

### 2. 启动所有服务
```bash
python scripts/start_all.py
```

### 3. 直接测试 Agent
```bash
curl -X POST http://localhost:8010/agent/task \
  -H "Content-Type: application/json" \
  -d '{"task_id": "test-1", "intent": "dscore_assistant", "input": {"message": "如何创建新患者"}}'
```

### 4. 通过 Orchestrator 测试端到端
```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"conversation_id": "conv-1", "message": "DScore怎么用"}'
```

预期结果：
- Intent 识别为 `dscore_assistant`
- 通过 A2A 调用 DScore Assistant Agent
- 返回基于 RAG 的回答

---

## 注意事项

1. **Flutter Web 爬取**：Flutter 应用 DOM 结构特殊，需要等待 `flt-glass-pane` 加载，可能需要根据实际页面结构调整选择器

2. **登录流程**：可能需要根据 DSCore 实际登录页面调整登录逻辑

3. **A2A 通信**：确保 Agent 端口 (8010) 与 Agent Card 中的 endpoint 一致

4. **环境变量**：敏感信息通过环境变量传递，不要硬编码

---

## 架构图

```
┌─────────────────────────────────────────────────────────────┐
│                     用户请求                                 │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                  Orchestrator (端口 8000)                    │
│  ┌─────────────┐  ┌──────────────┐  ┌───────────────────┐   │
│  │ Intent      │  │ Agent        │  │ A2A Client        │   │
│  │ Recognition │──│ Registry     │──│                   │   │
│  └─────────────┘  └──────────────┘  └───────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                              │
                              │ HTTP (A2A Protocol)
                              ▼
┌─────────────────────────────────────────────────────────────┐
│              DScore Assistant Agent (端口 8010)              │
│  ┌─────────────┐  ┌──────────────┐  ┌───────────────────┐   │
│  │ A2A API     │  │ RAG Chain    │  │ Vector Store      │   │
│  │ /agent/task │──│ (LangChain)  │──│ (ChromaDB)        │   │
│  └─────────────┘  └──────────────┘  └───────────────────┘   │
│                                              ▲               │
│                                              │               │
│                          ┌───────────────────┘               │
│                          │                                   │
│                  ┌───────────────┐                           │
│                  │ Crawler       │                           │
│                  │ (Playwright)  │                           │
│                  └───────────────┘                           │
│                          │                                   │
└──────────────────────────│───────────────────────────────────┘
                           │
                           ▼
                  ┌───────────────┐
                  │ DSCore Web    │
                  │ (Flutter)     │
                  └───────────────┘
```