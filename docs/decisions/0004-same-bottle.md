# 0004: When two bottles are the same

Date: 2026-12-27 · Status: Accepted

## Situation

Adding a bottle that is already there should raise its count. For this, the plugin has to decide which bottles are the
same, also when page and chat add one at the same moment.

## Decision

- Two bottles are the same if name, producer, vintage and size match. Upper and lower case and extra spaces do not matter.
  An empty field only matches an empty field.
- These four fields are stored a second time in lower case, in the column `same_as`, which must be unique.
- Adding to an existing entry keeps its details. Details it does not have yet are filled in. If a given detail differs from
  the stored one, such as a new price, the answer names it, so the agent or the page can say so.
- Changing an entry so that it would equal another one is refused.

## Consequences

- The database itself guarantees that no bottle is there twice.
- "Riesling" without a vintage and "Riesling 2022" are two entries. The tool names entries with the same name when it
  creates a new one, so that a missing detail is noticed.
- Type and grape do not count. Adding a known bottle with another type raises the count and keeps the type.

## Rejected

- **Similar names, such as with typing errors.** Guessing wrong would mix two different bottles.
- **Overwriting details when adding.** A price that the agent misunderstood would replace the right one unnoticed.
- **Merging two entries when a change makes them equal.** One of them would disappear, and only the user may delete.
- **SQLite's own comparison without case.** It only knows the letters A to Z, so "MÜLLER" would not match "Müller".
