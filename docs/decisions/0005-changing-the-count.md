# 0005: Changing the count

Date: 2026-12-27 · Status: Accepted

## Situation

The page shows a count that may be out of date: someone can take a bottle by chat while the page is open. If the page sent
the new count, it would undo that change.

## Decision

- Taking out and adding send a difference, such as −1. One SQL statement applies it, and only if the result is not
  below zero.
- Taking out more bottles than there are is refused, with the number that is left.
- The edit form and `beverage_update` can also set the count to an exact number. This is for someone who counted again.
  The page sends the count only if the user changed it in the form.

## Consequences

- Two changes at the same time both count, whichever comes first.
- "I drank five" with three left changes nothing, and the agent asks.

## Rejected

- **Taking what is there and stopping at zero.** It hides that the inventory was wrong.
- **A version number per entry that refuses outdated changes.** The user would have to repeat a tap that was clear.
