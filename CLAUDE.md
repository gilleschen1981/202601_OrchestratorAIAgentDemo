# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Gen AI Orchestrator is the entry point for the DSCore AI Agent Ecosystem. It's a FastAPI service that:
- Receives natural language user input
- Performs LLM-based intent recognition
- Routes requests to appropriate AI agents via the A2A (Agent-to-Agent) protocol

This is a Python 3.11+ project using LangChain 1.0+, Google Cloud AI Platform (Gemini), and FastAPI.

## Development Commands

### Setup
```bash
# Create virtual environment
python3.11 -m venv .venv
source .venv/bin/activate

# Install with dev dependencies
pip install -e ".[dev]"

# For China region support (Qwen/DashScope)
pip install -e ".[china]"
```

### Running the Service
```bash
# Using the CLI entry point
orchestrator

# Or with uvicorn directly for development
uvicorn orchestrator.main:app --reload

# Service runs on http://localhost:8000
# API docs available at http://localhost:8000/docs
```

### Testing
```bash
# Run all tests
pytest

# Run specific test categories
pytest tests/unit
pytest tests/integration
pytest tests/evaluation

# Run with coverage
pytest --cov=orchestrator

# Run a single test file
pytest tests/unit/test_intent_engine.py

# Run a specific test
pytest tests/unit/test_intent_engine.py::test_recognize_intent
```

### Code Quality
```bash
# Format code (line length: 100)
black src/ tests/

# Lint with ruff
ruff check src/ tests/

# Type checking
mypy src/
```

## Architecture

### Core Components

1. **Intent Engine** ([src/orchestrator/core/intent_engine.py](src/orchestrator/core/intent_engine.py))
   - LLM-based intent recognition using structured prompts
   - Confidence-based execution with three thresholds:
     - High (≥0.8): Direct execution
     - Medium (0.6-0.8): Execute with logging
     - Low (0.4-0.6): Return alternatives for user confirmation
     - Below 0.4: Return `unknown_intent`
   - Extracts parameters from user messages
   - Returns alternative intents when confidence is low

2. **Registry System** ([src/orchestrator/registry/](src/orchestrator/registry/))
   - **IntentRegistry**: Loads intent definitions from `config/intents/*.json`
   - **AgentRegistry**: Loads agent cards from `config/agents/*.json`
   - Supports hot reload via `reload()` method
   - Formats intents and categories for LLM context

3. **Context Manager** ([src/orchestrator/core/context_manager.py](src/orchestrator/core/context_manager.py))
   - Manages multi-turn conversation state
   - Tracks conversation history (max 20 messages by default)
   - Maintains user context, patient context, and intent context
   - Intent switch detection and tracking
   - Currently in-memory (consider Redis for production)

4. **A2A Protocol** ([src/orchestrator/a2a/](src/orchestrator/a2a/))
   - HTTP/JSON-RPC client for agent communication
   - Task model: `{task_id, intent, input, context}`
   - TaskResult model: `{task_id, status, result, error, message}`
   - Async HTTP client with timeout and retry support
   - X-User-Passport header for authentication

5. **LLM Provider Abstraction** ([src/orchestrator/llm/](src/orchestrator/llm/))
   - Abstract `LLMProvider` interface
   - `GeminiProvider` for Google Gemini (international)
   - China region support via DashScope optional dependency
   - `generate()`, `stream()`, and `generate_json()` methods
   - Uses LangChain for message handling

### Configuration System

All configuration is JSON-based in the `config/` directory:

- **config/intents/*.json**: Intent definitions with:
  - `id`, `name`, `category`, `description`
  - `agent_id`: Which agent handles this intent
  - `examples` and `negative_examples` for LLM few-shot learning
  - `input_template` and `output_template` for parameter schemas
  - `capabilities`: List of capabilities required
  - `prerequisite`: Optional requirements (e.g., "需要已选择患者")

- **config/agents/*.json**: Agent cards with:
  - `id`, `name`, `description`, `version`
  - `endpoint`: HTTP endpoint for A2A communication
  - `capabilities`: What the agent can do
  - `input_schema` and `output_schema`: JSON schemas
  - `supported_modalities`: e.g., ["text"]

- **config/categories/categories.json**: Intent categories
  - Groups related intents
  - Used in LLM prompts for better intent recognition

### API Endpoints

- `POST /api/v1/chat` - Main chat endpoint (accepts user messages, returns agent responses)
- `GET /api/v1/intents` - List all available intents
- `GET /health` - Health check
- UI routes for web interface

### Request Flow

1. User message arrives at `/api/v1/chat`
2. ContextManager retrieves/creates conversation context
3. IntentEngine calls LLM to recognize intent:
   - Formats categories and intents from registries
   - Includes conversation history if available
   - LLM returns structured JSON with intent, confidence, reasoning, and parameters
4. If confidence is sufficient, Orchestrator resolves the agent from IntentRegistry
5. A2AClient sends Task to agent endpoint
6. Agent response returned to user, context updated

### Dependencies and Dependency Injection

The service uses FastAPI's dependency injection ([src/orchestrator/api/dependencies.py](src/orchestrator/api/dependencies.py)):
- `get_intent_registry()` - Singleton IntentRegistry
- `get_agent_registry()` - Singleton AgentRegistry
- `get_context_manager()` - Singleton ContextManager
- `get_llm_provider()` - Singleton LLMProvider
- `get_intent_engine()` - IntentEngine instance
- `get_a2a_client()` - A2AClient instance

Registries are pre-loaded on application startup.

## Important Implementation Details

### Intent Recognition Prompt Structure

The IntentEngine builds prompts with:
1. System prompt defining the task
2. Categories list (for high-level grouping)
3. Available intents with descriptions and examples
4. Conversation history (if multi-turn)
5. Current user message

The LLM must return JSON with: `{intent_id, confidence, reasoning, extracted_parameters, alternative_intents}`

### Multi-turn Conversation

Conversations are stateful:
- Each conversation has a unique `conversation_id`
- Context includes: message history, current intent, patient info, user info
- Intent switches are tracked in `intent_context.previous_intents`
- Use `context.get_history_for_llm()` to format history for prompts

### Google Cloud Authentication

The service requires Google Cloud credentials:
```bash
gcloud auth login
gcloud auth application-default login
```

For production, use service account credentials.

### Adding New Intents

1. Define the intent in a JSON file under `config/intents/`
2. Specify the `agent_id` for routing
3. Add examples for better LLM recognition
4. Define `input_template` for parameter extraction
5. No code changes needed - registries auto-load on startup
6. Hot reload: Call `IntentRegistry.reload()` without restart

### Testing Patterns

- Unit tests use mocked LLM responses
- Integration tests use mock agents ([src/orchestrator/a2a/mock_agent.py](src/orchestrator/a2a/mock_agent.py))
- Evaluation tests in `tests/evaluation/` for intent recognition quality
- Use `pytest.mark.asyncio` for async tests
