# DSCore Assistant Agent

Default fallback agent for handling unknown intents and providing general assistance.

## Overview

The DSCore Assistant Agent serves as a conversational AI fallback when the Orchestrator cannot recognize the user's intent or when the confidence is too low. It uses Google Gemini to provide helpful, context-aware responses.

## Features

- **Fallback handling**: Responds when intent recognition fails
- **General assistance**: Answers questions about DSCore platform
- **Context-aware**: Considers conversation history and user context
- **LLM-powered**: Uses Google Gemini for natural language understanding

## Configuration

Environment variables (prefix: `DSCORE_ASSISTANT_`):

```bash
# Server settings
DSCORE_ASSISTANT_PORT=8004
DSCORE_ASSISTANT_HOST=0.0.0.0

# LLM settings
DSCORE_ASSISTANT_LLM_MODEL=gemini-2.0-flash-exp
DSCORE_ASSISTANT_LLM_TEMPERATURE=0.7
DSCORE_ASSISTANT_LLM_MAX_TOKENS=2048

# Google Cloud settings
DSCORE_ASSISTANT_GOOGLE_PROJECT_ID=your-project-id
DSCORE_ASSISTANT_GOOGLE_LOCATION=us-central1
```

## Running the Agent

### Using CLI entry point

```bash
# Make sure dependencies are installed
pip install -e .

# Run the agent
dscore-assistant-agent
```

### Using Python module

```bash
python -m agents.dscore_assistant.main
```

### Using uvicorn directly

```bash
uvicorn agents.dscore_assistant.main:app --host 0.0.0.0 --port 8004 --reload
```

## API Endpoints

### A2A Task Endpoint

**POST** `/agent/assistant`

Request body (A2A Task format):
```json
{
  "task_id": "unique-task-id",
  "intent": "unknown_intent",
  "input": {
    "message": "User's message",
    "recognized_intent": "optional-intent",
    "confidence": 0.3
  },
  "context": {
    "conversation_history": [
      {"role": "user", "content": "Previous message"},
      {"role": "assistant", "content": "Previous response"}
    ],
    "user_info": {},
    "patient_info": {}
  }
}
```

Response (A2A Task Result):
```json
{
  "task_id": "unique-task-id",
  "status": "completed",
  "result": {
    "response": "AI-generated response",
    "message": "AI-generated response"
  },
  "message": "Response generated successfully"
}
```

### Health Check

**GET** `/health`

Returns agent health status.

### Root Endpoint

**GET** `/`

Returns agent information and available endpoints.

## Architecture

```
dscore_assistant/
├── main.py              # FastAPI application and startup
├── config.py            # Configuration management
├── llm/
│   ├── __init__.py
│   └── provider.py      # LLM provider for Gemini
└── api/
    ├── dependencies.py  # FastAPI dependencies
    └── routes/
        ├── a2a.py       # A2A protocol handler
        └── health.py    # Health check routes
```

## Integration with Orchestrator

The Orchestrator routes tasks to this agent when:

1. **Unknown intent**: The intent recognition confidence is below the threshold
2. **Fallback intent**: The intent is explicitly set to `unknown_intent` or starts with `fallback_`
3. **General assistance**: The intent is mapped to this agent in the intent registry

The agent card is defined in: `config/agents/dscore-assistant-agent.json`

## Development

### Testing the agent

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

### Adding new capabilities

1. Update the system prompt in [config.py](config.py)
2. Modify the LLM provider logic in [llm/provider.py](llm/provider.py)
3. Add new A2A handlers in [api/routes/a2a.py](api/routes/a2a.py)

## Dependencies

- FastAPI
- Google Cloud AI Platform
- LangChain
- langchain-google-genai
- Google Auth

## Notes

- Requires Google Cloud authentication (gcloud auth login)
- Uses Application Default Credentials
- Supports conversation history for multi-turn dialogues
- Temperature set to 0.7 for more creative responses (vs 0.0 for intent recognition)
