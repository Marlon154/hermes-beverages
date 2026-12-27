# Architecture

## Overview

```
 Phone / browser                          Hermes gateway
┌───────────────────────────┐           ┌──────────────────────────────────────────────┐
│ Beverages page            │ ctx.rest  │ dashboard/plugin_api.py                      │
│ desktop/plugin.js         ├──────────►│   /api/plugins/beverages/…                   │
│                           │           │            │                                 │
│                           │  Chat     │ tools.py ──┤     ┌───────────────────────┐   │
│ Chat, WhatsApp, …         ├──────────►│ beverage_* ├────►│ core/                 │   │
│                           │           │            │     │  store.py   SQLite    │   │
│                           │  Failure  │ cli.py ────┘     │  backup.py  backups   │   │
│                           │◄──────────│ hermes beverages └───────────────────────┘   │
│                           │           │ backup (cron)                                │
└───────────────────────────┘           └──────────────────────────────────────────────┘
```

Three entry points, one core. The tools, the API and the command line contain no rules of their own: they translate
between their caller and `core/`, which validates everything.

| File | Task |
|---|---|
| `plugin.yaml` | Manifest |
| `__init__.py` | Registers tools, command and skill |
| `core/store.py` | All SQL, validation, migrations |
| `core/backup.py` | One checked copy per day |
| `host.py` | The only run-time access to Hermes for shared code: data directory and today's date |
| `schemas.py`, `tools.py` | Agent tools |
| `cli.py` | `hermes beverages backup` and `hermes beverages setup` |
| `dashboard/plugin_api.py` | HTTP API |
| `dashboard/manifest.json` | Tells Hermes where the API is |
| `desktop/plugin.js` | Page in the Webapp and Hermes Desktop |
| `skills/beverages/SKILL.md` | Instructions for the agent |
| `pyproject.toml` | Settings of the development tools only |

`core/` does not import Hermes, and Hermes does not know about `core/`. That is why the tests need no Hermes.

`plugin_api.py` is special: Hermes loads it alone, by its path. It therefore imports the plugin directory itself as a
package of its own, and drops modules of an older version first.

## Data model

One table, `items`, with one row per kind of bottle.

| Column | |
|---|---|
| `id` | Never reused, so an old chat message cannot point to a different bottle |
| `name`, `producer`, `grape`, `notes` | Text, empty if unknown |
| `type` | `wine`, `sparkling`, `beer`, `spirit`, `liqueur`, `non_alcoholic` or `other` |
| `quantity` | Whole number from 0 |
| `vintage`, `volume_ml` | Whole numbers, or `NULL` |
| `price_cents`, `currency` | Price of one bottle in hundredths, or `NULL`. Currency as three letters |
| `same_as` | Name, producer, vintage and size in one normalized text. `UNIQUE` |
| `created_at`, `updated_at` | UTC, ISO 8601 |

Rules that must hold:

- **No two rows are the same bottle.** The database itself refuses a second row with the same `same_as`.
- **The count changes by a number**, in one `UPDATE` inside a write transaction. It never goes below 0.
- **Money is whole cents.** Amounts are parsed from text. `1.234` is refused, because it could mean two things.
- **Different currencies are never added up.**

Every operation opens its own connection, so the gateway, the command line and a cron job can work at the same time.

`PRAGMA user_version` holds the schema version. To change the schema, append a tuple of statements to `MIGRATIONS` in
`core/store.py`. Never edit a released one.

## API

All paths are below `/api/plugins/beverages` and need a Hermes login.

| Request | Purpose |
|---|---|
| `GET /items?q=&type=&stock=` | `{"items": […]}`. `stock` is `in_stock` (default), `empty` or `all` |
| `GET /summary` | Bottles, bottles per type, value per currency, bottles without a price |
| `POST /items` | Add. Answers `{"item", "existed", "kept"}`. `kept` lists details that differ from the stored ones and were not changed |
| `GET /items/{id}` | One entry |
| `PATCH /items/{id}` | Change the given fields. An empty value clears an optional field |
| `POST /items/{id}/count` | `{"change": -1}`: change the count by this number |
| `DELETE /items/{id}` | Delete |

Fields to send: `name`, `type`, `quantity`, `producer`, `vintage`, `grape`, `volume_ml`, `price`, `currency`, `notes`.
`price` is a text such as `"9.50"`. Unknown fields are refused.

Errors have status 400, 404 or 500 and this form:

```json
{"detail": {"code": "not_enough", "message": "Only 2 left.", "values": {"left": 2}}}
```

`message` is an English text for the user. `code` never changes, so the page can translate it, and `values` holds what the
text needs. All codes are in `ERRORS` in `core/store.py`, plus `bad_request` for a request that is not valid JSON or has a
bad id, and `failed` for everything unexpected.

## Agent tools

| Tool | Purpose |
|---|---|
| `beverage_add` | Add bottles, or raise the count of an entry that is already there |
| `beverage_list` | Search and filter, with totals |
| `beverage_update` | Change details, or set the count after counting again |
| `beverage_take` | Take out one or more bottles |

`beverage_update` and `beverage_take` find the entry by `id` or by a search text. If several entries match, they change
nothing and return `matches`. Every tool returns JSON, also for errors: `{"error": "…", "code": "…"}`.

Hermes may not show these tools to the model directly. It then lists their names, and the model loads them when it needs
them. That is why the skill exists: its short description is always in the model's instructions.

## How the page stays up to date

- It asks the API again every 60 seconds, when you return to the window, and after every change.
- Plus and minus show the new count at once and send the change as a number, one after the other. A bottle that was taken
  out by chat in the meantime is therefore not put back.
- The connection and the profile are part of every cache key. When you change the profile, the page starts again and never
  shows the bottles of the other one.
