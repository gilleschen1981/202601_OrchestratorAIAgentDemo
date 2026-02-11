# Agents Implementation Summary

This document summarizes the implementation of the AI agents in the Orchestrator project.

## Implemented Agents

### 1. DSCore MCP Agent (Port 8011)

**Location**: `src/agents/dscore_mcp/`

**Purpose**: Handles DSCore core business operations via MCP protocol

**Key Features**:
- Connects to DSCore MCP server via `mcp-remote`
- Handles intents: `create_order`, `get_order`, `list_orders`, `show_patient_info`, `list_patients`, etc.
- Uses stdio transport for MCP communication
- Maps orchestrator intents to MCP tool names

**Capabilities**:
- order.create, order.read, order.update, order.delete, order.list
- patient.create, patient.read, patient.update, patient.list
- treatment.create, treatment.read, treatment.list

**Configuration**: `config/agents/dscore-mcp-agent.json`

**Intent Definitions**: `config/intents/dscore_operations.json`

### 2. DSCore Assistant Agent (Port 8004) ✨ NEW

**Location**: `src/agents/dscore_assistant/`

**Purpose**: Default fallback agent for handling unknown intents and general assistance

**Key Features**:
- LLM-powered conversational AI using Google Gemini
- Handles unknown intents and low-confidence scenarios
- Provides context-aware responses with conversation history
- Temperature set to 0.7 for more creative/helpful responses

**Capabilities**:
- chat.general: General conversation and help
- assistant.fallback: Fallback for unknown intents

**Configuration**: `config/agents/dscore-assistant-agent.json`

**System Prompt**: Configured to be a helpful DSCore platform assistant (Chinese language)

## Project Structure

```
src/agents/
├── base/
│   ├── __init__.py
│   ├── server.py          # Base FastAPI app creator
│   └── a2a_handler.py     # A2A protocol models (A2ATask, A2ATaskResult)
│
├── dscore_mcp/
│   ├── main.py            # FastAPI entry point
│   ├── config.py          # Configuration (port 8011, MCP settings)
│   ├── mcp/
│   │   └── client.py      # MCP client via stdio transport
│   └── api/
│       ├── dependencies.py
│       └── routes/
│           ├── a2a.py     # A2A task handler
│           └── health.py  # Health check
│
└── dscore_assistant/      # ✨ NEW
    ├── main.py            # FastAPI entry point
    ├── config.py          # Configuration (port 8004, LLM settings)
    ├── llm/
    │   └── provider.py    # LLM provider (Gemini)
    └── api/
        ├── dependencies.py
        └── routes/
            ├── a2a.py     # A2A task handler
            └── health.py  # Health check
```

## CLI Entry Points

Both agents can be started via CLI commands:

```bash
# Start DSCore MCP Agent
dscore-mcp-agent

# Start DSCore Assistant Agent
dscore-assistant-agent
```

These are registered in `pyproject.toml`:

```toml
[project.scripts]
orchestrator = "orchestrator.main:main"
dscore-mcp-agent = "agents.dscore_mcp.main:main"
dscore-assistant-agent = "agents.dscore_assistant.main:main"
```

## Environment Variables

### DSCore MCP Agent

```bash
DSCORE_MCP_PORT=8011
DSCORE_MCP_HOST=0.0.0.0
DSCORE_MCP_SERVER_URL=https://app.getgram.ai/mcp/ds-jru-ds_core_api
DSCORE_MCP_TIMEOUT=30.0
DSCORE_MCP_API_KEY=your-api-key
DSCORE_MCP_BEARER_TOKEN=your-bearer-token
```

### DSCore Assistant Agent

```bash
DSCORE_ASSISTANT_PORT=8004
DSCORE_ASSISTANT_HOST=0.0.0.0
DSCORE_ASSISTANT_LLM_MODEL=gemini-2.0-flash-exp
DSCORE_ASSISTANT_LLM_TEMPERATURE=0.7
DSCORE_ASSISTANT_LLM_MAX_TOKENS=2048
DSCORE_ASSISTANT_GOOGLE_PROJECT_ID=your-project-id
DSCORE_ASSISTANT_GOOGLE_LOCATION=us-central1
```

