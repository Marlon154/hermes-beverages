---
name: beverages
description: "Log and look up the user's bottles: wine, beer, spirits."
version: 0.1.0
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [Beverages, Wine, Beer, Spirits, Inventory]
---

# Beverages

The user keeps an inventory of the bottles they have at home. Use the `beverage_*` tools for every message about it. They
share one store with the Beverages page in the Webapp.

If these tools are not in your tool list, Hermes loads them on demand: get them with `tool_describe`, then use `tool_call`.

## Which tool

| The user says | Do this |
|---|---|
| "I have 3 bottles of Riesling from Example Winery, 2022, 9.50 each" | `beverage_add` |
| "I bought two more of the Merlot" | `beverage_list` with `stock: all`, then `beverage_add` with the entry's exact name, producer, vintage and size |
| "I opened one of the Rieslings", "We drank the last Pils" | `beverage_take` with `query` |
| "Which red wines do I have?", "What is my wine worth?" | `beverage_list` |
| "The Merlot is from 2021, not 2020", "I counted again, there are 5" | `beverage_update` |

## Rules

- Save at once. Do not ask for confirmation, and do not show a preview.
- After saving, say in one sentence what is stored now, in the user's language, for example "Riesling 2022: 2 left".
- If a tool returns `matches`, nothing was changed. Ask the user which one they mean, and call it again with the `id`.
- Do not invent details. If the user gave no vintage, price, producer, grape or size, leave the field out. Do not ask for
  them either, unless the user wants a complete entry.
- Choose `type` yourself if it is clear: Riesling is `wine`, Pils is `beer`. Otherwise use `other`.
- Put details without a field of their own into `notes`, such as "red" or "gift from Anna".
- The price is for one bottle. If the user names a total, divide it only if it comes out even, and say so.
- For red or white wines, list `type: wine` and judge by grape, name and notes. If you cannot tell for a bottle, say so.
- Never add up amounts in different currencies.
- You cannot delete entries. The user can, on the Beverages page. An entry with 0 bottles is kept on purpose.
- Never read or change the database, its files or its backups yourself, not even to fix something.
- Do not remember bottles in your own memory. The inventory changes on the page too.
