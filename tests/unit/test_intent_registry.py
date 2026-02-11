"""Tests for Intent Registry."""

import pytest
from pathlib import Path

from orchestrator.registry.intent_registry import IntentRegistry


class TestIntentRegistry:
    """Test cases for IntentRegistry."""

    def test_load_intents_from_config(self, config_dir: Path):
        """Test loading intents from config directory."""
        registry = IntentRegistry(config_dir=config_dir)
        registry.load()

        intents = registry.get_all_intents()
        assert len(intents) > 0

    def test_load_categories(self, config_dir: Path):
        """Test loading categories - categories.json removed, categories derived from intents."""
        registry = IntentRegistry(config_dir=config_dir)
        registry.load()

        # Categories are no longer loaded from a separate file
        categories = registry.get_all_categories()
        assert len(categories) == 0

    def test_get_intent_by_id(self, config_dir: Path):
        """Test getting an intent by ID."""
        registry = IntentRegistry(config_dir=config_dir)
        registry.load()

        intent = registry.get_intent("create_order")
        assert intent is not None
        assert intent.id == "create_order"
        assert intent.agent_id == "mock-order-agent"

    def test_get_intents_by_category(self, config_dir: Path):
        """Test getting intents by category."""
        registry = IntentRegistry(config_dir=config_dir)
        registry.load()

        order_intents = registry.get_intents_by_category("order")
        assert len(order_intents) >= 1

        intent_ids = [i.id for i in order_intents]
        assert "create_order" in intent_ids

    def test_get_intents_for_llm(self, config_dir: Path):
        """Test formatting intents for LLM context."""
        registry = IntentRegistry(config_dir=config_dir)
        registry.load()

        llm_text = registry.get_intents_for_llm()
        assert "Intent: create_order" in llm_text
        assert "Category: order" in llm_text

    def test_reload(self, config_dir: Path):
        """Test hot reload functionality."""
        registry = IntentRegistry(config_dir=config_dir)
        registry.load()

        initial_count = len(registry.get_all_intents())

        registry.reload()

        assert len(registry.get_all_intents()) == initial_count
