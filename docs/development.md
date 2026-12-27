# Development

You need [uv](https://docs.astral.sh/uv/). The tests do not need Hermes.

```bash
uv run pytest
```

```bash
uv run ruff check .
```

GitHub runs both on every push to `main` and every pull request, with Python 3.11 and 3.14. It also checks the syntax of
`desktop/plugin.js`. The warning about a missing `requires-python` is expected, see
[decision 0012](decisions/0012-nothing-to-install.md).

With Hermes installed, also run its own checks. GitHub does not run them, because the Hermes package on PyPI is too old:

```bash
hermes plugins validate .
```

```bash
hermes plugins doctor . --ci
```

## What the tests cover

| File | Covers |
|---|---|
| `tests/test_store.py` | Validation, prices, same bottle, counts, two changes at once, search, totals, schema version |
| `tests/test_backup.py` | One copy per day, 14 copies, damaged databases |
| `tests/test_tools.py` | Agent tools, and that the manifest matches the code |
| `tests/test_cli.py` | The backup command and the cron job it creates |
| `tests/test_api.py` | HTTP API and its errors |
| `tests/test_release.py` | The version script, and that all files have the same version |
| `tests/test_frontend.py` | Both languages complete, every type, filter and error code known to the page |

The tests do not run the page. **Try changes to `desktop/` in a real Webapp.**

## Try it in Hermes

Use a separate Hermes home, so your own bottles stay out of it. Hermes installs from a Git repository, so commit first.

```bash
export HERMES_HOME=/tmp/hermes-test
```

```bash
hermes plugins install "file://$PWD" --enable
```

```bash
hermes webapp
```

Switch on Beverages under Hermes Market → Plugins. After a new commit, run `hermes plugins update beverages` and reload the
page. After changes to Python files, also run `hermes gateway restart`.

Check at least, in a narrow window, in light and dark mode:

1. Add a bottle, add it again, and edit it.
2. Tap plus and minus quickly. Take the last bottle, and find the entry with the filter **Empty**.
3. Search, filter by type, and delete an entry.
4. Add a bottle by chat, and wait for it to appear on the open page.

## Rules for `desktop/plugin.js`

- One plain JavaScript module without a build step. Only `@hermes/plugin-sdk`, `react` and `react/jsx-runtime` can be
  imported.
- Use colours from Hermes' CSS variables. Check dark mode: some variables, such as `--ui-bg-input`, do not change with the
  theme.
- Use own CSS classes with the prefix `bv-`. Hermes' stylesheet only contains the utility classes that Hermes itself uses.
  Its own rules for buttons and fields can be stronger than the ones here, so look at the result.
- Add every text to both `en` and `de`. A new error code in `core/store.py` needs a text here too.

## Decisions

If a change overturns or adds a decision, add a file to [`docs/decisions/`](decisions/README.md) in the same commit.

## Branches

`main` is the only branch and must always work: Hermes offers every new commit on it as an update. Run all checks before
every push, and wait for the checks on GitHub after it. Add a line under "Unreleased" in `CHANGELOG.md` for everything a
user would notice.

## Release

[Decision 0010](decisions/0010-versions-and-releases.md) says which number to raise.

1. Run all checks above and try the plugin in the Webapp.
2. Set the version. This changes every file that contains it, and gives the "Unreleased" section its number and date.

   ```bash
   uv run scripts/release.py set 1.1.0
   ```

3. Commit this as `Release 1.1.0`, push it to `main`, and wait for the checks.
4. Tag that commit and push the tag.

   ```bash
   git tag -a v1.1.0 -m "Release 1.1.0"
   ```

   ```bash
   git push origin v1.1.0
   ```

GitHub then runs the checks again, compares the tag with the version, and publishes a release with the text from the
changelog. If a check fails, nothing is published. Never move or reuse a published tag; release the next patch version
instead.
