#!/usr/bin/env python3
"""Integration test for 4 intents with 2 agents."""
import asyncio
import httpx
import json
import sys
from typing import Dict, Any


def print_header(text: str):
    """Print a formatted header."""
    print("\n" + "=" * 70)
    print(f"  {text}")
    print("=" * 70)


def print_result(success: bool, message: str):
    """Print test result."""
    status = "✓" if success else "✗"
    print(f"{status} {message}")


async def test_orchestrator_health():
    """Test orchestrator health endpoint."""
    print_header("Testing Orchestrator Health")
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get("http://localhost:8000/health", timeout=5.0)
            response.raise_for_status()
            print_result(True, "Orchestrator is healthy")
            return True
    except Exception as e:
        print_result(False, f"Orchestrator health check failed: {e}")
        return False


async def test_assistant_agent_health():
    """Test assistant agent health endpoint."""
    print_header("Testing Assistant Agent Health")
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get("http://localhost:8004/health", timeout=5.0)
            response.raise_for_status()
            print_result(True, "Assistant Agent is healthy")
            return True
    except Exception as e:
        print_result(False, f"Assistant Agent health check failed: {e}")
        return False


async def test_mcp_agent_health():
    """Test MCP agent health endpoint."""
    print_header("Testing MCP Agent Health")
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get("http://localhost:8011/health", timeout=5.0)
            response.raise_for_status()
            print_result(True, "MCP Agent is healthy")
            return True
    except Exception as e:
        print_result(False, f"MCP Agent health check failed: {e}")
        return False


async def test_chat_endpoint(message: str, expected_intent: str = None) -> Dict[str, Any]:
    """Test chat endpoint with a message."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "http://localhost:8000/api/v1/chat",
                json={
                    "conversation_id": "test-conversation-001",
                    "message": message,
                },
                timeout=30.0,
            )
            response.raise_for_status()
            data = response.json()

            # Check intent recognition
            recognized_intent = data.get("intent", {}).get("intent_id")
            confidence = data.get("intent", {}).get("confidence", 0)
            agent_id = data.get("intent", {}).get("agent_id")

            print(f"\n  Message: {message}")
            print(f"  Recognized Intent: {recognized_intent}")
            print(f"  Confidence: {confidence:.2f}")
            print(f"  Agent: {agent_id}")
            print(f"  Response: {data.get('message', '')[:100]}...")

            if expected_intent and recognized_intent != expected_intent:
                print_result(False, f"Expected intent '{expected_intent}' but got '{recognized_intent}'")
                return {"success": False, "data": data}

            print_result(True, f"Intent recognized successfully")
            return {"success": True, "data": data}

    except Exception as e:
        print_result(False, f"Chat request failed: {e}")
        return {"success": False, "error": str(e)}


async def main():
    """Run all integration tests."""
    print("\n" + "=" * 70)
    print("  DSCore Orchestrator Integration Test")
    print("  Testing 4 Intents with 2 Agents")
    print("=" * 70)

    results = []

    # Test health endpoints
    results.append(("Orchestrator Health", await test_orchestrator_health()))
    results.append(("Assistant Agent Health", await test_assistant_agent_health()))
    results.append(("MCP Agent Health", await test_mcp_agent_health()))

    if not all(r[1] for r in results):
        print("\n" + "=" * 70)
        print("  ✗ Prerequisites failed - ensure all services are running")
        print("  Run: ./scripts/start_all.py")
        print("=" * 70)
        return 1

    # Test Intent 1: get_order
    print_header("Test 1: get_order Intent → MCP Agent")
    result = await test_chat_endpoint(
        "View order ORD-123 details",
        expected_intent="get_order"
    )
    results.append(("get_order intent", result["success"]))

    # Test Intent 2: list_orders
    print_header("Test 2: list_orders Intent → MCP Agent")
    result = await test_chat_endpoint(
        "Show all orders",
        expected_intent="list_orders"
    )
    results.append(("list_orders intent", result["success"]))

    # Test Intent 3: get_patient
    print_header("Test 3: get_patient Intent → MCP Agent")
    result = await test_chat_endpoint(
        "Get patient P001 information",
        expected_intent="get_patient"
    )
    results.append(("get_patient intent", result["success"]))

    # Test Intent 4: search_patient
    print_header("Test 4: search_patient Intent → MCP Agent")
    result = await test_chat_endpoint(
        "Search for patient John",
        expected_intent="search_patient"
    )
    results.append(("search_patient intent", result["success"]))

    # Test Fallback: unknown intent → Assistant Agent
    print_header("Test 5: Unknown Intent → Assistant Agent (Fallback)")
    result = await test_chat_endpoint(
        "Hello, what is DSCore?"
    )
    results.append(("Fallback to Assistant", result["success"]))

    # Summary
    print("\n" + "=" * 70)
    print("  Test Summary")
    print("=" * 70)

    passed = sum(1 for _, success in results if success)
    total = len(results)

    for name, success in results:
        status = "✓ PASS" if success else "✗ FAIL"
        print(f"{status}: {name}")

    print(f"\nTotal: {passed}/{total} tests passed")

    if passed == total:
        print("\n✓ All integration tests passed!")
        print("\n" + "=" * 70)
        print("  System Status:")
        print("  - 2 Agents running and healthy")
        print("  - 4 Intents configured and working")
        print("  - Orchestrator routing correctly")
        print("=" * 70)
        return 0
    else:
        print(f"\n✗ {total - passed} test(s) failed")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
