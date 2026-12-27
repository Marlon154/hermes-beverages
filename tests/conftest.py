from __future__ import annotations

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from support import ROOT, load, store_module


@pytest.fixture
def store(tmp_path):
    return store_module.Store(tmp_path / "data")


@pytest.fixture
def api(store, monkeypatch):
    """The API as Hermes mounts it: loaded from its file, without the plugin package around it."""
    module = load("beverages_dashboard_api", ROOT / "dashboard" / "plugin_api.py")
    monkeypatch.setattr(module.host, "open_store", lambda: module.stores.Store(store.data_dir))
    app = FastAPI()
    app.include_router(module.router)
    return TestClient(app)
