# 0001: A plugin with a page in the Webapp

Date: 2026-12-27 · Status: Accepted

## Situation

The bottles at home should be logged by telling the agent about them, and be visible at a glance on the phone.

Hermes has two web interfaces. The old dashboard (port 9119) is being removed. The Webapp, which the gateway serves on
port 9120, replaces it and uses the same plugin interface as Hermes Desktop.

[hermes-vouchers](https://github.com/Marlon154/hermes-vouchers) is a finished plugin of the same kind, and its page was
tested in a real Webapp.

## Decision

- Write a Hermes plugin called `beverages`, with its page in `desktop/plugin.js` for the Webapp.
- Take over the structure, conventions, checks and release script of hermes-vouchers, but none of its features.
- An older plugin called `drinks` may exist on the same server. This plugin has its own name and its own data, and does
  not read or change anything of the older one.

## Consequences

- Someone who knows one of the two plugins finds everything in the other.
- One page works on phone and computer, and in Hermes Desktop.
- The page has its own switch in Hermes, which is off after installation. The README has to say so clearly.
- With `drinks` still switched on, the agent has two tools for the same thing. The
  [operations guide](../operations.md) explains how to switch it off.

## Rejected

- **A tab in the old dashboard.** It would stop working when Hermes removes the dashboard.
- **A shared library for both plugins.** Hermes installs each plugin from its own repository. The common part is small,
  and a library would tie their releases together.
- **Continuing `drinks`.** Its code is not in a repository, and a new name makes it clear which one is in use.
