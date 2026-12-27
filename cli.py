"""``hermes beverages``: the backup and the daily job for it."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

from .core import backup
from .host import open_store, today

SCRIPT = "beverages_backup.py"
# Runs through the hermes command, so an updated plugin needs no new script.
_SCRIPT_TEXT = '''"""Created by `hermes beverages setup`. Prints nothing unless the backup fails."""
import subprocess
import sys

sys.exit(subprocess.run([sys.executable, "-m", "hermes_cli.main", "beverages", "backup", "--quiet"]).returncode)
'''


def _hermes(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "-m", "hermes_cli.main", *args], capture_output=True, text=True)


def run_backup(quiet: bool) -> int:
    """Back up. The error code matters: with it, Hermes reports the job as failed instead of staying silent."""
    try:
        path = backup.backup(open_store(), today())
    except Exception as exc:
        print(f"The beverages backup failed: {exc}", file=sys.stderr)
        return 1
    if not quiet:
        print(f"Saved {path}")
    return 0


def run_setup(deliver: str, at: str, timezone: str | None) -> int:
    match = re.fullmatch(r"([01]?\d|2[0-3]):([0-5]\d)", at)
    if not match:
        print(f"{at!r} is not a time. Use HH:MM.", file=sys.stderr)
        return 2
    from hermes_constants import get_hermes_home

    scripts = Path(get_hermes_home()) / "scripts"
    scripts.mkdir(parents=True, exist_ok=True)
    (scripts / SCRIPT).write_text(_SCRIPT_TEXT, encoding="utf-8")
    listed = _hermes("cron", "list", "--all")
    if listed.returncode:
        print(listed.stderr or listed.stdout, file=sys.stderr)
        return listed.returncode
    if SCRIPT in listed.stdout:
        print("The backup job already exists. Change it with `hermes cron edit`; see `hermes cron list --all`.")
        return 0
    created = _hermes(
        "cron", "create", f"{int(match[2])} {int(match[1])} * * *", "--name", "Beverages backup",
        "--no-agent", "--script", SCRIPT, "--deliver", deliver, "--no-wrap-response",
        *(("--timezone", timezone) if timezone else ()))
    print(created.stdout, end="")
    print(created.stderr, end="", file=sys.stderr)
    return created.returncode


def build_parser(parser: argparse.ArgumentParser) -> None:
    commands = parser.add_subparsers(dest="beverages_command", required=True)
    save = commands.add_parser("backup", help="Write today's backup and keep the newest 14")
    save.add_argument("--quiet", action="store_true", help="Print nothing on success")
    setup = commands.add_parser("setup", help="Create the daily backup job")
    setup.add_argument("--deliver", default="origin", help="Where failures are reported, as in `hermes cron create`, "
                                                           "e.g. whatsapp (default: Hermes' home channel)")
    setup.add_argument("--time", default="04:10", help="HH:MM (default: 04:10)")
    setup.add_argument("--timezone", help="Time zone such as Europe/Berlin (default: the one set in Hermes)")


def handle(args: argparse.Namespace) -> int:
    if args.beverages_command == "setup":
        return run_setup(args.deliver, args.time, args.timezone)
    return run_backup(args.quiet)
