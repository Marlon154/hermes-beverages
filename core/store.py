"""The one SQLite store behind the agent tools, the API and the command line. All SQL and all validation is here."""

from __future__ import annotations

import json
import os
import re
import sqlite3
import unicodedata
from collections.abc import Iterator
from contextlib import closing, contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

TYPES = ("wine", "sparkling", "beer", "spirit", "liqueur", "non_alcoholic", "other")
STOCKS = ("in_stock", "empty", "all")
TEXT_LIMITS = {"name": 200, "producer": 200, "grape": 200, "notes": 4000}
FIELDS = ("name", "type", "quantity", "producer", "vintage", "grape", "volume_ml", "price", "currency", "notes")
IDENTITY = ("name", "producer", "vintage", "volume_ml")
DEFAULT_CURRENCY = "EUR"
MAX_QUANTITY = 99_999
VINTAGES = (1800, 2100)
MAX_VOLUME_ML = 100_000

MIGRATIONS: tuple[tuple[str, ...], ...] = (
    (
        # same_as: the lower-case form of what makes two bottles the same, see same_as() below.
        """CREATE TABLE items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL CHECK (length(name) > 0),
            type TEXT NOT NULL
                CHECK (type IN ('wine', 'sparkling', 'beer', 'spirit', 'liqueur', 'non_alcoholic', 'other')),
            quantity INTEGER NOT NULL CHECK (typeof(quantity) = 'integer' AND quantity BETWEEN 0 AND 99999),
            producer TEXT NOT NULL DEFAULT '',
            vintage INTEGER,
            grape TEXT NOT NULL DEFAULT '',
            volume_ml INTEGER CHECK (volume_ml > 0),
            price_cents INTEGER CHECK (price_cents >= 0),
            currency TEXT NOT NULL DEFAULT 'EUR' CHECK (length(currency) = 3),
            notes TEXT NOT NULL DEFAULT '',
            same_as TEXT NOT NULL UNIQUE,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )""",
    ),
)

# Every error has a stable code, which the page translates, and an English text for everyone else.
ERRORS = {
    "required": "{field} is required.",
    "unknown_field": "Unknown field: {field}.",
    "not_text": "{field} must be text.",
    "too_long": "{field} is longer than {max} characters.",
    "bad_type": "type must be one of: " + ", ".join(TYPES) + ".",
    "bad_stock": "stock must be one of: " + ", ".join(STOCKS) + ".",
    "bad_quantity": "The number of bottles must be a whole number from 0 to {max}.",
    "bad_change": "The number of bottles to take or add must be a whole number of at least 1.",
    "bad_vintage": "The vintage must be a year from {min} to {max}.",
    "bad_volume": "The size must be a whole number of millilitres, such as 750.",
    "bad_price": "This is not a valid price. Use a form like 9.50, without thousands separators or a currency.",
    "bad_currency": "The currency must be a three-letter code such as EUR.",
    "nothing_to_change": "Nothing to change.",
    "not_found": "There is no entry {id}.",
    "no_match": "No entry matches {query!r}.",
    "already_exists": "You already have this bottle: {name} (entry {id}).",
    "not_enough": "Only {left} left.",
    "none_left": "There are none left.",
}


class BeverageError(ValueError):
    """Input the user can fix. ``str()`` is the text to show, ``code`` and ``values`` are for translations."""

    def __init__(self, code: str, **values: Any) -> None:
        super().__init__(ERRORS[code].format(**values))
        self.code = code
        self.values = values


# --- Validation ----------------------------------------------------------------------------------


def _whole(value: Any) -> int | None:
    """A whole number from ``3``, ``3.0`` or ``"3"``, otherwise ``None``. Models and forms send all three."""
    if isinstance(value, bool):
        return None
    if isinstance(value, str) and re.fullmatch(r"\s*-?[0-9]{1,9}\s*", value):
        return int(value)
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    # SQLite cannot store every number that Python can.
    return value if isinstance(value, int) and abs(value) < 10**9 else None


