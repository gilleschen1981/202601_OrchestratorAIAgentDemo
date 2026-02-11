# Integration Update - Real Agents Implementation

## 📅 Date: 2024-02-03

## 🎯 Objective
移除Orchestrator中的mock agent，使用真实的A2A客户端连接两个实际运行的Agent。

## ✅ 完成内容

### 1. Intent定义更新

**新增2个Patient相关Intent**:

#### get_patient
- **ID**: `get_patient`
- **Category**: `patient_management`
- **Description**: 获取单个患者的详细信息
- **Agent**: `dscore-mcp-agent`
- **MCP Tool**: `ga_pms_ds_service_get_patient`
- **Examples**: "显示患者P001的信息", "查看患者详情"

#### search_patient
- **ID**: `search_patient`
- **Category**: `patient_management`
- **Description**: 通过姓名、关键词搜索患者
- **Agent**: `dscore-mcp-agent`
- **MCP Tool**: `ga_pms_search_patient`
- **Examples**: "搜索患者张三", "查找叫李四的患者"

**保留2个Order相关Intent**:
- `get_order`: 查询单个订单详情
- `list_orders`: 列出订单列表

**移除/更新的Intent**:
- 移除: `show_patient_info` (被get_patient替代)
- 移除: `list_patients` (被search_patient替代)

### 2. MCP Agent更新

**文件**: `src/agents/dscore_mcp/api/routes/a2a.py`

更新Intent到MCP Tool的映射：

```python
intent_to_tool = {
    # Order management
    "create_order": "ds_core_api_ds_service_create_order",
    "get_order": "ds_core_api_ds_service_get_order",
    "update_order": "ds_core_api_ds_service_update_order",
    "list_orders": "ds_core_api_ds_service_list_orders",

    # Patient management
    "get_patient": "ga_pms_ds_service_get_patient",
    "search_patient": "ga_pms_search_patient",
    "create_patient": "ga_pms_ds_service_create_patient",
    "update_patient": "ga_pms_ds_service_update_patient",
}
```

### 3. Orchestrator更新

#### A. 依赖注入 (`src/orchestrator/api/dependencies.py`)

添加A2A客户端依赖：

```python
from orchestrator.a2a.client import A2AClient

@lru_cache()
def get_a2a_client() -> A2AClient:
    """Get the singleton A2A client."""
    return A2AClient(timeout=30.0, max_retries=3)
```

#### B. Chat端点 (`src/orchestrator/api/routes/chat.py`)

**移除**:
- ✗ Mock agent导入和使用
- ✗ `_dispatch_to_mock_agent()` 函数

**新增**:
- ✓ 真实A2A客户端依赖注入
- ✓ Agent Registry依赖注入
- ✓ `_dispatch_to_agent()` 函数 - 使用真实A2A协议

**关键改进**:
```python
# 旧方式 (Mock)
agent_response = await _dispatch_to_mock_agent(recognized, request)

# 新方式 (Real A2A)
agent_response = await _dispatch_to_agent(
    recognized, request, agent_registry, a2a_client, context
)
```

**新增功能**:
- 传递对话历史到Agent
- 传递患者上下文信息
- 完整的错误处理和日志记录

### 4. 系统架构更新

#### 之前 (POC with Mock Agents)
```
用户请求 → Orchestrator → Intent识别
                            ↓
                    Mock Agent (内存)
                            ↓
                        Mock响应
```

#### 现在 (Production with Real Agents)
```
用户请求 → Orchestrator → Intent识别
                            ↓
                        Agent Registry
                            ↓
                    A2A Client (HTTP)
                    ┌──────┴──────┐
                    ↓             ↓
            Assistant Agent   MCP Agent
            (port 8004)      (port 8011)
                    ↓             ↓
                LLM (Gemini)  MCP Tools
                    ↓             ↓
                  响应          响应
```

## 📊 支持的Intent和Agent映射

