"""Fixtures for kmaudit's tests."""

# Throwaway comment to check that CI skips kmctl on a kmaudit-only change.
import os
import shutil
from collections.abc import Iterator

import pytest


@pytest.fixture(autouse=True, scope="session")
def _uv_cache(tmp_path_factory: pytest.TempPathFactory) -> Iterator[None]:
    """Give the run its own uv cache, and delete it when the run ends.

    The integration tests start uv and uvx, which keep every environment they
    build in the shared cache for good. Without this, running these tests
    alone grows that cache.
    """
    cache = tmp_path_factory.mktemp("uv-cache")
    saved = os.environ.get("UV_CACHE_DIR")
    os.environ["UV_CACHE_DIR"] = str(cache)
    yield
    if saved is None:
        os.environ.pop("UV_CACHE_DIR", None)
    else:
        os.environ["UV_CACHE_DIR"] = saved
    shutil.rmtree(cache, ignore_errors=True)
