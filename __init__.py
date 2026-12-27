"""An inventory of the bottles at home for Hermes Agent."""

from __future__ import annotations

from pathlib import Path

SKILL = "Log and look up the user's bottles: wine, beer, spirits."


def register(ctx) -> None:
    from . import cli, tools

    for schema, handler in tools.TOOLS:
        ctx.register_tool(name=schema["name"], toolset="beverages", schema=schema, handler=handler,
                          description=schema["description"], emoji="🍷")
    ctx.register_cli_command("beverages", "Beverage backups", cli.build_parser, cli.handle)
    # Hermes shows the model this description, not the one in the file.
    ctx.register_skill("beverages", Path(__file__).parent / "skills" / "beverages" / "SKILL.md", SKILL)
