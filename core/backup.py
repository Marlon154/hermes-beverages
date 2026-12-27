"""Daily copies of the database."""

from __future__ import annotations

import os
import re
import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path

from .store import Store

KEEP = 14


def backup(store: Store, today: date) -> Path:
    """Write ``backups/<date>.db`` and keep the newest 14. A second copy on a day replaces the first."""
    store.backups_dir.mkdir(mode=0o700, exist_ok=True)
    target = store.backups_dir / f"{today.isoformat()}.db"
    partial = target.with_suffix(".partial")
    partial.unlink(missing_ok=True)  # from an interrupted run
    try:
        # Created here, because SQLite would make the file readable for everyone.
        os.close(os.open(partial, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600))
        with closing(store.connect()) as source, closing(sqlite3.connect(partial)) as copy:
            source.backup(copy)
            if copy.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise RuntimeError("the copied database is damaged")
        partial.replace(target)
    finally:
        partial.unlink(missing_ok=True)
    # By count, not age: if the job pauses for a month, the old backups must survive it.
    copies = sorted(path for path in store.backups_dir.iterdir() if re.fullmatch(r"\d{4}-\d\d-\d\d\.db", path.name))
    for old in copies[:-KEEP]:
        old.unlink()
    return target
