# Quick Start Guide for Agents

This guide shows how to run and test the DSCore Assistant Agent and DSCore MCP Agent.

## Prerequisites

1. Python 3.11+ installed
2. Google Cloud authentication configured:
   ```bash
   gcloud auth login
   gcloud auth application-default login
   ```
3. Virtual environment activated:
   ```bash
   source .venv/bin/activate
   ```
4. Dependencies installed:
   ```bash
   pip install -e .
   ```

## Running the Agents

### Terminal 1: Orchestrator (Optional)

If you want to test the full system:

```bash
orchestrator
# Runs on http://localhost:8000
```

### Terminal 2: DSCore MCP Agent

```bash
dscore-mcp-agent
# Runs on http://localhost:8011
```

**Requirements**:
- Set `DSCORE_MCP_API_KEY` and `DSCORE_MCP_BEARER_TOKEN` in `.env` file
- MCP server must be accessible at the configured URL

### Terminal 3: DSCore Assistant Agent

```bash
dscore-assistant-agent
# Runs on http://localhost:8004
```

**Requirements**:
- Google Cloud authentication (gcloud auth)
- Access to Google Gemini API

## Testing the Agents

### Test DSCore Assistant Agent

#### Health Check

```bash
curl http://localhost:8004/health
```

Expected response:
```json
{
  "status": "healthy",
  "service": "dscore-assistant-agent",
  "version": "1.0.0"
}
```

#### Unknown Intent (Fallback)

```bash
curl -X POST http://localhost:8004/agent/assistant \
  -H "Content-Type: application/json" \
  -d '{
    "task_id": "test-fallback-001",
    "intent": "unknown_intent",
    "input": {
      "message": "什么是DSCore？",
      "recognized_intent": null,
      "confidence": 0.3
    },
    "context": {}
  }'
```

Expected response:
```json
{
  "task_id": "test-fallback-001",
  "status": "completed",
  "result": {
    "response": "DSCore是一个数字化口腔医疗平台...",
    "message": "..."
  },
  "error": null,
  "message": "Response generated successfully"
}
```

#### General Assistance

```bash
curl -X POST http://localhost:8004/agent/assistant \
  -H "Content-Type: application/json" \
  -d '{
    "task_id": "test-help-002",
    "intent": "general_help",
    "input": {
      "message": "如何创建订单？"
    },
    "context": {
      "conversation_history": [
        {"role": "user", "content": "我是新用户"},
        {"role": "assistant", "content": "欢迎使用DSCore"}
      ]
    }
  }'
```

### Test DSCore MCP Agent

#### Health Check

```bash
curl http://localhost:8011/health
```

#### Create Order (requires MCP server)

```bash
curl -X POST http://localhost:8011/agent/task \
  -H "Content-Type: application/json" \
  -d '{
    "task_id": "test-order-001",
    "intent": "create_order",
    "input": {
      "patient_id": "patient-123",
      "product_type": "crown",
      "quantity": 1
    },
    "context": {}
  }'
```

## Running Unit Tests

### Test DSCore Assistant Agent

```bash
pytest tests/agents/test_dscore_assistant.py -v
```

Expected output:
```
tests/agents/test_dscore_assistant.py::test_generate_response PASSED
tests/agents/test_dscore_assistant.py::test_generate_fallback_response PASSED
tests/agents/test_dscore_assistant.py::test_a2a_handler_unknown_intent PASSED
tests/agents/test_dscore_assistant.py::test_a2a_handler_general_assistance PASSED
tests/agents/test_dscore_assistant.py::test_response_with_conversation_history PASSED
tests/agents/test_dscore_assistant.py::test_error_handling PASSED
tests/agents/test_dscore_assistant.py::test_fallback_error_handling PASSED

============================== 7 passed ==============================
```

## Environment Configuration

Create a `.env` file in the project root:

```bash
# Orchestrator
ORCHESTRATOR_PORT=8000
ORCHESTRATOR_LLM_MODEL=gemini-2.0-flash-exp

# DSCore MCP Agent
DSCORE_MCP_PORT=8011
DSCORE_MCP_SERVER_URL=https://app.getgram.ai/mcp/ds-jru-ds_core_api
DSCORE_MCP_API_KEY=your-api-key-here
DSCORE_MCP_BEARER_TOKEN=your-bearer-token-here

# DSCore Assistant Agent
DSCORE_ASSISTANT_PORT=8004
DSCORE_ASSISTANT_LLM_MODEL=gemini-2.0-flash-exp
DSCORE_ASSISTANT_LLM_TEMPERATURE=0.7
DSCORE_ASSISTANT_LLM_MAX_TOKENS=2048
```

## Common Issues

### Issue: "Failed to initialize LLM provider"

**Solution**: Ensure Google Cloud authentication is configured:
```bash
gcloud auth application-default login
```

### Issue: "MCP tool not found"

**Solution**: Check that:
1. MCP server URL is correct in `.env`
2. API key and bearer token are valid
3. MCP server is accessible

### Issue: "Port already in use"

**Solution**: Change the port in `.env` or kill the existing process:
```bash
# Find process
lsof -i :8004

# Kill process
kill -9 <PID>
```

## API Documentation

Once the agents are running, you can view the OpenAPI documentation:

- DSCore Assistant Agent: http://localhost:8004/docs
- DSCore MCP Agent: http://localhost:8011/docs
- Orchestrator: http://localhost:8000/docs

## Monitoring

### View Logs

The agents log to stdout. You can see:
- Startup messages
- Request/response logs
- Error messages

Example:
```
2024-02-03 18:00:00 - INFO - Starting DSCore Assistant Agent on 0.0.0.0:8004
2024-02-03 18:00:01 - INFO - ✓ Initialized LLM provider with model: gemini-2.0-flash-exp
2024-02-03 18:00:01 - INFO - ✓ LLM provider test successful
```

### Health Checks

Both agents expose `/health` endpoints for monitoring:

```bash
# Check all services
curl http://localhost:8000/health  # Orchestrator
curl http://localhost:8004/health  # Assistant Agent
curl http://localhost:8011/health  # MCP Agent
```

## Development Workflow

1. Make code changes
2. Restart the agent (uses `--reload` in dev mode)
3. Test with curl or pytest
4. Check logs for errors
5. Iterate

## Next Steps

- Read [AGENTS_IMPLEMENTATION.md](AGENTS_IMPLEMENTATION.md) for detailed implementation info
- Read [src/agents/dscore_assistant/README.md](src/agents/dscore_assistant/README.md) for Assistant Agent details
- Read [CLAUDE.md](CLAUDE.md) for Orchestrator architecture
