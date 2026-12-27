"""Everything this plugin needs from Hermes at run time. All other modules stay independent of it."""

from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

from .core.store import Store

PLUGIN = "beverages"


def today() -> date:
    """Today in the time zone set in Hermes, which matters on servers that run in UTC."""
    from hermes_cli.config import load_config

    zone = (load_config() or {}).get("timezone")
    try:
        return datetime.now(ZoneInfo(zone) if zone else None).date()
    except (KeyError, ValueError):  # unknown zone name: Hermes itself falls back to the server's time too
        return datetime.now().date()


def open_store() -> Store:
    """The store of the active profile. Resolved per call, because a gateway can serve several profiles."""
    from plugins.plugin_storage import plugin_data_dir

    return Store(plugin_data_dir(PLUGIN))
