import os
import subprocess
from datetime import datetime, timedelta, timezone

import pytest
from pykeepass import PyKeePass, create_database

MERGE_CMD = ["uv", "run", "kdbx-cli", "merge"]


def create_test_db(path: str, password: str, entries: list[dict[str, str]]) -> None:
    create_database(path, password=password)
    kp = PyKeePass(path, password=password)
    for entry in entries:
        kp.add_entry(kp.root_group, **entry)
    kp.save()


def set_entry_mtime(path: str, password: str, title: str, mtime: datetime) -> None:
    kp = PyKeePass(path, password=password)
    kp.find_entries(title=title, first=True).mtime = mtime
    kp.save()


@pytest.mark.parametrize("db_count", [2, 3])
def test_merge_blackbox(db_count: int) -> None:
    dbs = [f"test_db{i}.kdbx" for i in range(1, db_count + 1)]
    merged = "test_merged.kdbx"
    password = "testpass"
    titles = [chr(ord("A") + i) for i in range(db_count)]

    for path, title in zip(dbs, titles):
        create_test_db(path, password, [{"title": title, "username": "user", "password": "pass"}])

    # Run the CLI utility as a blackbox, merging all of them at once
    args = list(MERGE_CMD)
    for path in dbs:
        args += ["--db", path, "--password", password]
    args += ["--output", merged, "--output-password", password]
    subprocess.run(args, check=True)

    # Check merged file contains every source's secret
    kp = PyKeePass(merged, password=password)
    merged_titles = set(e.title for e in kp.entries)
    assert merged_titles == set(titles)

    # Cleanup
    for f in dbs + [merged]:
        os.remove(f)


def test_merge_blackbox_conflict_keeps_newer() -> None:
    db1 = "test_db1.kdbx"
    db2 = "test_db2.kdbx"
    merged = "test_merged.kdbx"
    password = "testpass"
    shared_entry = {
        "title": "Shared",
        "username": "user",
        "url": "https://example.com",
    }

    # Same title/username/url in both source dbs — this is the same "key", just an
    # older and a newer copy of it, and only the newer one should survive the merge.
    create_test_db(db1, password, [{**shared_entry, "password": "old-pass"}])
    create_test_db(db2, password, [{**shared_entry, "password": "new-pass"}])
    set_entry_mtime(db1, password, "Shared", datetime.now(timezone.utc) - timedelta(days=1))
    set_entry_mtime(db2, password, "Shared", datetime.now(timezone.utc))

    # Run the CLI utility as a blackbox
    subprocess.run(
        [
            *MERGE_CMD,
            "--db",
            db1,
            "--password",
            password,
            "--db",
            db2,
            "--password",
            password,
            "--output",
            merged,
            "--output-password",
            password,
        ],
        check=True,
    )

    # The entry should be deduplicated, not duplicated, and keep the newer password
    kp = PyKeePass(merged, password=password)
    entries = [e for e in kp.entries if e.title == "Shared"]
    assert len(entries) == 1
    assert entries[0].password == "new-pass"

    # Cleanup
    for f in [db1, db2, merged]:
        os.remove(f)


def test_merge_fails_with_fewer_than_two_dbs() -> None:
    result = subprocess.run(
        [*MERGE_CMD, "--db", "only-one.kdbx", "--output", "out.kdbx"],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "at least 2 --db entries are required" in result.stderr
    assert not os.path.exists("out.kdbx")


def test_merge_fails_on_password_count_mismatch() -> None:
    result = subprocess.run(
        [
            *MERGE_CMD,
            "--db",
            "a.kdbx",
            "--db",
            "b.kdbx",
            "--password",
            "only-one-password",
            "--output",
            "out.kdbx",
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "--password must be given either once per --db" in result.stderr
    assert not os.path.exists("out.kdbx")


def test_merge_fails_on_missing_db() -> None:
    result = subprocess.run(
        [*MERGE_CMD, "--db", "nope1.kdbx", "--db", "nope2.kdbx", "--output", "out.kdbx"],
        input="pw\npw\npw\n",
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "database not found: nope1.kdbx" in result.stderr
    assert not os.path.exists("out.kdbx")


def test_merge_fails_on_wrong_password() -> None:
    db1 = "test_db1.kdbx"
    db2 = "test_db2.kdbx"
    create_test_db(db1, "rightpass", [{"title": "A", "username": "user", "password": "pass"}])
    create_test_db(db2, "rightpass", [{"title": "B", "username": "user", "password": "pass"}])

    result = subprocess.run(
        [
            *MERGE_CMD,
            "--db",
            db1,
            "--password",
            "wrongpass",
            "--db",
            db2,
            "--password",
            "rightpass",
            "--output",
            "out.kdbx",
            "--output-password",
            "pw",
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert f"wrong password for database: {db1}" in result.stderr
    assert not os.path.exists("out.kdbx")

    for f in [db1, db2]:
        os.remove(f)


def test_merge_fails_if_output_exists() -> None:
    db1 = "test_db1.kdbx"
    db2 = "test_db2.kdbx"
    output = "existing.kdbx"
    password = "testpass"
    create_test_db(db1, password, [{"title": "A", "username": "user", "password": "pass"}])
    create_test_db(db2, password, [{"title": "B", "username": "user", "password": "pass"}])
    create_test_db(output, password, [])

    result = subprocess.run(
        [
            *MERGE_CMD,
            "--db",
            db1,
            "--password",
            password,
            "--db",
            db2,
            "--password",
            password,
            "--output",
            output,
            "--output-password",
            password,
        ],
        capture_output=True,
        text=True,
    )
    assert result.returncode != 0
    assert "output file already exists" in result.stderr

    for f in [db1, db2, output]:
        os.remove(f)


if __name__ == "__main__":
    test_merge_blackbox(2)
    test_merge_blackbox(3)
    test_merge_blackbox_conflict_keeps_newer()
    test_merge_fails_with_fewer_than_two_dbs()
    test_merge_fails_on_password_count_mismatch()
    test_merge_fails_on_missing_db()
    test_merge_fails_on_wrong_password()
    test_merge_fails_if_output_exists()
    print("Blackbox merge tests passed.")
