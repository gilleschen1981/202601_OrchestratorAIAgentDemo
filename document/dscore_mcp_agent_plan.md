# DSCoreMCPAgent 实现计划

> **📋 Document Status**: Implementation Plan → ✅ **FULLY IMPLEMENTED**
>
> **Last Updated**: 2024-02-03
>
> **Implementation Status**: This agent has been fully implemented as planned
>
> **Location**: `src/agents/dscore_mcp/`
>
> **Port**: 8011
>
> **See**: [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md) for current deployment status.

---

## 概述

DSCoreMCPAgent 是一个高优先级的 Agent，负责通过 MCP (Model Context Protocol) 调用 DSCore API 来执行核心业务操作。

**优先级**: 高于 DScore Assistant Agent（Assistant 是兜底，MCP Agent 处理具体业务）

**技术栈**: FastAPI + MCP Client + LangChain

**MCP 服务器**: https://app.getgram.ai/mcp/ds-jru-ds_core_api

---

## 设计原则

### Agent 优先级策略

在 Orchestrator 的意图识别流程中：

1. **DSCoreMCPAgent** (最高优先级)
   - 处理具体的 DSCore 业务操作
   - 例如：订单管理、患者管理、治疗计划等
   - Intent 示例：`create_order`, `show_patient_info`, `list_patients`

2. **DScore Assistant Agent** (兜底/Fallback)
   - 处理通用对话和帮助文档
   - 当没有具体业务 Intent 匹配时触发
   - Intent 示例：`dscore_assistant`（帮助、使用指南等）

### MCP 协议集成

DSCoreMCPAgent 作为 MCP 客户端，调用远程 MCP 服务器：

```
┌─────────────────────────────────────────────────────────────┐
│                     Orchestrator                             │
│                   (Intent Recognition)                       │
└─────────────────────────────────────────────────────────────┘
                              │
                              │ A2A Protocol (HTTP)
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   DSCoreMCPAgent                             │
│                    (Port 8011)                               │
│  ┌─────────────┐  ┌──────────────┐  ┌───────────────────┐   │
│  │ A2A API     │  │ MCP Client   │  │ LLM (Optional)    │   │
│  │ /agent/task │──│              │──│ for orchestration │   │
│  └─────────────┘  └──────────────┘  └───────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                              │
                              │ MCP Protocol (HTTP)
                              ▼
┌─────────────────────────────────────────────────────────────┐
│              MCP Server (Gram.ai)                            │
│         https://app.getgram.ai/mcp/ds-jru-ds_core_api       │
│                                                              │
│  ┌─────────────────────────────────────────────────────┐    │
│  │ DSCore API Tools:                                   │    │
│  │ - create_order                                      │    │
│  │ - get_patient                                       │    │
│  │ - list_patients                                     │    │
│  │ - create_treatment_plan                             │    │
│  │ - ...                                               │    │
│  └─────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────┘
```

---

## 项目结构

```
Orchestrator/
├── src/
│   ├── orchestrator/           # 现有 Orchestrator
│   └── agents/                 # Agent 服务
│       ├── __init__.py
│       ├── base/               # Agent 基础组件
│       │   ├── __init__.py
│       │   ├── server.py       # 基础 FastAPI Server
│       │   └── a2a_handler.py  # A2A 协议处理器
│       └── dscore_mcp/         # DSCoreMCPAgent (端口 8011)
│           ├── __init__.py
│           ├── main.py         # FastAPI 入口
│           ├── config.py       # 配置管理
│           ├── mcp/            # MCP 客户端模块
│           │   ├── __init__.py
│           │   ├── client.py   # MCP Client 封装
│           │   └── tools.py    # MCP Tools 管理
│           └── api/            # API 路由
│               ├── __init__.py
│               ├── routes/
│               │   ├── a2a.py  # A2A 端点
│               │   └── health.py
│               └── dependencies.py
├── config/
│   ├── agents/
│   │   └── dscore-mcp-agent.json    # Agent Card
│   └── intents/
│       ├── poc_intents.json         # 更新，添加具体业务 Intent
│       └── dscore_operations.json   # 新增：DSCore 业务操作 Intent
└── scripts/
    └── start_mcp_agent.py           # 启动脚本
```

---

## 实现步骤

### Step 1: 创建 Agent 基础结构

创建通用的 Agent 基础组件，供所有 Agent 复用。

**文件**: `src/agents/base/server.py`

```python
"""Base FastAPI server for agents."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

def create_agent_app(
    title: str,
    description: str,
    version: str = "1.0.0"
) -> FastAPI:
    """Create a FastAPI app for an agent."""
    app = FastAPI(
        title=title,
        description=description,
        version=version
    )

    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    return app
```