## A2A Protocol

Both agents implement the A2A (Agent-to-Agent) protocol:

**Request** (A2ATask):
```json
{
  "task_id": "unique-task-id",
  "intent": "create_order",
  "input": {
    "message": "用户消息",
    "patient_id": "patient-123",
    "product_type": "crown"
  },
  "context": {
    "conversation_history": [],
    "user_info": {},
    "patient_info": {}
  }
}
```

**Response** (A2ATaskResult):
```json
{
  "task_id": "unique-task-id",
  "status": "completed",
  "result": {
    "response": "响应内容"
  },
  "error": null,
  "message": "Success message"
}
```

## Orchestrator Integration

The Orchestrator routes tasks to agents based on intent definitions:

1. **Intent Recognition**: Orchestrator uses LLM to recognize user intent
2. **Agent Resolution**: Based on `agent_id` in intent definition
3. **Task Creation**: Creates A2ATask with intent, input, context
4. **Agent Call**: Sends task to agent's A2A endpoint via HTTP
5. **Response Handling**: Receives A2ATaskResult and returns to user

### Routing Examples

- User: "帮我下一个订单" → Intent: `create_order` → Agent: `dscore-mcp-agent`
- User: "显示患者信息" → Intent: `show_patient_info` → Agent: `dscore-mcp-agent`
- User: "什么是DSCore？" → Intent: `unknown_intent` → Agent: `dscore-assistant-agent` (fallback)

## Testing

### Unit Tests

```bash
# Test DSCore Assistant Agent
pytest tests/agents/test_dscore_assistant.py -v

# All tests passed ✅
```

### Integration Test

```bash
# Start agent and run manual tests
./src/agents/dscore_assistant/test_agent.sh
```

### Manual Testing

```bash
# Start the agent
dscore-assistant-agent

# In another terminal, test with curl
curl -X POST http://localhost:8004/agent/assistant \
  -H "Content-Type: application/json" \
  -d '{
    "task_id": "test-123",
    "intent": "unknown_intent",
    "input": {
      "message": "What is DSCore?"
    }
  }'
```

## Key Implementation Details

### DSCore Assistant Agent

1. **LLM Provider**:
   - Uses Google Gemini via LangChain
   - Application Default Credentials (gcloud auth)
   - Temperature 0.7 for conversational responses
   - Supports conversation history (last 10 messages)

2. **Response Generation**:
   - `generate_response()`: General assistance with context
   - `generate_fallback_response()`: Fallback for unknown intents
   - Error handling with static fallback message

3. **Context Support**:
   - Conversation history
   - User info
   - Patient info
   - Session info

4. **Configuration**:
   - Pydantic Settings with `SettingsConfigDict`
   - `extra="ignore"` to prevent env var pollution
   - Customizable system prompt

## Dependencies

The agents use the following key dependencies:

- `fastapi`: Web framework
- `uvicorn`: ASGI server
- `pydantic-settings`: Configuration management
- `langchain`: LLM framework
- `langchain-google-genai`: Google Gemini integration
- `google-auth`: Google Cloud authentication
- `mcp` (for MCP agent): MCP protocol client

## Next Steps

Potential enhancements:

1. **More Agents**: Implement additional specialized agents
2. **Streaming**: Add SSE support for streaming LLM responses
3. **Caching**: Add response caching for common queries
4. **Monitoring**: Add observability (metrics, tracing, logging)
5. **Error Recovery**: Implement retry logic and circuit breakers
6. **Agent Discovery**: Dynamic agent registry and discovery
7. **Multi-language**: Support for English responses

## Documentation

- DSCore MCP Agent: See `src/agents/dscore_mcp/` (to be documented)
- DSCore Assistant Agent: See [src/agents/dscore_assistant/README.md](src/agents/dscore_assistant/README.md)
- Orchestrator: See [CLAUDE.md](CLAUDE.md)
