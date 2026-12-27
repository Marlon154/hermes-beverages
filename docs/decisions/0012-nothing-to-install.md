# 0012: Nothing to install

Date: 2026-12-27 · Status: Accepted

## Situation

When a plugin has a `pyproject.toml` with a `[project]` table and a group of development tools, Hermes takes those tools
for something the plugin needs. It then asks whether to install them into its own Python environment. If nobody can answer,
as in a script, the plugin stays switched off.

## Decision

- The plugin only uses Python's standard library, and the parts of Hermes that are there anyway.
- `pyproject.toml` has no `[project]` table. It only holds the settings of the development tools.

## Consequences

- The installation asks nothing, and an update cannot break Hermes' environment.
- `pyproject.toml` has no version number. Everything else that has one is checked by `scripts/release.py`.
- `uv run` works because of the empty `[tool.uv.workspace]` table.

## Rejected

- **Keeping the `[project]` table and telling users to answer "yes".** Pytest and Ruff have no place on a server.
