#!/usr/bin/env python3
"""Test DSCore Assistant Agent with sample A2A requests."""
import httpx
import json
import sys


def test_health_check():
    """Test health check endpoint."""
    print("Testing health check endpoint...")
    try:
        response = httpx.get("http://localhost:8004/health", timeout=5.0)
        response.raise_for_status()
        print(f"✓ Health check passed: {response.json()}")
        return True
    except Exception as e:
        print(f"✗ Health check failed: {e}")
        return False


def test_root_endpoint():
    """Test root endpoint."""
    print("\nTesting root endpoint...")
    try:
        response = httpx.get("http://localhost:8004/", timeout=5.0)
        response.raise_for_status()
        data = response.json()
        print(f"✓ Root endpoint passed")
        print(f"  Service: {data.get('service')}")
        print(f"  Description: {data.get('description')}")
        return True
    except Exception as e:
        print(f"✗ Root endpoint failed: {e}")
        return False


def test_unknown_intent():
    """Test A2A endpoint with unknown intent (fallback)."""
    print("\nTesting unknown intent (fallback)...")
    task = {
        "task_id": "test-unknown-001",
        "intent": "unknown_intent",
        "input": {
            "message": "What is the DSCore platform?",
            "recognized_intent": None,
            "confidence": 0.3
        },
        "context": {
            "conversation_history": []
        }
    }

    try:
        response = httpx.post(
            "http://localhost:8004/agent/assistant",
            json=task,
            timeout=30.0
        )
        response.raise_for_status()
        result = response.json()

        print(f"✓ Unknown intent test passed")
        print(f"  Task ID: {result.get('task_id')}")
        print(f"  Status: {result.get('status')}")
        print(f"  Response: {result.get('result', {}).get('response', '')[:100]}...")
        return True
    except Exception as e:
        print(f"✗ Unknown intent test failed: {e}")
        if hasattr(e, 'response'):
            print(f"  Response: {e.response.text}")
        return False


def test_general_help():
    """Test A2A endpoint with general help intent."""
    print("\nTesting general help intent...")
    task = {
        "task_id": "test-help-002",
        "intent": "general_help",
        "input": {
            "message": "How do I create a new order?"
        },
        "context": {
            "conversation_history": [
                {"role": "user", "content": "Hello"},
                {"role": "assistant", "content": "Hello! I'm the DSCore AI assistant, happy to help you."}
            ]
        }
    }

    try:
        response = httpx.post(
            "http://localhost:8004/agent/assistant",
            json=task,
            timeout=30.0
        )
        response.raise_for_status()
        result = response.json()

        print(f"✓ General help test passed")
        print(f"  Task ID: {result.get('task_id')}")
        print(f"  Status: {result.get('status')}")
        print(f"  Response: {result.get('result', {}).get('response', '')[:100]}...")
        return True
    except Exception as e:
        print(f"✗ General help test failed: {e}")
        if hasattr(e, 'response'):
            print(f"  Response: {e.response.text}")
        return False


def test_with_patient_context():
    """Test A2A endpoint with patient context."""
    print("\nTesting with patient context...")
    task = {
        "task_id": "test-context-003",
        "intent": "general_help",
        "input": {
            "message": "What treatment does this patient need?"
        },
        "context": {
            "patient_info": {
                "patient_id": "patient-123",
                "name": "John Doe",
                "age": 45
            },
            "conversation_history": []
        }
    }

    try:
        response = httpx.post(
            "http://localhost:8004/agent/assistant",
            json=task,
            timeout=30.0
        )
        response.raise_for_status()
        result = response.json()

        print(f"✓ Patient context test passed")
        print(f"  Task ID: {result.get('task_id')}")
        print(f"  Status: {result.get('status')}")
        print(f"  Response: {result.get('result', {}).get('response', '')[:100]}...")
        return True
    except Exception as e:
        print(f"✗ Patient context test failed: {e}")
        if hasattr(e, 'response'):
            print(f"  Response: {e.response.text}")
        return False


def main():
    """Run all tests."""
    print("=" * 60)
    print("Testing DSCore Assistant Agent")
    print("=" * 60)
    print()

    results = []

    # Run tests
    results.append(("Health Check", test_health_check()))
    results.append(("Root Endpoint", test_root_endpoint()))
    results.append(("Unknown Intent", test_unknown_intent()))
    results.append(("General Help", test_general_help()))
    results.append(("Patient Context", test_with_patient_context()))

    # Summary
    print("\n" + "=" * 60)
    print("Test Summary")
    print("=" * 60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {name}")

    print(f"\nTotal: {passed}/{total} tests passed")

    if passed == total:
        print("\n✓ All tests passed!")
        return 0
    else:
        print(f"\n✗ {total - passed} test(s) failed")
        return 1


if __name__ == "__main__":
    sys.exit(main())
