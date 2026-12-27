# 0003: Data model

Date: 2026-12-27 · Status: Accepted

## Situation

Agent tools, page and command line use the same data. Hermes may run several of them at the same time, in different
processes.

## Decision

- One SQLite database in Hermes' directory for plugin data. Only `core/store.py` contains SQL and validation.
- One connection per operation, and every write in an immediate transaction.
- One entry per kind of bottle, with a count. Single bottles have no identity of their own.
- Entries with count 0 stay in the database and are left out of the overview.
- Prices are whole cents per bottle, with a currency. Prices with more than two decimals are refused.
- Colour has no field of its own. If the user mentions it, it goes into the notes, where the search finds it.
- The schema version is in `PRAGMA user_version`. A newer schema than the plugin knows is an error.
- Ids of deleted entries are not used again.

## Consequences

- 3 × 9.50 is exactly 28.50, and amounts in different currencies cannot be added by accident.
- An entry has one price. Bottles bought at different prices share it.
- "Which red wines do I have?" is answered by the agent from grape, name and notes.
- An old chat message cannot point to a different bottle.
- Going back to an older plugin version may need a restored backup.
- Hermes' helper for plugin databases is not used, because it is written for one shared connection.

## Rejected

- **One row per bottle.** Exact prices per purchase, but every question about "how many" needs grouping, and nobody can
  tell which of three equal bottles was opened.
- **Decimal numbers for prices.** They cannot hold most amounts exactly.
- **Deleting entries that reach 0.** Restocking would mean typing everything again.
