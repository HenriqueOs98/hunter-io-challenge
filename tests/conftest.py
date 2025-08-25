"""Pytest configuration and shared fixtures."""

import pytest


@pytest.fixture
def api_key() -> str:
    """Return a test API key."""
    return "test-api-key-12345"


@pytest.fixture
def base_url() -> str:
    """Return the Hunter.io API base URL."""
    return "https://api.hunter.io"