"""Shared pytest fixtures for Cog & Code unit tests."""
from __future__ import annotations

import pytest

from cogandcode.core.env import repo_root


@pytest.fixture(scope="session")
def root_dir():
    return repo_root()