**文件**: `src/agents/base/a2a_handler.py`

```python
"""A2A protocol handler for agents."""
from pydantic import BaseModel
from typing import Dict, Any, Optional

class A2ATask(BaseModel):
    """A2A Task model."""
    task_id: str
    intent: str
    input: Dict[str, Any]
    context: Optional[Dict[str, Any]] = None

class A2ATaskResult(BaseModel):
    """A2A Task Result model."""
    task_id: str
    status: str  # completed, failed, in_progress
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    message: Optional[str] = None
```

### Step 2: 实现 MCP Client

**文件**: `src/agents/dscore_mcp/mcp/client.py`

```python
"""MCP Client for DSCore API."""
import httpx
from typing import Dict, Any, List, Optional
import logging

logger = logging.getLogger(__name__)

class MCPClient:
    """Client for MCP server communication."""

    def __init__(self, server_url: str, timeout: float = 30.0):
        self.server_url = server_url
        self.timeout = timeout
        self._tools_cache: Optional[List[Dict[str, Any]]] = None

    async def list_tools(self) -> List[Dict[str, Any]]:
        """List available tools from MCP server."""
        if self._tools_cache:
            return self._tools_cache

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.server_url}/tools/list",
                json={}
            )
            response.raise_for_status()
            result = response.json()
            self._tools_cache = result.get("tools", [])
            return self._tools_cache

    async def call_tool(
        self,
        tool_name: str,
        arguments: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Call a specific tool on the MCP server."""
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(
                f"{self.server_url}/tools/call",
                json={
                    "name": tool_name,
                    "arguments": arguments
                }
            )
            response.raise_for_status()
            return response.json()

    async def get_tool_by_name(self, tool_name: str) -> Optional[Dict[str, Any]]:
        """Get tool definition by name."""
        tools = await self.list_tools()
        for tool in tools:
            if tool.get("name") == tool_name:
                return tool
        return None
```

### Step 3: 实现配置管理

**文件**: `src/agents/dscore_mcp/config.py`

```python
"""Configuration for DSCoreMCPAgent."""
from pydantic_settings import BaseSettings

class DSCoreMCPConfig(BaseSettings):
    """Configuration for DSCoreMCP Agent."""

    # Server settings
    port: int = 8011
    host: str = "0.0.0.0"

    # MCP settings
    mcp_server_url: str = "https://app.getgram.ai/mcp/ds-jru-ds_core_api"
    mcp_timeout: float = 30.0

    # LLM settings (optional, for complex orchestration)
    llm_model: str = "gemini-2.0-flash-exp"
    use_llm_orchestration: bool = False

    class Config:
        env_prefix = "DSCORE_MCP_"
        env_file = ".env"

config = DSCoreMCPConfig()
```

### Step 4: 实现 A2A API 端点

**文件**: `src/agents/dscore_mcp/api/routes/a2a.py`

```python
"""A2A protocol endpoint for DSCoreMCP Agent."""
from fastapi import APIRouter, HTTPException, Depends
from src.agents.base.a2a_handler import A2ATask, A2ATaskResult
from src.agents.dscore_mcp.mcp.client import MCPClient
from src.agents.dscore_mcp.config import config
import logging

logger = logging.getLogger(__name__)
router = APIRouter()

def get_mcp_client() -> MCPClient:
    """Get MCP client instance."""
    return MCPClient(
        server_url=config.mcp_server_url,
        timeout=config.mcp_timeout
    )

@router.post("/agent/task", response_model=A2ATaskResult)
async def handle_task(
    task: A2ATask,
    mcp_client: MCPClient = Depends(get_mcp_client)
) -> A2ATaskResult:
    """Handle A2A task by calling MCP tools."""
    try:
        logger.info(f"Handling task {task.task_id} with intent {task.intent}")

        # Map intent to MCP tool
        tool_name = _map_intent_to_tool(task.intent)

        if not tool_name:
            return A2ATaskResult(
                task_id=task.task_id,
                status="failed",
                error=f"Unknown intent: {task.intent}"
            )

        # Call MCP tool
        result = await mcp_client.call_tool(
            tool_name=tool_name,
            arguments=task.input
        )

        return A2ATaskResult(
            task_id=task.task_id,
            status="completed",
            result=result,
            message=f"Successfully executed {tool_name}"
        )

    except Exception as e:
        logger.error(f"Error handling task {task.task_id}: {e}")
        return A2ATaskResult(
            task_id=task.task_id,
            status="failed",
            error=str(e)
        )

def _map_intent_to_tool(intent: str) -> Optional[str]:
    """Map Orchestrator intent to MCP tool name."""
    # This mapping should match your MCP server's tools
    intent_to_tool = {
        "create_order": "create_order",
        "show_patient_info": "get_patient",
        "list_patients": "list_patients",
        "create_treatment_plan": "create_treatment_plan",
        # Add more mappings as needed
    }
    return intent_to_tool.get(intent)
```

