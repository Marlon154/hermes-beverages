# Using it

## What is stored

There is one entry per kind of bottle, with a count.

| Field | |
|---|---|
| Name | Required, such as "Riesling" |
| Type | Required: wine, sparkling wine, beer, spirits, liqueur, alcohol-free or other |
| Number of bottles | 0 or more. 1 if you say nothing |
| Producer, vintage, grape, size, notes | Optional |
| Price | Optional, for one bottle, with a currency. The currency is EUR if you say nothing |

There is no field for the colour. Say "red" and the agent writes it into the notes, where the search finds it.

## By chat

| You say | What happens |
|---|---|
| "I have 3 bottles of Riesling from Example Winery, 2022, 9.50 each" | A new entry with 3 bottles |
| "I bought two more of the Riesling" | Its count goes up by 2 |
| "I opened one of the Rieslings" | Its count goes down by 1 |
| "Which red wines do I have?" | A list, without changing anything |
| "The Merlot is from 2021" | The entry is corrected |

- The agent saves at once, without asking, and then says what is stored now, such as "Riesling 2022: 2 left".
- If several entries match, it changes nothing and asks which one you mean.
- It does not guess. If you gave no vintage or price, the field stays empty.
- It cannot delete anything. You can do that on the page.

Bottles logged by chat appear on the page within a minute.

## On the page

At the top are the number of bottles, the bottles per type, and the total value. Bottles without a price are not in the
total; the page says how many there are. Different currencies are listed separately and never added up.

- **Plus and minus** change the count at once. An entry that reaches 0 stays for a few seconds, so you can undo it with
  plus. Then it leaves the list.
- **Search** looks in name, producer, vintage, grape, type and notes. With several words, all of them must match. The type
  is searched by its English name.
- **The two filters** below it choose the type and the stock. **Empty** shows the entries with 0 bottles, where you can
  look them up or restock them with plus.
- **Tap an entry** to see everything about it, to edit it or to delete it.

Deleting is final and asks first. If you only drank the last bottle, use minus instead: the entry stays, with its price
and notes. A deleted entry is still in the backups of the last days.

## When is it the same bottle?

Two bottles are the same if **name, producer, vintage and size** match. Upper and lower case do not matter. Adding the
same bottle again raises its count instead of creating a second entry.

- "Riesling 2022" and "Riesling 2023" are two entries.
- "Riesling" without a vintage and "Riesling 2022" are two entries as well, because the plugin does not guess. The agent
  tells you when there are other entries with the same name.
- If you add a bottle again with another price, the first price stays, and you are told. To change it, edit the entry.
- You cannot edit an entry so that it becomes the same as another one. Raise the count of the other one and delete this
  one.
