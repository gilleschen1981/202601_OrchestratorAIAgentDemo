#!/bin/bash

# Test script for DSCore Assistant Agent
# This script starts the agent and runs a simple test

echo "Starting DSCore Assistant Agent on port 8004..."

# Start the agent in the background
dscore-assistant-agent &
AGENT_PID=$!

# Wait for agent to start
echo "Waiting for agent to start..."
sleep 5

# Test health endpoint
echo -e "\n=== Testing health endpoint ==="
curl -s http://localhost:8004/health | jq .

# Test root endpoint
echo -e "\n=== Testing root endpoint ==="
curl -s http://localhost:8004/ | jq .

# Test A2A endpoint with unknown intent
echo -e "\n=== Testing A2A endpoint with unknown intent ==="
curl -s -X POST http://localhost:8004/agent/assistant \
  -H "Content-Type: application/json" \
  -d '{
    "task_id": "test-123",
    "intent": "unknown_intent",
    "input": {
      "message": "What is DSCore?",
      "recognized_intent": null,
      "confidence": 0.3
    },
    "context": {
      "conversation_history": []
    }
  }' | jq .

# Test A2A endpoint with general assistance
echo -e "\n=== Testing A2A endpoint with general assistance ==="
curl -s -X POST http://localhost:8004/agent/assistant \
  -H "Content-Type: application/json" \
  -d '{
    "task_id": "test-456",
    "intent": "general_help",
    "input": {
      "message": "How do I create an order?"
    },
    "context": {}
  }' | jq .

# Clean up
echo -e "\n=== Cleaning up ==="
kill $AGENT_PID
echo "Agent stopped."
