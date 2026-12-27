import shutil
from datetime import date, timedelta

import pytest
from support import TODAY, backup, store_module


def test_a_backup_can_be_restored(store, tmp_path):
    store.add({"name": "A", "type": "wine", "quantity": 3})
    copy = backup.backup(store, TODAY)
    assert copy == store.backups_dir / "2026-06-01.db"
    assert copy.stat().st_mode & 0o777 == 0o600 and store.backups_dir.stat().st_mode & 0o777 == 0o700
    store.delete(1)
    (tmp_path / "restored").mkdir()
    shutil.copy(copy, tmp_path / "restored" / "beverages.db")
    assert store_module.Store(tmp_path / "restored").get(1)["quantity"] == 3


def test_the_newest_fourteen_are_kept(store):
    (store.backups_dir).mkdir()
    (store.backups_dir / "mine.db").write_text("not from this plugin")
    for offset in range(20):
        backup.backup(store, TODAY + timedelta(days=offset))
    names = sorted(path.name for path in store.backups_dir.iterdir())
    assert names[-1] == "mine.db" and len(names) == 15
    assert names[0] == "2026-06-07.db" and names[13] == "2026-06-20.db"


def test_a_second_backup_on_a_day_replaces_the_first(store, tmp_path):
    backup.backup(store, TODAY)
    (store.backups_dir / "2026-06-01.partial").write_text("from an interrupted run")
    store.add({"name": "A", "type": "wine"})
    copy = backup.backup(store, TODAY)
    assert [path.name for path in store.backups_dir.iterdir()] == ["2026-06-01.db"]
    (tmp_path / "restored").mkdir()
    shutil.copy(copy, tmp_path / "restored" / "beverages.db")
    assert len(store_module.Store(tmp_path / "restored").list()) == 1


def test_a_damaged_database_does_not_replace_good_backups(store):
    for number in range(300):
        store.add({"name": f"A{number}", "type": "wine", "notes": "x" * 200})
    for offset in range(14):
        good = backup.backup(store, TODAY + timedelta(days=offset))
    before = good.read_bytes()
    data = bytearray(store.db_path.read_bytes())
    data[8192:40960] = b"\xff" * (40960 - 8192)
    store.db_path.write_bytes(data)
    with pytest.raises(Exception, match=r"damaged|malformed"):
        backup.backup(store, date(2026, 6, 14))
    assert good.read_bytes() == before and len(list(store.backups_dir.iterdir())) == 14
