"""Tests for Agent Registry."""

import pytest
from pathlib import Path

from orchestrator.registry.agent_registry import AgentRegistry


class TestAgentRegistry:
    """Test cases for AgentRegistry."""

    def test_load_agents_from_config(self, config_dir: Path):
        """Test loading agents from config directory."""
        registry = AgentRegistry(config_dir=config_dir)
        registry.load()

        agents = registry.get_all_agents()
        assert len(agents) > 0

    def test_get_agent_by_id(self, config_dir: Path):
        """Test getting an agent by ID."""
        registry = AgentRegistry(config_dir=config_dir)
        registry.load()

        agent = registry.get_agent("mock-order-agent")
        assert agent is not None
        assert agent.id == "mock-order-agent"
        assert agent.name == "Mock Order Agent"

    def test_get_agent_by_capability(self, config_dir: Path):
        """Test finding agents by capability."""
        registry = AgentRegistry(config_dir=config_dir)
        registry.load()

        agents = registry.get_agent_by_capability("order.create")
        assert len(agents) >= 1

        agent_ids = [a.id for a in agents]
        assert "mock-order-agent" in agent_ids

    def test_has_agent(self, config_dir: Path):
        """Test checking if agent exists."""
        registry = AgentRegistry(config_dir=config_dir)
        registry.load()

        assert registry.has_agent("mock-order-agent") is True
        assert registry.has_agent("nonexistent-agent") is False

    def test_reload(self, config_dir: Path):
        """Test hot reload functionality."""
        registry = AgentRegistry(config_dir=config_dir)
        registry.load()

        initial_count = len(registry.get_all_agents())

        registry.reload()

        assert len(registry.get_all_agents()) == initial_count
