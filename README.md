# Beverages for Hermes Agent

[![Checks](https://github.com/Marlon154/hermes-beverages/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/Marlon154/hermes-beverages/actions/workflows/checks.yml)

A [Hermes Agent](https://github.com/NousResearch/hermes-agent) plugin for the bottles you have at home. Tell your agent
what you have, and see it on a page in the Hermes Webapp.

![The overview, the details of one bottle, and the overview in dark mode](docs/images/webapp.jpg)

- **By chat.** "I have 3 bottles of Riesling from Example Winery, 2022, 9.50 each." "I opened one of the Rieslings."
  "Which red wines do I have?"
- **On a page.** How many bottles you have, of which type, and what they are worth. Search, filter, plus and minus, add,
  edit and delete. Made for the phone, with dark mode.
- **One entry per kind of bottle.** If you add a bottle you already have, its count goes up.
- **Nothing gets lost.** An empty bottle leaves the overview, but you can still look it up or restock it.
- **Daily backups**, 14 of them. You only hear about them if one fails.
- The page is in English and German.

## Requirements

- Hermes Agent 1.0.0 or newer. Tested with 1.0.6.

The plugin needs no other packages.

## Install

1. Install the plugin.

   ```bash
   hermes plugins install Marlon154/hermes-beverages --enable
   ```

2. Restart Hermes, so that it loads the plugin's API.

   ```bash
   hermes gateway restart
   ```

3. **Switch on the page.** It has its own switch, and it is off at first: open the Webapp, go to
   **Hermes Market → Plugins → Installed** and switch on **Beverages**. It then appears in the sidebar.

   Your browser stores this choice, so **do this once in every browser and on every device**.

   The page's address is `https://<your Webapp>/#/beverages`. The `#` comes before the path.

4. Create the daily backup job.

   ```bash
   hermes beverages setup
   ```

   It runs at 04:10 and reports failures to Hermes' home channel. To choose another target or time:
   `hermes beverages setup --deliver whatsapp --time 03:30 --timezone Europe/Berlin`.

Hermes runs in Docker? See [Hermes in Docker](docs/operations.md#hermes-in-docker). You used a plugin or skill called
`drinks` before? See [Switching off `drinks`](docs/operations.md#switching-off-drinks).

Nothing works as expected? See [Troubleshooting](docs/operations.md#troubleshooting).

## Documentation

| | |
|---|---|
| [Using it](docs/usage.md) | Chat, page, what counts as the same bottle |
| [Running it](docs/operations.md) | Backups, restore, updates, Docker, privacy, troubleshooting |
| [Architecture](docs/architecture.md) | How the parts fit together, data model, API and tools |
| [Development](docs/development.md) | Tests, checks, releases |
| [Decisions](docs/decisions/README.md) | What was decided, why, and what was rejected |
| [Changelog](CHANGELOG.md) | What changed |
