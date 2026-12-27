# Decisions

One file per decision: the situation, what was decided, what follows from it, and what was rejected. Decisions are not
rewritten. If one changes, add a new file and set the old one's status to "Replaced by NNNN".

| | Decision |
|---|---|
| [0001](0001-plugin-for-the-webapp.md) | A plugin with a page in the Webapp, built like hermes-vouchers |
| [0002](0002-stable-plugin-interface.md) | Use Hermes' stable plugin interface and require Hermes 1.0.0 |
| [0010](0010-versions-and-releases.md) | Semantic versions, one tag per release, `main` always usable |

New files use this form:

```markdown
# NNNN: Title

Date: YYYY-MM-DD · Status: Accepted

## Situation
## Decision
## Consequences
## Rejected
```
