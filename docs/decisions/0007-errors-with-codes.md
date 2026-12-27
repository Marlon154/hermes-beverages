# 0007: Errors with codes

Date: 2026-12-27 · Status: Accepted

## Situation

The page is in German and English. In hermes-vouchers, messages from the server are always in English. The server cannot
know the language of the page, because Hermes does not send it with the request.

## Decision

- Every error the user can cause has a stable code and an English text in `core/store.py`, such as `not_enough` and "Only
  2 left."
- The API returns `{"detail": {"code": "not_enough", "message": "Only 2 left.", "values": {"left": 2}}}`.
- The page translates the code with the values. If it does not know the code, it shows the message.
- Invalid requests and unexpected errors have the same form, with the codes `bad_request` and `failed`.
- The agent tools return the English text and the code. The agent answers in the user's language anyway.
- The output of `hermes beverages` is only in English.

## Consequences

- A test compares the codes with the texts on the page, so none can be missing.
- Codes are part of the API and must not be renamed.

## Rejected

- **Translating on the server.** The page would have to send its language with every request.
- **Checking the input only on the page.** The agent would bypass the checks.
