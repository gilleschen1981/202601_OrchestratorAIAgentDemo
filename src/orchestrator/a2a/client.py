"""A2A Client - HTTP/JSON-RPC client for agent communication."""

import logging
from typing import Any

import httpx

from orchestrator.a2a.models import Task, TaskResult
from orchestrator.models.agent import AgentCard, AgentResponse, TaskStatus

logger = logging.getLogger(__name__)


class A2AClient:
    """HTTP client for A2A protocol communication with agents."""

    def __init__(
        self,
        timeout: float = 30.0,
        max_retries: int = 3,
    ):
        """Initialize A2A client.

        Args:
            timeout: Request timeout in seconds.
            max_retries: Maximum retry attempts for failed requests.
        """
        self._timeout = timeout
        self._max_retries = max_retries
        self._client = httpx.AsyncClient(timeout=timeout)

    async def run_task(
        self,
        agent: AgentCard,
        task: Task,
        passport: str | None = None,
    ) -> AgentResponse:
        """Execute a task on an agent.

        Args:
            agent: Agent card with endpoint information.
            task: Task to execute.
            passport: Optional user passport for authentication.

        Returns:
            AgentResponse with task result.
        """
        logger.info(f"[A2A] >>> Sending task to agent: {agent.id}")
        logger.info(f"[A2A] >>> Endpoint: {agent.endpoint}")
        logger.info(f"[A2A] >>> Task ID: {task.task_id}")
        logger.info(f"[A2A] >>> Intent: {task.intent}")
        logger.info(f"[A2A] >>> Input: {task.input}")

        headers = {"Content-Type": "application/json"}
        if passport:
            headers["X-User-Passport"] = passport

        try:
            response = await self._client.post(
                agent.endpoint,
                json=task.model_dump(),
                headers=headers,
            )
            response.raise_for_status()

            result = TaskResult(**response.json())

            logger.info(f"[A2A] <<< Response from agent: {agent.id}")
            logger.info(f"[A2A] <<< Status: {result.status}")
            logger.info(f"[A2A] <<< Message: {result.message}")
            logger.info(f"[A2A] <<< Result: {result.result}")
            if result.error:
                logger.warning(f"[A2A] <<< Error: {result.error}")

            return AgentResponse(
                task_id=result.task_id,
                status=self._map_status(result.status),
                result=result.result,
                error=result.error,
                message=result.message,
            )

        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error from agent {agent.id}: {e}")
            return AgentResponse(
                task_id=task.task_id,
                status=TaskStatus.FAILED,
                error=f"HTTP {e.response.status_code}: {e.response.text}",
            )
        except httpx.RequestError as e:
            logger.error(f"Request error to agent {agent.id}: {e}")
            return AgentResponse(
                task_id=task.task_id,
                status=TaskStatus.FAILED,
                error=f"Connection error: {str(e)}",
            )
        except Exception as e:
            logger.error(f"Unexpected error calling agent {agent.id}: {e}")
            return AgentResponse(
                task_id=task.task_id,
                status=TaskStatus.FAILED,
                error=str(e),
            )

    def _map_status(self, status: str) -> TaskStatus:
        """Map A2A status string to TaskStatus enum."""
        status_map = {
            "completed": TaskStatus.COMPLETED,
            "failed": TaskStatus.FAILED,
            "pending": TaskStatus.PENDING,
            "running": TaskStatus.RUNNING,
            "cancelled": TaskStatus.CANCELLED,
        }
        return status_map.get(status.lower(), TaskStatus.FAILED)

    async def close(self) -> None:
        """Close the HTTP client."""
        await self._client.aclose()

    async def __aenter__(self) -> "A2AClient":
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.close()
