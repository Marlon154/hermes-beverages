"""The agent tools. Every handler takes a dict and returns a JSON string, for errors too."""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from typing import Any

from . import schemas
from .core.store import BeverageError, Store, format_price, label, summarize
from .host import open_store

log = logging.getLogger(__name__)


class _Unclear(Exception):
    """Several entries match. ``args[0]`` holds them."""


def _shown(item: dict[str, Any]) -> dict[str, Any]:
    """An entry without empty fields, and with a plain price, so the model never has to convert cents."""
    out = {key: value for key, value in item.items() if value not in (None, "")}
    del out["created_at"], out["updated_at"]
    if "price_cents" in out:
        out["price"] = format_price(out.pop("price_cents"))
    else:
        del out["currency"]
    return out


def _stored(item: dict[str, Any], state: str, **more: Any) -> dict[str, Any]:
    return {"saved": True, "message": f"{label(item)}: {item['quantity']} {state}", "item": _shown(item), **more}


def _query(args: dict[str, Any]) -> str:
    return str(args.get("query") or "").strip()


def _which(store: Store, args: dict[str, Any], *, prefer_stock: bool = False) -> int:
    """The id of the one entry the model means. Never picks one of several."""
    if args.get("id") not in (None, ""):
        return args["id"]
    query = _query(args)
    if not query:
        raise BeverageError("required", field="id or query")
    matches = store.list(query=query, stock="all")
    if prefer_stock:
        matches = [item for item in matches if item["quantity"]] or matches
    if len(matches) > 1:
        raise _Unclear(matches)
    if not matches:
        raise BeverageError("no_match", query=query)
    return matches[0]["id"]


def _add(store: Store, args: dict[str, Any]) -> dict[str, Any]:
    result = store.add(args)
    item = result["item"]
    more: dict[str, Any] = {"new_entry": not result["existed"]}
    if result["kept"]:
        more["unchanged_details"] = result["kept"]
        more["next"] = ("The entry already had other values for unchanged_details, and they were kept. Tell the user. "
                        "Use beverage_update only if the new values are right for all these bottles.")
    similar = [] if result["existed"] else [
        _shown(other) for other in store.list(query=item["name"], stock="all")
        if other["name"].casefold() == item["name"].casefold() and other["id"] != item["id"]]
    if similar:
        more["same_name"] = similar
        more["next"] = "Saved as a new entry. Mention that there are other entries with this name."
    return _stored(item, "in stock", **more)


def _list(store: Store, args: dict[str, Any]) -> dict[str, Any]:
    query, type, stock = _query(args), args.get("type") or None, args.get("stock") or "in_stock"
    items = store.list(query=query, type=type, stock=stock)
    total = summarize(items)
    total["values"] = [{"currency": value["currency"], "value": format_price(value["cents"])}
                       for value in total["values"]]
    result = {**total, "items": [_shown(item) for item in items]}
    if not items and stock == "in_stock" and (empty := store.list(query=query, type=type, stock="empty")):
        result["next"] = f"None in stock. The user used to have {len(empty)} that match; see stock 'empty'."
    return result


def _update(store: Store, args: dict[str, Any]) -> dict[str, Any]:
    # Models like to send every field they know. Only "clear" empties one, so that "" cannot do it by accident.
    changes = {key: value for key, value in args.items()
               if key not in ("id", "query", "clear") and value not in (None, "")}
    changes.update(dict.fromkeys(args.get("clear") or []))
    return _stored(store.update(_which(store, args), changes), "in stock")


def _take(store: Store, args: dict[str, Any]) -> dict[str, Any]:
    quantity = 1 if args.get("quantity") in (None, "") else args["quantity"]
    return _stored(store.take(_which(store, args, prefer_stock=True), quantity), "left")


def _handler(run: Callable[[Store, dict[str, Any]], dict[str, Any]]) -> Callable[..., str]:
    def handle(args: dict[str, Any], **_: Any) -> str:
        try:
            result = run(open_store(), dict(args or {}))
        except _Unclear as unclear:
            result = {"saved": False, "matches": [_shown(item) for item in unclear.args[0]],
                      "next": "Nothing was changed. Ask the user which one they mean, then repeat this with its id."}
        except BeverageError as exc:
            result = {"error": str(exc), "code": exc.code}
        except Exception as exc:
            log.exception("beverage tool failed")
            result = {"error": f"The inventory failed: {type(exc).__name__}: {exc}", "code": "failed"}
        return json.dumps(result, ensure_ascii=False, default=str)

    return handle


TOOLS = tuple((schema, _handler(run)) for schema, run in (
    (schemas.ADD, _add), (schemas.LIST, _list), (schemas.UPDATE, _update), (schemas.TAKE, _take)))
