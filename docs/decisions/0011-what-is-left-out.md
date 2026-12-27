# 0011: What is left out

Date: 2026-12-27 · Status: Accepted

## Situation

An inventory of bottles can grow in many directions. Every extra field has to be filled in, and every extra page has to be
maintained.

## Decision

Version 1 answers three questions: what do I have, how many, and what is it worth. It does not include:

- a log or statistics of what was drunk
- photos and barcode scanning
- storage places, ratings, and reminders to drink something
- importing data from other programs
- a field for the colour of a wine. The agent writes it into the notes, and the search finds it there

## Consequences

- The database has one table, and the form fits on one screen of a phone.
- Taking out a bottle leaves no trace except the lower count and the time of the last change.
- Each of these can be added later without changing existing data.

## Rejected

- **Empty fields prepared for later.** They would have to be explained now, and would probably turn out wrong.
