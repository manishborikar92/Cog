"""Shared pytest fixtures for Cog & Code unit and integration suites."""
from __future__ import annotations

import pytest

from cogandcode.core.hyperframes import find_cli
from cogandcode.core.paths import repo_root


@pytest.fixture(scope="session")
def root_dir():
    return repo_root()


@pytest.fixture(scope="session")
def hf_cli():
    return find_cli()
