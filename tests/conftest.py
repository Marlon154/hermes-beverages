from __future__ import annotations

import pytest
from support import store_module


@pytest.fixture
def store(tmp_path):
    return store_module.Store(tmp_path / "data")
