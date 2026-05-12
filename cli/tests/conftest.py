"""Shared test fixtures."""

import pytest

from zhihu_cli.config import Settings


@pytest.fixture
def settings():
    """Return a Settings instance with test credentials."""
    return Settings(app_key="test_app_key", app_secret="test_app_secret", zhihu_bear_token="test_bearer_token")
