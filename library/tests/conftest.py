"""Shared fixtures for atomdance test suite."""

import pytest

from atomdance import Scene  # noqa: F401 — imported for fixtures


@pytest.fixture
def scene():
    """Fresh empty scene for each test."""
    s = Scene()
    yield s
    # Scene cleanup is via GC (__del__); there is no viewer to close on it.
