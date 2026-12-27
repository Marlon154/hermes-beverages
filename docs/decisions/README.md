# Decisions

One file per decision: the situation, what was decided, what follows from it, and what was rejected. Decisions are not
rewritten. If one changes, add a new file and set the old one's status to "Replaced by NNNN".

| | Decision |
|---|---|
| [0001](0001-plugin-for-the-webapp.md) | A plugin with a page in the Webapp, built like hermes-vouchers |
| [0002](0002-stable-plugin-interface.md) | Use Hermes' stable plugin interface and require Hermes 1.0.0 |
| [0003](0003-data-model.md) | SQLite, one entry per kind of bottle with a count, money as cents |
| [0004](0004-same-bottle.md) | Name, producer, vintage and size decide whether two bottles are the same |
| [0005](0005-changing-the-count.md) | The count changes by a number, in one step, never below zero |
| [0006](0006-the-agent-saves-at-once.md) | The agent saves at once, asks when several entries match, and cannot delete |
| [0007](0007-errors-with-codes.md) | Errors carry a code, and the page translates it |
| [0008](0008-the-page.md) | Overview first, counts change at once, an emptied entry stays for a moment |
| [0009](0009-backups.md) | One checked copy per day, keep 14, report only failures |
| [0010](0010-versions-and-releases.md) | Semantic versions, one tag per release, `main` always usable |
| [0011](0011-what-is-left-out.md) | One table and three questions; everything else can come later |
| [0012](0012-nothing-to-install.md) | No Python packages, so Hermes has nothing to install |

New files use this form:

```markdown
# NNNN: Title

Date: YYYY-MM-DD · Status: Accepted

## Situation
## Decision
## Consequences
## Rejected
```
