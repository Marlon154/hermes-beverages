# 0008: The page

Date: 2026-12-27 · Status: Accepted

## Situation

The page is used on a phone, often standing in front of the shelf, and it is not the only place where counts change: the
agent changes them too.

## Decision

- **The overview comes first**, then the list, grouped by type. Each row has its own plus and minus.
- **Counts change at once on the screen.** The changes are sent as differences, one after the other.
- **An entry that reaches 0 stays for 5 seconds** after the last tap. If it left at once, the next tap would hit the entry
  that moved up, and a mistake could not be undone with plus.
- **A form only sends what was changed.** If the agent takes out a bottle while the form is open, saving does not put it
  back.
- **The filter for empty entries is a choice of three**: in stock, empty, both.
- **The page asks again every 60 seconds**, when the window gets the focus, and after every change.
- **The page returns to itself after a reload.** Hermes only knows the address `/#/beverages` once the plugin is loaded.
  Until then, it takes the word for a chat, does not find it, and goes to its home page. The plugin notices that the
  browser was opened at its address and goes back there.
- **After a change of the connection or profile, the page starts again.** Search, forms and numbers belong to one profile.

## Consequences

- Without a connection, a tap shows the new count for a moment, then the old one again and an error.
- A bottle logged by chat can take up to a minute to appear.

## Rejected

- **Swiping to change the count or delete.** Nobody finds it without being told, and it is easy to do by accident.
- **Live updates from the server.** Plugins have no simple way to do that in all supported Hermes versions, and a minute is
  soon enough.
- **An offline copy**, as in the vouchers plugin. Nobody needs the list of bottles without a connection at a checkout.