### Step 5: 创建 FastAPI 应用入口

**文件**: `src/agents/dscore_mcp/main.py`

```python
"""DSCoreMCP Agent - FastAPI entry point."""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from src.agents.base.server import create_agent_app
from src.agents.dscore_mcp.api.routes import a2a, health
from src.agents.dscore_mcp.config import config
from src.agents.dscore_mcp.mcp.client import MCPClient

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager."""
    # Startup: verify MCP connection
    mcp_client = MCPClient(config.mcp_server_url)
    try:
        tools = await mcp_client.list_tools()
        logger.info(f"Connected to MCP server, found {len(tools)} tools")
    except Exception as e:
        logger.error(f"Failed to connect to MCP server: {e}")

    yield

    # Shutdown
    logger.info("Shutting down DSCoreMCP Agent")

# Create FastAPI app
app = create_agent_app(
    title="DSCoreMCP Agent",
    description="Agent for DSCore operations via MCP protocol",
    version="1.0.0"
)

app.router.lifespan_context = lifespan

# Include routes
app.include_router(a2a.router, tags=["A2A"])
app.include_router(health.router, tags=["Health"])

def main():
    """Run the agent server."""
    import uvicorn
    uvicorn.run(
        "src.agents.dscore_mcp.main:app",
        host=config.host,
        port=config.port,
        reload=True
    )

if __name__ == "__main__":
    main()
```

### Step 6: 创建 Agent Card

**文件**: `config/agents/dscore-mcp-agent.json`

```json
{
  "id": "dscore-mcp-agent",
  "name": "DSCore MCP Agent",
  "description": "Agent for DSCore core business operations via MCP protocol. Handles orders, patients, treatments, etc.",
  "version": "1.0.0",
  "capabilities": [
    "order.create",
    "order.read",
    "order.update",
    "order.delete",
    "patient.read",
    "patient.list",
    "treatment.create",
    "treatment.read"
  ],
  "endpoint": "http://localhost:8011/agent/task",
  "input_schema": {
    "type": "object",
    "properties": {
      "message": {"type": "string"},
      "parameters": {"type": "object"}
    }
  },
  "output_schema": {
    "type": "object",
    "properties": {
      "result": {"type": "object"},
      "message": {"type": "string"}
    }
  },
  "supported_modalities": ["text"],
  "metadata": {
    "owner": "GenAI Foundation Team",
    "environment": "poc",
    "agent_type": "mcp_client",
    "priority": "high"
  }
}
```

### Step 7: 更新 Intent 配置

**文件**: `config/intents/dscore_operations.json`

创建新的 Intent 配置文件，定义 DSCore 业务操作的意图。

```json
{
  "intents": [
    {
      "id": "create_order",
      "name": "create_order",
      "category": "order_management",
      "description": "创建新的订单。用户想要下单购买产品或服务时触发此意图。通常包含产品类型、数量、患者信息等要素。",
      "prerequisite": "需要已选择患者",
      "agent_id": "dscore-mcp-agent",
      "capabilities": ["order.create"],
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
        "创建一个新订单",
        "下单"
      ],
      "negative_examples": [
        "查看订单状态",
        "如何下单"
      ]
    },
    {
      "id": "show_patient_info",
      "name": "show_patient_info",
      "category": "patient_management",
      "description": "展示患者信息。用户想要查看某位患者的详细信息、病历、治疗记录时触发。",
      "prerequisite": "需要提供患者标识",
      "agent_id": "dscore-mcp-agent",
      "capabilities": ["patient.read"],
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
        "这个病人的病历是什么",
        "患者详情"
      ],
      "negative_examples": [
        "如何创建患者"
      ]
    },
    {
      "id": "list_patients",
      "name": "list_patients",
      "category": "patient_management",
      "description": "列出患者列表。用户想要查看所有患者或搜索患者时触发。",
      "prerequisite": null,
      "agent_id": "dscore-mcp-agent",
      "capabilities": ["patient.list"],
      "input_template": {
        "search_query": {"type": "string", "required": false},
        "limit": {"type": "integer", "required": false}
      },
      "output_template": {
        "patients": "array",
        "total": "integer"
      },
      "examples": [
        "显示所有患者",
        "患者列表",
        "查找患者",
        "搜索患者张三"
      ],
      "negative_examples": [
        "创建患者"
      ]
    }
  ]
}
```

**更新**: `config/intents/poc_intents.json`

