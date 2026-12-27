"""The plugin's HTTP API, mounted by Hermes at ``/api/plugins/beverages/`` behind its login."""

from __future__ import annotations

import importlib
import importlib.util
import logging
import sys
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Body, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.routing import APIRoute

_PACKAGE = "hermes_beverages_api"
log = logging.getLogger(__name__)


def _load_package():
    """Import the plugin directory as a package. Hermes loads this file on its own, without a parent."""
    for name in [name for name in sys.modules if name.partition(".")[0] == _PACKAGE]:
        del sys.modules[name]  # left over from the version before an update
    root = Path(__file__).resolve().parent.parent
    spec = importlib.util.spec_from_file_location(
        _PACKAGE, root / "__init__.py", submodule_search_locations=[str(root)])
    package = importlib.util.module_from_spec(spec)
    sys.modules[_PACKAGE] = package
    spec.loader.exec_module(package)
    return (importlib.import_module(f"{_PACKAGE}.{name}") for name in ("core.store", "host"))


stores, host = _load_package()


def _error(status: int, code: str, message: str, values: dict[str, Any] | None = None) -> HTTPException:
    return HTTPException(status, {"code": code, "message": message, "values": values or {}})


class _Route(APIRoute):
    """Turns every error into ``{"detail": {"code", "message", "values"}}``, so the page can translate it."""

    def get_route_handler(self):
        handler = super().get_route_handler()

        async def handle(request):
            try:
                return await handler(request)
            except stores.BeverageError as exc:
                raise _error(404 if exc.code == "not_found" else 400, exc.code, str(exc), exc.values) from None
            except RequestValidationError:
                raise _error(400, "bad_request", "The request is not valid.") from None
            except HTTPException:
                raise
            except Exception as exc:
                log.exception("beverages API failed")
                raise _error(500, "failed", f"The inventory failed: {type(exc).__name__}: {exc}") from None

        return handle


router = APIRouter(route_class=_Route)

# Plain functions, not coroutines: FastAPI runs them in threads, so SQLite never blocks Hermes.


@router.get("/items")
def list_items(q: str = "", type: str = "", stock: str = "in_stock") -> dict[str, Any]:
    return {"items": host.open_store().list(query=q, type=type or None, stock=stock)}


@router.get("/summary")
def summary() -> dict[str, Any]:
    return host.open_store().summary()


@router.post("/items")
def add_item(fields: dict[str, Any] = Body(...)) -> dict[str, Any]:
    return host.open_store().add(fields)


@router.get("/items/{item_id}")
def get_item(item_id: int) -> dict[str, Any]:
    return host.open_store().get(item_id)


@router.patch("/items/{item_id}")
def update_item(item_id: int, changes: dict[str, Any] = Body(...)) -> dict[str, Any]:
    return host.open_store().update(item_id, changes)


@router.post("/items/{item_id}/count")
def change_count(item_id: int, body: dict[str, Any] = Body(...)) -> dict[str, Any]:
    return host.open_store().change_count(item_id, body.get("change"))


@router.delete("/items/{item_id}")
def delete_item(item_id: int) -> dict[str, Any]:
    host.open_store().delete(item_id)
    return {"deleted": item_id}
