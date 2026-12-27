import argparse
import subprocess
import sys
import types

import pytest
from support import TODAY, cli


@pytest.fixture
def command(store, monkeypatch):
    monkeypatch.setattr(cli, "open_store", lambda: store)
    monkeypatch.setattr(cli, "today", lambda: TODAY)
    parser = argparse.ArgumentParser()
    cli.build_parser(parser)
    return lambda *args: cli.handle(parser.parse_args(args))


def test_backup(command, store, capsys):
    path = store.backups_dir / "2026-06-01.db"
    assert command("backup", "--quiet") == 0 and path.is_file()
    assert capsys.readouterr() == ("", "")
    assert command("backup") == 0
    assert capsys.readouterr().out == f"Saved {path}\n"


def test_a_failed_backup_is_reported(command, capsys, monkeypatch):
    def fail(*_):
        raise OSError("disk full")

    monkeypatch.setattr(cli.backup, "backup", fail)
    assert command("backup", "--quiet") == 1
    assert capsys.readouterr() == ("", "The beverages backup failed: disk full\n")


@pytest.fixture
def hermes(tmp_path, monkeypatch):
    """A Hermes that only remembers which commands it got."""
    calls, listed = [], []

    def run(*args):
        calls.append(args)
        return subprocess.CompletedProcess(args, 0, "\n".join(listed) if args[1] == "list" else "created\n", "")

    monkeypatch.setattr(cli, "_hermes", run)
    monkeypatch.setitem(sys.modules, "hermes_constants", types.SimpleNamespace(get_hermes_home=lambda: tmp_path))
    return types.SimpleNamespace(calls=calls, listed=listed, home=tmp_path)


def test_setup_creates_one_job_without_a_language_model(command, hermes, capsys):
    assert command("setup") == 0
    script = hermes.home / "scripts" / cli.SCRIPT
    compile(script.read_text(), cli.SCRIPT, "exec")
    created = hermes.calls[-1]
    assert created[:3] == ("cron", "create", "10 4 * * *") and "--no-agent" in created and "--timezone" not in created
    assert created[created.index("--script") + 1] == cli.SCRIPT and created[created.index("--deliver") + 1] == "origin"
    hermes.listed.append(f"Script: {cli.SCRIPT}")
    assert command("setup", "--time", "5:00") == 0
    assert "already exists" in capsys.readouterr().out and hermes.calls[-1][1] == "list"


def test_setup_options(command, hermes, capsys):
    assert command("setup", "--time", "23:05", "--deliver", "whatsapp", "--timezone", "Europe/Berlin") == 0
    assert hermes.calls[-1][2] == "5 23 * * *"
    assert hermes.calls[-1][-2:] == ("--timezone", "Europe/Berlin") and "whatsapp" in hermes.calls[-1]
    assert command("setup", "--time", "25:00") == 2 and "not a time" in capsys.readouterr().err
