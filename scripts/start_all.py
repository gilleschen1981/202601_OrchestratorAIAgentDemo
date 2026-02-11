#!/usr/bin/env python3
"""Start all services (Orchestrator + Agents)."""
import subprocess
import sys
import signal
import time
from pathlib import Path
from urllib.request import urlopen
from urllib.error import URLError

processes = []


def signal_handler(sig, frame):
    """Handle shutdown signal."""
    print("\n\n=== Shutting down all services ===")
    for p in processes:
        p.terminate()

    # Wait for graceful shutdown
    time.sleep(2)

    # Force kill if still running
    for p in processes:
        if p.poll() is None:
            p.kill()

    print("All services stopped")
    sys.exit(0)


def check_health(url: str, service_name: str, max_retries: int = 20, delay: float = 0.5) -> bool:
    """Check if a service is healthy by polling its health endpoint."""
    print(f"  Checking {service_name} health at {url}...", end=" ", flush=True)

    for attempt in range(max_retries):
        try:
            with urlopen(url, timeout=3) as response:
                if response.status == 200:
                    print("✓", flush=True)
                    return True
        except (URLError, OSError) as e:
            if attempt < max_retries - 1:
                if attempt > 0 and attempt % 5 == 0:
                    print(".", end="", flush=True)
                time.sleep(delay)
            continue

    print(" ✗ (failed to connect)", flush=True)
    return False


def cleanup_and_exit(error_msg: str):
    """Stop all processes and exit with error."""
    print(f"\n❌ Error: {error_msg}")

    # Check if this might be a virtual environment issue
    if "No module named" in error_msg or "ModuleNotFoundError" in error_msg:
        print("\n💡 Hint: Please ensure the virtual environment is activated:")
        print("   source .venv/bin/activate")
        print("   or use: .venv/bin/python ./scripts/start_all.py")

    print("\nStopping all services...")

    for p in processes:
        if p.poll() is None:
            p.terminate()

    time.sleep(1)

    for p in processes:
        if p.poll() is None:
            p.kill()

    sys.exit(1)


signal.signal(signal.SIGINT, signal_handler)
signal.signal(signal.SIGTERM, signal_handler)

# Get project root
project_root = Path(__file__).parent.parent

print("=" * 60, flush=True)
print("Starting DSCore AI Agent Ecosystem", flush=True)
print("=" * 60, flush=True)
print(flush=True)

# Start Orchestrator
print("[1/3] Starting Orchestrator (port 8000)...", flush=True)
orchestrator = subprocess.Popen(
    [
        sys.executable, "-m", "uvicorn",
        "orchestrator.main:app",
        "--host", "0.0.0.0",
        "--port", "8000",
        "--reload"
    ],
    cwd=project_root / "src",
    # Don't capture output - let logs show in terminal
)
processes.append(orchestrator)

# Check if process crashed immediately
time.sleep(1)
if orchestrator.poll() is not None:
    cleanup_and_exit("Orchestrator failed to start (process exited immediately) - check output above")

# Health check
if not check_health("http://localhost:8000/health", "Orchestrator"):
    cleanup_and_exit("Orchestrator failed health check")

# Start DSCore Assistant Agent
print("[2/3] Starting DSCore Assistant Agent (port 8004)...", flush=True)
assistant_agent = subprocess.Popen(
    [
        sys.executable, "-m", "uvicorn",
        "agents.dscore_assistant.main:app",
        "--host", "0.0.0.0",
        "--port", "8004",
        "--reload"
    ],
    cwd=project_root / "src",
    # Don't capture output - let logs show in terminal
)
processes.append(assistant_agent)

# Check if process crashed immediately
time.sleep(1)
if assistant_agent.poll() is not None:
    cleanup_and_exit("DSCore Assistant Agent failed to start (process exited immediately) - check output above")

# Health check
if not check_health("http://localhost:8004/health", "DSCore Assistant Agent"):
    cleanup_and_exit("DSCore Assistant Agent failed health check")

# Start DSCoreMCP Agent
print("[3/3] Starting DSCoreMCP Agent (port 8011)...", flush=True)
mcp_agent = subprocess.Popen(
    [
        sys.executable,
        str(project_root / "scripts" / "start_mcp_agent.py")
    ],
    cwd=project_root,
    # Don't capture output - let logs show in terminal
)
processes.append(mcp_agent)

# Check if process crashed immediately
time.sleep(1)
if mcp_agent.poll() is not None:
    cleanup_and_exit("DSCoreMCP Agent failed to start (process exited immediately) - check output above")

# Health check
if not check_health("http://localhost:8011/health", "DSCoreMCP Agent"):
    cleanup_and_exit("DSCoreMCP Agent failed health check")

print(flush=True)
print("=" * 60, flush=True)
print("✓ All services started successfully", flush=True)
print("=" * 60, flush=True)
print(flush=True)
print("Available services:", flush=True)
print("  - Orchestrator:          http://localhost:8000", flush=True)
print("  - Orchestrator Docs:     http://localhost:8000/docs", flush=True)
print(flush=True)
print("  - Assistant Agent:       http://localhost:8004", flush=True)
print("  - Assistant Agent Docs:  http://localhost:8004/docs", flush=True)
print("  - Assistant Agent Health: http://localhost:8004/health", flush=True)
print(flush=True)
print("  - DSCoreMCP Agent:       http://localhost:8011", flush=True)
print("  - MCP Agent Docs:        http://localhost:8011/docs", flush=True)
print("  - MCP Agent Health:      http://localhost:8011/health", flush=True)
print("  - MCP Agent Tools:       http://localhost:8011/tools", flush=True)
print(flush=True)
print("Press Ctrl+C to stop all services", flush=True)
print("=" * 60, flush=True)
print(flush=True)

# Wait for all processes
try:
    for p in processes:
        p.wait()
except KeyboardInterrupt:
    signal_handler(signal.SIGINT, None)
