# 0006: The agent saves at once

Date: 2026-12-27 · Status: Accepted

## Situation

Logging a bottle has to be quick, or nobody does it. A mistake costs little: it is visible on the page and easy to undo.
In hermes-vouchers the agent asks before saving, because a wrong code makes a voucher worthless.

## Decision

- `beverage_add`, `beverage_update` and `beverage_take` save at once. The answer contains what is stored now, such as
  "Riesling 2022: 2 left", and the agent passes it on.
- `beverage_take` and `beverage_update` accept an id or search words. If several entries match, the tool changes nothing and
  returns them, so that the agent has to ask. When taking bottles out, entries with count 0 do not count as a match.
- There is no tool to delete entries.
- Empty values in `beverage_update` are ignored. Emptying a field needs the separate parameter `clear`, because models
  often send every field they know.
- The rules are in the tool descriptions and, in more detail, in the skill. The model always sees the first and has to
  load the second.

## Consequences

- "I opened a Riesling" takes one tool call and one sentence.
- The user has to read the answer to notice a mistake.
- An agent that misunderstands something can change counts and details, but cannot make an entry disappear.

## Rejected

- **A preview before saving.** Two steps for every bottle.
- **Picking the most likely entry when several match.** The count of the wrong bottle would change unnoticed.
- **A delete tool with a confirmation.** The agent could confirm by itself. An entry with count 0 is out of the way.