def _text(field: str, value: Any) -> str:
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise BeverageError("not_text", field=field)
    # Phones can send "ü" as one or as two characters. NFC makes them equal.
    value = unicodedata.normalize("NFC", value).strip()
    if field != "notes":
        value = " ".join(value.split())
    if len(value) > TEXT_LIMITS[field]:
        raise BeverageError("too_long", field=field, max=TEXT_LIMITS[field])
    if field == "name" and not value:
        raise BeverageError("required", field=field)
    return value


def _quantity(value: Any) -> int:
    number = _whole(value)
    if number is None or not 0 <= number <= MAX_QUANTITY:
        raise BeverageError("bad_quantity", max=MAX_QUANTITY)
    return number


def parse_price(value: Any) -> int:
    """Cents from ``"9.50"``, ``"9,50"`` or a number. Ambiguous input such as ``1.234`` is refused."""
    match = re.fullmatch(r"([0-9]{1,7})(?:[.,]([0-9]{1,2}))?", str(value).strip())
    if match is None or isinstance(value, bool):
        raise BeverageError("bad_price")
    return int(match[1]) * 100 + int((match[2] or "").ljust(2, "0"))


def format_price(cents: int) -> str:
    return f"{cents // 100}.{cents % 100:02d}"


def clean(fields: dict[str, Any]) -> dict[str, Any]:
    """Validated column values for the given input fields. Unknown fields are an error, not ignored."""
    row: dict[str, Any] = {}
    for field, value in fields.items():
        empty = value in (None, "")
        if field in TEXT_LIMITS:
            row[field] = _text(field, value)
        elif field == "type":
            if empty:
                raise BeverageError("required", field=field)
            if value not in TYPES:
                raise BeverageError("bad_type")
            row[field] = value
        elif field == "quantity":
            row[field] = _quantity(value)
        elif field == "vintage":
            row[field] = None if empty else _whole(value)
            if not empty and (row[field] is None or not VINTAGES[0] <= row[field] <= VINTAGES[1]):
                raise BeverageError("bad_vintage", min=VINTAGES[0], max=VINTAGES[1])
        elif field == "volume_ml":
            row[field] = None if empty else _whole(value)
            if not empty and (row[field] is None or not 0 < row[field] <= MAX_VOLUME_ML):
                raise BeverageError("bad_volume")
        elif field == "price":
            row["price_cents"] = None if empty else parse_price(value)
        elif field == "currency":
            if not empty and not re.fullmatch(r"[A-Za-z]{3}", str(value)):
                raise BeverageError("bad_currency")
            row[field] = DEFAULT_CURRENCY if empty else value.upper()
        else:
            raise BeverageError("unknown_field", field=field)
    return row


def same_as(row: Any) -> str:
    """Equal for two bottles that are the same: name, producer, vintage and size, whatever the case.

    Computed here and stored, because SQLite only knows the lower case of A to Z.
    """
    name, producer, vintage, volume = (row[field] for field in IDENTITY)
    return json.dumps([name.casefold(), producer.casefold(), vintage, volume], ensure_ascii=False)


def timestamp() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def label(item: dict[str, Any]) -> str:
    """How to call an entry in a sentence, such as ``Riesling 2022 (Example Winery, 750 ml)``."""
    name = f"{item['name']} {item['vintage']}" if item["vintage"] else item["name"]
    more = ", ".join(part for part in (item["producer"], item["volume_ml"] and f"{item['volume_ml']} ml") if part)
    return f"{name} ({more})" if more else name


def summarize(items: list[dict[str, Any]]) -> dict[str, Any]:
    """Bottles in total and per type, and their value per currency. Currencies are never added up."""
    by_type: dict[str, int] = {}
    values: dict[str, dict[str, int]] = {}
    without_price = 0
    for item in items:
        if not (count := item["quantity"]):
            continue
        by_type[item["type"]] = by_type.get(item["type"], 0) + count
        if item["price_cents"] is None:
            without_price += count
            continue
        value = values.setdefault(item["currency"], {"cents": 0, "bottles": 0})
        value["cents"] += count * item["price_cents"]
        value["bottles"] += count
    return {
        "bottles": sum(by_type.values()),
        "by_type": {type: by_type[type] for type in TYPES if type in by_type},
        "values": [{"currency": currency, **values[currency]}
                   for currency in sorted(values, key=lambda currency: -values[currency]["bottles"])],
        "bottles_without_price": without_price,
    }


