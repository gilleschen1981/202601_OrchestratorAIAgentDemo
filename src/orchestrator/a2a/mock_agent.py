"""Mock Agent - simple mock agents for POC testing."""

import logging
from typing import Any

from orchestrator.a2a.models import Task, TaskResult

logger = logging.getLogger(__name__)


class MockAgent:
    """Base class for mock agents used in POC testing."""

    def __init__(self, agent_id: str, name: str):
        """Initialize mock agent.

        Args:
            agent_id: Agent identifier.
            name: Human-readable agent name.
        """
        self.agent_id = agent_id
        self.name = name

    async def handle_task(self, task: Task) -> TaskResult:
        """Handle a task. Override in subclasses.

        Args:
            task: Task to handle.

        Returns:
            TaskResult with response.
        """
        raise NotImplementedError


class MockOrderAgent(MockAgent):
    """Mock agent for order-related operations."""

    def __init__(self):
        super().__init__("mock-order-agent", "Mock Order Agent")

    async def handle_task(self, task: Task) -> TaskResult:
        """Handle order-related tasks."""
        logger.info(f"MockOrderAgent handling task: {task.intent}")

        if task.intent == "create_order":
            return TaskResult(
                task_id=task.task_id,
                status="completed",
                result={
                    "order_id": "ORD-2024-001",
                    "status": "created",
                },
                message="Order created successfully. Order number: ORD-2024-001",
            )
        elif task.intent == "query_order":
            return TaskResult(
                task_id=task.task_id,
                status="completed",
                result={
                    "orders": [
                        {"order_id": "ORD-2024-001", "status": "processing"},
                    ]
                },
                message="Found 1 order.",
            )
        else:
            return TaskResult(
                task_id=task.task_id,
                status="failed",
                error=f"Unknown intent: {task.intent}",
            )


class MockShowMeAgent(MockAgent):
    """Mock agent for patient information display."""

    def __init__(self):
        super().__init__("mock-showme-agent", "Mock ShowMe Agent")

    async def handle_task(self, task: Task) -> TaskResult:
        """Handle patient information display tasks."""
        logger.info(f"MockShowMeAgent handling task: {task.intent}")

        return TaskResult(
            task_id=task.task_id,
            status="completed",
            result={
                "patient_info": {
                    "patient_id": task.input.get("patient_id", "P001"),
                    "name": "John Smith",
                    "age": 35,
                },
                "treatments": [
                    {"type": "crown", "date": "2024-01-15", "status": "completed"}
                ],
            },
            message="Patient information and treatment records displayed.",
        )


class MockChatAgent(MockAgent):
    """Mock agent for general chat/assistant."""

    def __init__(self):
        super().__init__("mock-chat-agent", "Mock Chat Agent")

    async def handle_task(self, task: Task) -> TaskResult:
        """Handle general chat tasks."""
        logger.info(f"MockChatAgent handling task: {task.intent}")

        user_message = task.input.get("message", "")

        return TaskResult(
            task_id=task.task_id,
            status="completed",
            result={},
            message=f"Hello! I'm the DSCore AI assistant. Regarding your message \"{user_message[:50]}\", I can help you with orders, patient information, and other tasks. How may I assist you?",
        )


class MockDScoreAssistantAgent(MockAgent):
    """Mock agent for DScore assistant - handles unknown intents as fallback."""

    def __init__(self):
        super().__init__("dscore-assistant-agent", "DScore Assistant Agent")

    async def handle_task(self, task: Task) -> TaskResult:
        """Handle unknown intents and general assistance."""
        logger.info(f"MockDScoreAssistantAgent handling task: {task.intent}")

        user_message = task.input.get("message", "")

        return TaskResult(
            task_id=task.task_id,
            status="completed",
            result={},
            message=f"Hello! I'm the DSCore AI assistant. I noticed you said \"{user_message}\". While I'm not sure exactly what operation you need, I can help you with:\n"
            f"• Creating or querying orders\n"
            f"• Viewing patient information and treatment records\n"
            f"• Answering general questions\n\n"
            f"What would you like to do?",
        )


# Registry of mock agents
MOCK_AGENTS: dict[str, MockAgent] = {
    "mock-order-agent": MockOrderAgent(),
    "mock-showme-agent": MockShowMeAgent(),
    "mock-chat-agent": MockChatAgent(),
    "dscore-assistant-agent": MockDScoreAssistantAgent(),
}


def get_mock_agent(agent_id: str) -> MockAgent | None:
    """Get a mock agent by ID.

    Args:
        agent_id: Agent identifier.

    Returns:
        MockAgent instance or None if not found.
    """
    return MOCK_AGENTS.get(agent_id)
