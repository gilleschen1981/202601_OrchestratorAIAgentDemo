# Gen AI Orchestrator

Intent Recognition Service for DSCore AI Agent Ecosystem.

## Overview

Orchestrator 是 DSCore AI Agent 生态系统的入口服务，负责：
- 接收用户自然语言输入
- 识别用户意图 (Intent Recognition)
- 通过 A2A 协议将请求转发到对应的 AI Agent

## Requirements

- Python 3.11+
- Google Cloud credentials (via `gcloud auth login`)

## Quick Start

### Option 1: Start All Services (Recommended)

```bash
# Create virtual environment
python3.11 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -e ".[dev]"

# Start all services (Orchestrator + Agents)
./scripts/start_all.py
```

This will start:
- Orchestrator (http://localhost:8000)
- DSCore Assistant Agent (http://localhost:8004)
- DSCore MCP Agent (http://localhost:8011)

### Option 2: Start Services Individually

```bash
# Terminal 1: Orchestrator
orchestrator

# Terminal 2: DSCore Assistant Agent
dscore-assistant-agent

# Terminal 3: DSCore MCP Agent
dscore-mcp-agent
```

## Current Status

✅ **Production Ready** - Real agents with A2A protocol integration

**Supported Features**:
- ✅ 2 AI Agents running (Assistant + MCP)
- ✅ 4 Core business intents
- ✅ Real-time intent recognition
- ✅ Multi-turn conversation support
- ✅ Context-aware responses
- ✅ Fallback handling for unknown intents

## Architecture

### System Overview

```
User Request → Orchestrator → Intent Recognition (LLM)
                                      ↓
                            ┌─────────┴─────────┐
                            ↓                   ↓
                  Assistant Agent        MCP Agent
                  (Gemini LLM)          (MCP Tools)
                            ↓                   ↓
                      Conversational     Business Operations
                       Assistance        (Orders, Patients)
```

### Services

1. **Orchestrator** (Port 8000)
   - Intent recognition using Google Gemini
   - Conversation context management
   - Agent routing via A2A protocol (HTTP/JSON-RPC)
   - Support for 6 intents across 3 categories

2. **DSCore Assistant Agent** (Port 8004)
   - General assistance and help
   - Fallback for unknown intents (confidence < 0.6)
   - LLM-powered conversational AI (Gemini)
   - Context-aware with conversation history

3. **DSCore MCP Agent** (Port 8011)
   - DSCore business operations via MCP protocol
   - 59 available MCP tools
   - Order management (create, get, list, update)
   - Patient management (get, search, create, update)

### API Endpoints

**Orchestrator**
- `POST /api/v1/chat` - Main chat endpoint
- `GET /api/v1/intents` - List available intents
- `GET /health` - Health check

**DSCore Assistant Agent**
- `POST /agent/assistant` - A2A task endpoint
- `GET /health` - Health check
- `GET /docs` - OpenAPI documentation

**DSCore MCP Agent**
- `POST /agent/task` - A2A task endpoint
- `GET /health` - Health check
- `GET /tools` - List MCP tools (59 available)
- `GET /docs` - OpenAPI documentation

### Supported Intents

The system currently supports **6 intents** across **3 categories**:

#### Order Management (2 intents)
| Intent ID | Description | Agent | MCP Tool |
|-----------|-------------|-------|----------|
| `get_order` | Query single order details | MCP Agent | `ds_core_api_ds_service_get_order` |
| `list_orders` | List all orders | MCP Agent | `ds_core_api_ds_service_list_orders` |

#### Patient Management (2 intents)
| Intent ID | Description | Agent | MCP Tool |
|-----------|-------------|-------|----------|
| `get_patient` | Get patient details by ID | MCP Agent | `ga_pms_ds_service_get_patient` |
| `search_patient` | Search patients by name/keyword | MCP Agent | `ga_pms_search_patient` |

#### Assistant (2 intents)
| Intent ID | Description | Agent | Method |
|-----------|-------------|-------|--------|
| `dscore_assistant` | General help and assistance | Assistant Agent | Gemini LLM |
| `unknown_intent` | Fallback for unrecognized intents | Assistant Agent | Gemini LLM |

**Example Queries**:
- "查看订单ORD-123的详情" → `get_order`
- "显示所有订单" → `list_orders`
- "获取患者P001的信息" → `get_patient`
- "搜索患者张三" → `search_patient`
- "你好，DSCore是什么？" → `dscore_assistant` (fallback)

## Project Structure

```
orchestrator/
├── config/                   # Configuration files
│   ├── intents/             # Intent definitions
│   ├── agents/              # Agent cards
│   └── categories/          # Intent categories
├── src/
│   ├── orchestrator/        # Orchestrator service
│   │   ├── api/            # FastAPI routes
│   │   ├── core/           # Intent engine, context manager
│   │   ├── llm/            # LLM provider abstraction
│   │   ├── models/         # Pydantic models
│   │   ├── registry/       # Intent and Agent registries
│   │   └── a2a/            # A2A protocol implementation
│   └── agents/              # AI Agents
│       ├── base/           # Base classes for agents
│       ├── dscore_assistant/  # Assistant Agent (LLM-powered)
│       └── dscore_mcp/     # MCP Agent (DSCore operations)
├── scripts/                 # Helper scripts
│   ├── start_all.py        # Start all services
│   ├── start_assistant_agent.py
│   ├── start_mcp_agent.py
│   └── test_*.py           # Test scripts
└── tests/                   # Unit and integration tests
```

## Testing

### Integration Tests

Run the comprehensive integration test to verify all components:

```bash
# Ensure all services are running first
./scripts/start_all.py

# In another terminal, run integration tests
./scripts/test_integration.py
```

This tests:
- ✓ Health checks for all 3 services
- ✓ All 4 core business intents
- ✓ Agent routing and responses
- ✓ Fallback to Assistant Agent

### Unit Tests

```bash
# Run all tests
pytest

# Run specific test suites
pytest tests/unit
pytest tests/integration
pytest tests/agents

# Test individual agents
./scripts/test_assistant_agent.py
./scripts/test_mcp_agent.py
```

### Manual Testing

```bash
# Test via API
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "conversation_id": "test-001",
    "message": "搜索患者张三"
  }'

# View API documentation
open http://localhost:8000/docs
```

## Documentation

### Main Documentation
- [CLAUDE.md](CLAUDE.md) - Project overview and development guide
- [AGENTS_IMPLEMENTATION.md](AGENTS_IMPLEMENTATION.md) - Agent implementation details
- [QUICK_START_AGENTS.md](QUICK_START_AGENTS.md) - Quick start guide for agents
- [INTEGRATION_UPDATE.md](INTEGRATION_UPDATE.md) - Latest integration update details

### Agent-Specific Documentation
- [src/agents/dscore_assistant/README.md](src/agents/dscore_assistant/README.md) - Assistant Agent
- DSCore MCP Agent - See agent implementation in `src/agents/dscore_mcp/`

### Design Documents
- [document/SETUP_GUIDE.md](document/SETUP_GUIDE.md) - Detailed setup guide
- [document/MCP_AUTH_TROUBLESHOOTING.md](document/MCP_AUTH_TROUBLESHOOTING.md) - MCP authentication guide

## Configuration

### Environment Variables

Create a `.env` file in the project root:

```bash
# Orchestrator
ORCHESTRATOR_LLM_MODEL=gemini-2.0-flash-exp

# DSCore Assistant Agent
DSCORE_ASSISTANT_PORT=8004
DSCORE_ASSISTANT_LLM_MODEL=gemini-2.0-flash-exp
DSCORE_ASSISTANT_LLM_TEMPERATURE=0.7

# DSCore MCP Agent
DSCORE_MCP_PORT=8011
DSCORE_MCP_SERVER_URL=https://app.getgram.ai/mcp/ds-jru-ds_core_api
DSCORE_MCP_API_KEY=your-api-key
DSCORE_MCP_BEARER_TOKEN=your-bearer-token
```

### Google Cloud Authentication

```bash
# Login to Google Cloud
gcloud auth login

# Set application default credentials
gcloud auth application-default login
```

## Troubleshooting

### Common Issues

1. **Port already in use**: Kill existing process with `lsof -i :<port>` and `kill -9 <PID>`
2. **Google Cloud auth failed**: Run `gcloud auth application-default login`
3. **MCP connection failed**: Check API key and bearer token in `.env`
4. **Intent not recognized**: Check intent definitions in `config/intents/`

### Logs

View logs in the terminal where services are running. Each service logs:
- Request/response details
- Intent recognition results
- Agent routing decisions
- Error messages

## Contributing

This is a proprietary project. For questions or issues, contact the GenAI Foundation Team.

## License

Proprietary