# --- Store ---------------------------------------------------------------------------------------


class Store:
    """Opens a connection per operation, so it is safe to share between threads and processes."""

    def __init__(self, data_dir: Path) -> None:
        self.data_dir = Path(data_dir)
        self.db_path = self.data_dir / "beverages.db"
        self.backups_dir = self.data_dir / "backups"
        self.data_dir.mkdir(parents=True, exist_ok=True)
        os.chmod(self.data_dir, 0o700)
        self._migrate()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10, isolation_level=None)
        conn.row_factory = sqlite3.Row
        return conn

    @contextmanager
    def _write(self) -> Iterator[sqlite3.Connection]:
        with closing(self.connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                yield conn
            except BaseException:
                conn.execute("ROLLBACK")
                raise
            conn.execute("COMMIT")

    def _migrate(self) -> None:
        with closing(self.connect()) as conn:
            if conn.execute("PRAGMA user_version").fetchone()[0] == len(MIGRATIONS):
                return
        os.chmod(self.db_path, 0o600)
        with self._write() as conn:
            # Read again under the write lock: another process may have migrated in between.
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            if version > len(MIGRATIONS):
                raise RuntimeError(
                    f"{self.db_path} has schema version {version}, newer than this plugin supports. Update the plugin.")
            for statements in MIGRATIONS[version:]:
                for statement in statements:
                    conn.execute(statement)
            conn.execute(f"PRAGMA user_version = {len(MIGRATIONS)}")

    @staticmethod
    def _public(row: sqlite3.Row) -> dict[str, Any]:
        item = dict(row)
        del item["same_as"]
        return item

    @staticmethod
    def _row(conn: sqlite3.Connection, item_id: Any) -> sqlite3.Row:
        number = _whole(item_id)
        row = conn.execute("SELECT * FROM items WHERE id = ?", (number,)).fetchone()
        if row is None:
            raise BeverageError("not_found", id=item_id if number is None else number)
        return row

    # --- Reading ---------------------------------------------------------------------------------

    def list(self, *, query: str = "", type: str | None = None, stock: str = "in_stock") -> list[dict[str, Any]]:
        """Entries by type and name. Every word of ``query`` must occur in some text field or the vintage."""
        if type and type not in TYPES:
            raise BeverageError("bad_type")
        if stock not in STOCKS:
            raise BeverageError("bad_stock")
        with closing(self.connect()) as conn:
            rows = conn.execute(
                "SELECT * FROM items WHERE (? IS NULL OR type = ?)"
                " AND (? = 'all' OR (quantity > 0) = (? = 'in_stock'))",
                (type or None, type or None, stock, stock)).fetchall()
        # SQLite's LIKE and ORDER BY only fold ASCII, so "MÜLLER" would miss "Müller".
        words = unicodedata.normalize("NFC", query).casefold().split()
        found = []
        for row in rows:
            haystack = " ".join(str(row[field] or "") for field in (
                "name", "producer", "vintage", "grape", "type", "notes")).casefold()
            if all(word in haystack for word in words):
                found.append(self._public(row))
        return sorted(found, key=lambda item: (
            TYPES.index(item["type"]), item["name"].casefold(), item["producer"].casefold(),
            item["vintage"] or 0, item["volume_ml"] or 0, item["id"]))

    def get(self, item_id: Any) -> dict[str, Any]:
        with closing(self.connect()) as conn:
            return self._public(self._row(conn, item_id))

    def summary(self) -> dict[str, Any]:
        """What the whole inventory adds up to, see :func:`summarize`."""
        return summarize(self.list())

    # --- Writing ---------------------------------------------------------------------------------

    def add(self, fields: dict[str, Any]) -> dict[str, Any]:
        """Add bottles, as a new entry or to the one of the same bottle.

        An entry that exists keeps its details, and only gets the ones it does not have yet. ``kept`` names the
        given details that differ from the stored ones, so that nobody believes they were saved.
        """
        fields = {field: value for field, value in fields.items() if value not in (None, "")}
        for required in ("name", "type"):
            if required not in fields:
                raise BeverageError("required", field=required)
        new = {"producer": "", "vintage": None, "grape": "", "volume_ml": None, "price_cents": None,
               "currency": DEFAULT_CURRENCY, "notes": "", "quantity": 1, **clean(fields)}
        now = timestamp()
        with self._write() as conn:
            known = conn.execute("SELECT * FROM items WHERE same_as = ?", (same_as(new),)).fetchone()
            if known is None:
                new.update(same_as=same_as(new), created_at=now, updated_at=now)
                item_id = conn.execute(
                    f"INSERT INTO items ({', '.join(new)}) VALUES ({', '.join('?' * len(new))})",
                    tuple(new.values())).lastrowid
            else:
                item_id = known["id"]
                missing = {field: new[field] for field in ("grape", "notes") if not known[field] and new[field]}
                if known["price_cents"] is None and new["price_cents"] is not None:
                    missing.update(price_cents=new["price_cents"], currency=new["currency"])
                missing["quantity"] = _quantity(known["quantity"] + new["quantity"])
                self._set(conn, item_id, missing, now)
            item = self._public(self._row(conn, item_id))
        given = {"price_cents" if field == "price" else field for field in fields} - {"quantity"}
        return {"item": item, "existed": known is not None, "kept": sorted(
            field.removesuffix("_cents") for field in given if field not in IDENTITY and new[field] != item[field])}

    @staticmethod
    def _set(conn: sqlite3.Connection, item_id: int, row: dict[str, Any], now: str) -> None:
        row = {**row, "updated_at": now}
        conn.execute(f"UPDATE items SET {', '.join(f'{column} = ?' for column in row)} WHERE id = ?",
                     (*row.values(), item_id))

    def update(self, item_id: Any, changes: dict[str, Any]) -> dict[str, Any]:
        """Change the given details. A ``quantity`` here is the new count, for someone who counted again."""
        row = clean(changes)
        if not row:
            raise BeverageError("nothing_to_change")
        with self._write() as conn:
            current = self._row(conn, item_id)
            row["same_as"] = same_as({**dict(current), **row})
            other = conn.execute(
                "SELECT * FROM items WHERE same_as = ? AND id <> ?", (row["same_as"], current["id"])).fetchone()
            if other is not None:
                raise BeverageError("already_exists", name=label(self._public(other)), id=other["id"])
            self._set(conn, current["id"], row, timestamp())
            return self._public(self._row(conn, current["id"]))

    def change_count(self, item_id: Any, by: Any) -> dict[str, Any]:
        """Add (positive) or take out (negative) bottles in one step, never below zero."""
        change = _whole(by)
        if not change:
            raise BeverageError("bad_change")
        with self._write() as conn:
            changed = conn.execute(
                "UPDATE items SET quantity = quantity + ?, updated_at = ?"
                " WHERE id = ? AND quantity + ? BETWEEN 0 AND ? RETURNING *",
                (change, timestamp(), _whole(item_id), change, MAX_QUANTITY)).fetchone()
            if changed is not None:
                return self._public(changed)
            left = self._row(conn, item_id)["quantity"]
        if change > 0:
            raise BeverageError("bad_quantity", max=MAX_QUANTITY)
        raise BeverageError("not_enough", left=left) if left else BeverageError("none_left")

    def take(self, item_id: Any, quantity: Any = 1) -> dict[str, Any]:
        """Take out bottles. Unlike :meth:`change_count`, a negative number is a mistake and adds nothing."""
        number = _whole(quantity)
        if number is None or number < 1:
            raise BeverageError("bad_change")
        return self.change_count(item_id, -number)

    def delete(self, item_id: Any) -> None:
        with self._write() as conn:
            conn.execute("DELETE FROM items WHERE id = ?", (self._row(conn, item_id)["id"],))