| Intent ID | Category | Agent | Endpoint | Tool/Method |
|-----------|----------|-------|----------|-------------|
| `get_order` | order_management | dscore-mcp-agent | :8011 | ds_core_api_ds_service_get_order |
| `list_orders` | order_management | dscore-mcp-agent | :8011 | ds_core_api_ds_service_list_orders |
| `get_patient` | patient_management | dscore-mcp-agent | :8011 | ga_pms_ds_service_get_patient |
| `search_patient` | patient_management | dscore-mcp-agent | :8011 | ga_pms_search_patient |
| `unknown_intent` | fallback | dscore-assistant-agent | :8004 | LLM generation |
| `dscore_assistant` | assistant | dscore-assistant-agent | :8004 | LLM generation |

## 🧪 测试

### 集成测试脚本

创建了 `scripts/test_integration.py`，测试：

1. ✓ Health checks for all services
2. ✓ get_order intent → MCP Agent
3. ✓ list_orders intent → MCP Agent
4. ✓ get_patient intent → MCP Agent
5. ✓ search_patient intent → MCP Agent
6. ✓ Unknown intent → Assistant Agent (fallback)

### 运行测试

```bash
# 1. 启动所有服务
./scripts/start_all.py

# 2. 运行集成测试
./scripts/test_integration.py
```

## 📝 配置文件更新

### Intent配置
- `config/intents/dscore_operations.json` - 更新了4个intent定义
- `config/intents/poc_intents.json` - 保留dscore_assistant intent

### Agent配置
- `config/agents/dscore-mcp-agent.json` - MCP Agent配置
- `config/agents/dscore-assistant-agent.json` - Assistant Agent配置
- ✗ 移除: mock-*.json文件（保留但不再使用）

## 🔧 技术改进

### 1. 上下文传递
现在Orchestrator会传递完整的上下文给Agent：
- 对话历史（最近10条消息）
- 患者信息
- 会话ID

### 2. 错误处理
- HTTP错误处理
- 连接超时处理
- Agent不可用处理
- 友好的错误消息

### 3. 日志记录
- 详细的任务调度日志
- Agent响应日志
- 错误追踪

## 🚀 部署流程

### 启动服务

```bash
# Option 1: 使用启动脚本（推荐）
./scripts/start_all.py

# Option 2: 分别启动
# Terminal 1
orchestrator

# Terminal 2
dscore-assistant-agent

# Terminal 3
dscore-mcp-agent
```

### 验证系统

```bash
# 健康检查
curl http://localhost:8000/health
curl http://localhost:8004/health
curl http://localhost:8011/health

# 测试聊天
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "conversation_id": "test-001",
    "message": "搜索患者张三"
  }'
```

## 📈 性能考虑

### 当前实现
- A2A Client使用httpx.AsyncClient
- 超时设置: 30秒
- 最大重试: 3次
- 连接复用

### 未来优化
- [ ] 添加响应缓存
- [ ] 实现电路熔断器
- [ ] 添加请求限流
- [ ] 实现Agent健康检查和自动failover

## 🎯 下一步

1. **测试覆盖**
   - [ ] 添加更多单元测试
   - [ ] 添加端到端测试
   - [ ] 性能测试

2. **监控和可观测性**
   - [ ] 添加Prometheus metrics
   - [ ] 添加分布式追踪
   - [ ] 添加日志聚合

3. **功能增强**
   - [ ] 添加更多Intent
   - [ ] 实现流式响应
   - [ ] 添加用户认证

## ✨ 总结

系统现在已经完全移除Mock Agent，使用真实的A2A协议进行通信：

- ✅ **2个Agent**: Assistant Agent + MCP Agent
- ✅ **4个核心Intent**: get_order, list_orders, get_patient, search_patient
- ✅ **真实A2A通信**: HTTP/JSON-RPC协议
- ✅ **完整上下文传递**: 对话历史、患者信息等
- ✅ **集成测试**: 完整的测试覆盖

系统已准备好进行生产环境测试！🎉
