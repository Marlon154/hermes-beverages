"""What the model sees of each tool."""

from __future__ import annotations

from typing import Any

from .core.store import FIELDS, STOCKS, TYPES

_DETAILS = {
    "name": {"type": "string", "description": "What it is called, without producer and vintage, e.g. 'Riesling'."},
    "type": {"type": "string", "enum": list(TYPES), "description": "Red, white and rosé are all 'wine'."},
    "producer": {"type": "string", "description": "Winery, brewery, distillery or brand."},
    "vintage": {"type": "integer", "description": "Year, e.g. 2022."},
    "grape": {"type": "string"},
    "volume_ml": {"type": "integer", "description": "Size of one bottle in millilitres, e.g. 750."},
    "price": {"type": "string", "description": "Price of one bottle, e.g. '9.50'."},
    "currency": {"type": "string", "description": "Three letters. Default EUR."},
    "notes": {"type": "string", "description": "Everything else the user said, such as the colour of a wine."},
}

_QUERY = {
    "type": "string",
    "description": "Words that must all occur in name, producer, vintage, grape, type or notes, whatever the case. "
                   "Parts of words match, so use the singular: 'riesling 2022'.",
}

_WHICH = {
    "id": {"type": "integer", "description": "The entry's id, if you know it."},
    "query": {**_QUERY, "description": "Instead of the id. " + _QUERY["description"]
              + " If several entries match, nothing is changed and you get the matches to ask the user."},
}


def _tool(name: str, description: str, properties: dict[str, Any], required: tuple[str, ...] = ()) -> dict[str, Any]:
    return {
        "name": name,
        "description": description,
        "parameters": {"type": "object", "properties": properties, "required": list(required)},
    }


ADD = _tool(
    "beverage_add",
    "Save bottles the user has at home or bought: wine, beer, spirits and every other drink in bottles. Saves at once; "
    "do not ask for confirmation. The same bottle (name, producer, vintage, size) gets a higher count instead of a "
    "second entry. Pass only what the user said; never guess details such as vintage, producer, size or price.",
    {**_DETAILS, "quantity": {"type": "integer", "minimum": 0, "description": "How many bottles to add. Default 1."}},
    ("name", "type"),
)

LIST = _tool(
    "beverage_list",
    "Show or search the bottles the user has at home, with their number and total value. Use it for every question "
    "about their drinks. There is no filter for colour: for red wines, list type 'wine' and judge by grape, name and "
    "notes.",
    {
        "query": _QUERY,
        "type": {"type": "string", "enum": list(TYPES)},
        "stock": {"type": "string", "enum": list(STOCKS),
                  "description": "Default 'in_stock'. 'empty' shows bottles the user used to have."},
    },
)

UPDATE = _tool(
    "beverage_update",
    "Correct or complete the details of an entry. Pass only the fields to change. When the user drank, opened or gave "
    "away bottles, use beverage_take instead; when they bought more, use beverage_add.",
    {
        **_WHICH,
        **_DETAILS,
        "quantity": {"type": "integer", "minimum": 0,
                     "description": "The exact number of bottles. Only when the user counted them again."},
        "clear": {"type": "array", "items": {"type": "string", "enum": [
            field for field in FIELDS if field not in ("name", "type", "quantity")]},
            "description": "Fields to empty, because their value was wrong."},
    },
)

TAKE = _tool(
    "beverage_take",
    "Take bottles out of the inventory because the user opened, drank or gave them away. Saves at once and returns how "
    "many are left.",
    {**_WHICH, "quantity": {"type": "integer", "minimum": 1, "description": "How many bottles. Default 1."}},
)
