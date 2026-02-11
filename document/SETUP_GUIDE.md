# DSCoreMCP Agent 设置指南

## 快速开始

### 1. 配置 MCP API 密钥

DSCoreMCP Agent 需要 API 密钥来访问 MCP 服务器。创建 `.env` 文件：

```bash
# 在项目根目录创建 .env 文件
cat > .env <<EOF
DSCORE_MCP_API_KEY=your_api_key_here
EOF
```

或者通过环境变量设置：

```bash
export DSCORE_MCP_API_KEY=your_api_key_here
```

### 2. 启动所有服务

```bash
# 方式1：使用启动脚本（推荐）
python scripts/start_all.py

# 方式2：分别启动
# Terminal 1: Orchestrator
uvicorn orchestrator.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2: DSCoreMCP Agent
python scripts/start_mcp_agent.py
```

### 3. 验证服务状态

```bash
# 检查 Orchestrator
curl http://localhost:8000/health

# 检查 DSCoreMCP Agent
curl http://localhost:8011/health

# 查看可用的 MCP 工具
curl http://localhost:8011/tools
```

## 配置选项

所有配置通过环境变量设置，前缀为 `DSCORE_MCP_`：

| 环境变量 | 默认值 | 说明 |
|---------|--------|------|
| `DSCORE_MCP_PORT` | 8011 | Agent 服务端口 |
| `DSCORE_MCP_HOST` | 0.0.0.0 | Agent 服务绑定地址 |
| `DSCORE_MCP_SERVER_URL` | https://app.getgram.ai/mcp/ds-jru-ds_core_api | MCP 服务器 URL |
| `DSCORE_MCP_TIMEOUT` | 30.0 | MCP 请求超时（秒）|
| `DSCORE_MCP_API_KEY` | (空) | MCP API 密钥 |

## 测试

### 直接测试 MCP Agent

```bash
# 测试 MCP 连接
python scripts/test_mcp_agent.py

# 测试 A2A 端点
curl -X POST http://localhost:8011/agent/task \
  -H "Content-Type: application/json" \
  -d '{
    "task_id": "test-1",
    "intent": "list_patients",
    "input": {"limit": 10}
  }'
```

### 通过 Orchestrator 端到端测试

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "conversation_id": "conv-1",
    "message": "显示所有患者"
  }'
```

## Intent 配置

DSCoreMCP Agent 处理以下业务 Intent（参见 `config/intents/dscore_operations.json`）：

### 订单管理
- `create_order` - 创建订单
- `get_order` - 查询订单详情
- `list_orders` - 列出订单列表

### 患者管理
- `show_patient_info` - 显示患者信息
- `list_patients` - 列出患者列表

### 治疗管理
- `create_treatment_plan` - 创建治疗计划

## 优先级

Agent 优先级设置：

1. **DSCoreMCPAgent** (高优先级)
   - 处理具体业务操作
   - Intent 示例：`create_order`, `list_patients`, `show_patient_info`

2. **DScore Assistant Agent** (兜底/Fallback)
   - 处理帮助、使用指南、通用对话
   - Intent 示例：`dscore_assistant`

Intent Engine 会根据用户输入自动识别意图并路由到合适的 Agent。

## 故障排查

### MCP 连接失败 (401 Unauthorized)

确保设置了正确的 API 密钥：

```bash
export DSCORE_MCP_API_KEY=your_actual_key
```

### MCP 工具不可用

检查 MCP 服务器状态和网络连接：

```bash
# 查看 MCP Agent 日志
# 日志会显示连接状态和可用工具列表
```

### Intent 路由错误

检查 Intent 配置：
- `config/intents/dscore_operations.json` - 业务操作 Intent
- `config/intents/poc_intents.json` - 兜底 Intent
- `config/agents/dscore-mcp-agent.json` - Agent Card

## 开发指南

### 添加新的 MCP 工具映射

编辑 `src/agents/dscore_mcp/api/routes/a2a.py`：

```python
def _map_intent_to_tool(intent: str) -> Optional[str]:
    intent_to_tool = {
        "your_new_intent": "mcp_tool_name",
        # ...
    }
    return intent_to_tool.get(intent)
```

### 添加新的 Intent

1. 在 `config/intents/dscore_operations.json` 中添加 Intent 定义
2. 更新 `_map_intent_to_tool` 映射
3. 重启服务（如果使用 `--reload` 则自动重载）

## 架构说明

```
用户请求
    │
    ▼
Orchestrator (端口 8000)
    │
    │ Intent Recognition
    │
    ├─── 业务操作 ──→ DSCoreMCP Agent (端口 8011)
    │                     │
    │                     ▼
    │                  MCP Server
    │                     │
    │                     ▼
    │                  DSCore API
    │
    └─── 帮助/兜底 ──→ DScore Assistant Agent (端口 8010)
                           │
                           ▼
                        RAG (ChromaDB)
```

## 相关文档

- [架构设计](plan.md)
- [DSCoreMCP Agent 实现计划](dscore_mcp_agent_plan.md)
- [DScore Assistant Agent 实现计划](agent_plan.md)