将原来的 Mock Agent Intent 更新为指向 dscore-mcp-agent，并将 dscore_assistant 改为兜底角色：

```json
{
  "intents": [
    {
      "id": "dscore_assistant",
      "name": "dscore_assistant",
      "category": "assistant",
      "description": "DScore 系统帮助助手和兜底对话。当用户询问 DScore 系统的使用方法、操作指南、常见问题，或者没有其他明确意图匹配时触发。这是一个兜底 Agent。",
      "prerequisite": null,
      "agent_id": "dscore-assistant-agent",
      "capabilities": ["chat.general", "help.documentation", "help.faq"],
      "input_template": {
        "message": {"type": "string", "required": true}
      },
      "output_template": {
        "response": "string"
      },
      "examples": [
        "DScore 怎么用",
        "帮助",
        "使用指南",
        "你好",
        "你能做什么"
      ],
      "negative_examples": [
        "帮我下一个订单",
        "创建订单",
        "查看患者"
      ]
    }
  ]
}
```

### Step 8: 添加依赖到 pyproject.toml

MCP 客户端主要依赖 httpx（已存在），无需额外依赖。

### Step 9: 创建启动脚本

**文件**: `scripts/start_mcp_agent.py`

```python
"""Start DSCoreMCP Agent."""
import sys
from pathlib import Path

# Add src to path
src_path = Path(__file__).parent.parent / "src"
sys.path.insert(0, str(src_path))

from agents.dscore_mcp.main import main

if __name__ == "__main__":
    main()
```

**文件**: `scripts/start_all.py`

```python
"""Start all services (Orchestrator + Agents)."""
import subprocess
import sys
import signal
from pathlib import Path

processes = []

def signal_handler(sig, frame):
    """Handle shutdown signal."""
    print("\nShutting down all services...")
    for p in processes:
        p.terminate()
    sys.exit(0)

signal.signal(signal.SIGINT, signal_handler)

# Start Orchestrator
print("Starting Orchestrator (port 8000)...")
orchestrator = subprocess.Popen([
    sys.executable, "-m", "uvicorn",
    "orchestrator.main:app",
    "--host", "0.0.0.0",
    "--port", "8000",
    "--reload"
])
processes.append(orchestrator)

# Start DSCoreMCP Agent
print("Starting DSCoreMCP Agent (port 8011)...")
mcp_agent = subprocess.Popen([
    sys.executable,
    str(Path(__file__).parent / "start_mcp_agent.py")
])
processes.append(mcp_agent)

print("\n=== All services started ===")
print("- Orchestrator: http://localhost:8000")
print("- DSCoreMCP Agent: http://localhost:8011")
print("\nPress Ctrl+C to stop all services\n")

# Wait for all processes
for p in processes:
    p.wait()
```

---

## 验证方案

### 1. 测试 MCP Agent 连接

```bash
# 启动 MCP Agent
python scripts/start_mcp_agent.py
```

检查日志是否显示成功连接到 MCP 服务器。

### 2. 直接测试 Agent

```bash
curl -X POST http://localhost:8011/agent/task \
  -H "Content-Type: application/json" \
  -d '{
    "task_id": "test-1",
    "intent": "list_patients",
    "input": {"limit": 10}
  }'
```

### 3. 通过 Orchestrator 测试端到端

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "conversation_id": "conv-1",
    "message": "显示所有患者"
  }'
```

预期结果：
- Intent 识别为 `list_patients`
- 通过 A2A 调用 DSCoreMCP Agent
- Agent 调用 MCP 服务器的 `list_patients` 工具
- 返回患者列表

---

## 注意事项

1. **MCP 服务器认证**: 如果 MCP 服务器需要认证，需要在 MCPClient 中添加认证逻辑

2. **Tool Mapping**: Intent 到 MCP Tool 的映射需要根据实际 MCP 服务器提供的工具进行调整

3. **错误处理**: 需要处理 MCP 服务器不可用、工具调用失败等情况

4. **优先级控制**: 通过 Intent 的 examples 和 description 确保业务操作优先匹配到 MCP Agent

5. **LLM Orchestration**: 对于复杂的多步骤操作，可以启用 LLM orchestration 模式，让 Agent 内部使用 LLM 协调多个 MCP 工具调用

---

## 扩展方向

1. **工具发现**: 实现自动从 MCP 服务器发现工具，并动态生成 Intent

2. **流式响应**: 支持 SSE 流式返回 MCP 工具执行结果

3. **上下文传递**: 将对话上下文传递给 MCP 工具，支持多轮对话

4. **缓存优化**: 缓存 MCP 工具列表，减少网络请求

5. **监控指标**: 添加 MCP 调用的延迟、成功率等监控指标
