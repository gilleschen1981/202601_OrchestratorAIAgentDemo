"""Agent Registry - loads and manages Agent Cards from JSON files."""

import json
import logging
from pathlib import Path

from orchestrator.models.agent import AgentCard

logger = logging.getLogger(__name__)


class AgentRegistry:
    """Registry for managing Agent Cards loaded from JSON files.

    Each agent has its own JSON file in config/agents/ directory.
    """

    def __init__(self, config_dir: Path | str | None = None):
        """Initialize the agent registry.

        Args:
            config_dir: Path to config directory. Defaults to project config/.
        """
        if config_dir is None:
            config_dir = Path(__file__).parent.parent.parent.parent / "config"
        self._config_dir = Path(config_dir)
        self._agents: dict[str, AgentCard] = {}

    @property
    def agents_dir(self) -> Path:
        """Path to agents configuration directory."""
        return self._config_dir / "agents"

    def load(self) -> None:
        """Load all agent cards from config/agents/ directory."""
        if not self.agents_dir.exists():
            logger.warning(f"Agents directory not found: {self.agents_dir}")
            return

        for agent_file in self.agents_dir.glob("*.json"):
            self._load_agent_file(agent_file)

        logger.info(f"Loaded {len(self._agents)} agents")

    def _load_agent_file(self, file_path: Path) -> None:
        """Load a single agent card from JSON file."""
        try:
            with open(file_path, encoding="utf-8") as f:
                data = json.load(f)

            agent = AgentCard(**data)
            self._agents[agent.id] = agent
            logger.debug(f"Loaded agent: {agent.id} from {file_path.name}")

        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in {file_path}: {e}")
        except Exception as e:
            logger.error(f"Error loading agent from {file_path}: {e}")

    def reload(self) -> None:
        """Reload all agent cards (hot reload support)."""
        self._agents.clear()
        self.load()

    def get_agent(self, agent_id: str) -> AgentCard | None:
        """Get an agent card by ID."""
        return self._agents.get(agent_id)

    def get_all_agents(self) -> list[AgentCard]:
        """Get all registered agents."""
        return list(self._agents.values())

    def get_agent_by_capability(self, capability: str) -> list[AgentCard]:
        """Find agents that have a specific capability."""
        return [
            agent for agent in self._agents.values() if capability in agent.capabilities
        ]

    def has_agent(self, agent_id: str) -> bool:
        """Check if an agent is registered."""
        return agent_id in self._agents
