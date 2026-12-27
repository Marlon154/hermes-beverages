# 0010: Versions and releases

Date: 2026-12-27 · Status: Accepted

## Situation

The version is in several files, each read by something else. Hermes shows the version from `plugin.yaml`, but it does not
use it to find updates: it compares the installed commit with the newest commit on the repository's default branch.

## Decision

**Numbers** follow [Semantic Versioning](https://semver.org), seen from the user:

| Raise | When |
|---|---|
| Major, 2.0.0 | An update needs action: Hermes must be newer, a tool or command is gone, or data is not carried over |
| Minor, 1.1.0 | Something new, or a database change that happens by itself |
| Patch, 1.0.1 | Only fixes |

**Branches.** `main` is the only branch on GitHub, and always usable. Every commit on it has passed lint and tests before
the push. A failed check on `main` comes before any other work.

**Releases.** `scripts/release.py` sets the version everywhere. A tag `vX.Y.Z` on `main` starts a GitHub workflow that runs
all checks, compares tag, files and changelog, and publishes the release.

**Changelog.** `CHANGELOG.md` is written by hand, for users.

## Consequences

- The version cannot differ between files, because a test and the release workflow compare them.
- Users can get commits between two releases. That is why `main` has to work at all times.
- The first release is 1.0.0. Version 0.1.0 only marks the state before it and is never published.

## Rejected

- **Version from the Git tag only.** Hermes reads `plugin.yaml` from the installed files.
- **Version and changelog generated from commit messages.** Commit messages are written for developers, not for users.
- **Short-lived branches with pull requests.** One person works on this project. Checks before the push find the same
  problems.
