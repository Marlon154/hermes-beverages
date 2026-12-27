"""Loads the plugin the way Hermes does, as a package."""

from __future__ import annotations

import importlib
import importlib.util
import sys
import types
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TODAY = date(2026, 6, 1)


def load(name: str, path: Path, **options) -> types.ModuleType:
    spec = importlib.util.spec_from_file_location(name, path, **options)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


plugin = load("beverages_plugin", ROOT / "__init__.py", submodule_search_locations=[str(ROOT)])
store_module, backup, tools, cli = (
    importlib.import_module(f"beverages_plugin.{name}") for name in ("core.store", "core.backup", "tools", "cli"))
