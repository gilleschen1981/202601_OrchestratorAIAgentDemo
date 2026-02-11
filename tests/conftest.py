"""Pytest fixtures for Orchestrator tests."""

import pytest
from pathlib import Path


@pytest.fixture
def config_dir() -> Path:
    """Return the path to the test configuration directory."""
    return Path(__file__).parent.parent / "config"


@pytest.fixture
def test_data_dir() -> Path:
    """Return the path to the test data directory."""
    return Path(__file__).parent / "evaluation" / "test_data"
