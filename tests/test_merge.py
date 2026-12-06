from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import cast
from uuid import uuid4

from pykeepass import PyKeePass, create_database
from pykeepass.entry import Entry

from kdbx_cli.merge import (
    copy_entry_safe,
    copy_group_safe,
    find_entry_safe,
    find_or_create_group,
    is_newer,
)


def make_kp(path: Path) -> PyKeePass:
    create_database(str(path), password="pw")
    return PyKeePass(str(path), password="pw")


def test_find_or_create_group_creates_then_reuses(tmp_path: Path) -> None:
    kp = make_kp(tmp_path / "db.kdbx")

    created = find_or_create_group(kp, kp.root_group, "Work")
    assert created.name == "Work"
    assert created.parentgroup.uuid == kp.root_group.uuid

    reused = find_or_create_group(kp, kp.root_group, "Work")
    assert reused.uuid == created.uuid


def test_find_entry_safe_matches_by_uuid(tmp_path: Path) -> None:
    kp = make_kp(tmp_path / "db.kdbx")
    entry = kp.add_entry(kp.root_group, "Title", "user", "pass")
    kp.save()

    found = find_entry_safe(kp, kp.root_group, entry)

    assert found is not None
    assert found.uuid == entry.uuid


def test_find_entry_safe_falls_back_to_title_username_url(tmp_path: Path) -> None:
    merged_kp = make_kp(tmp_path / "merged.kdbx")
    existing = merged_kp.add_entry(
        merged_kp.root_group, "Shared", "user", "old-pass", url="https://example.com"
    )
    merged_kp.save()

    source_kp = make_kp(tmp_path / "source.kdbx")
    source_entry = source_kp.add_entry(
        source_kp.root_group, "Shared", "user", "new-pass", url="https://example.com"
    )
    source_kp.save()

    # source_entry has a different uuid than `existing`, so the uuid lookup must
    # miss and fall back to matching by title/username/url.
    found = find_entry_safe(merged_kp, merged_kp.root_group, source_entry)

    assert found is not None
    assert found.uuid == existing.uuid


def test_find_entry_safe_without_uuid_falls_back_directly(tmp_path: Path) -> None:
    kp = make_kp(tmp_path / "db.kdbx")
    existing = kp.add_entry(kp.root_group, "Title", "user", "pass")
    kp.save()

    # pykeepass always assigns entries a uuid; this covers the defensive path
    # for an entry object that doesn't have one.
    entry = cast(Entry, SimpleNamespace(uuid=None, title="Title", username="user", url=None))
    found = find_entry_safe(kp, kp.root_group, entry)

    assert found is not None
    assert found.uuid == existing.uuid


def test_is_newer_compares_mtime() -> None:
    older = datetime.now(timezone.utc) - timedelta(days=1)
    newer = datetime.now(timezone.utc)
    entry_a = cast(Entry, SimpleNamespace(mtime=newer))
    entry_b = cast(Entry, SimpleNamespace(mtime=older))

    assert is_newer(entry_a, entry_b) is True
    assert is_newer(entry_b, entry_a) is False


def test_is_newer_false_when_mtime_missing() -> None:
    entry_a = cast(Entry, SimpleNamespace(mtime=None))
    entry_b = cast(Entry, SimpleNamespace(mtime=datetime.now(timezone.utc)))

    assert is_newer(entry_a, entry_b) is False
    assert is_newer(entry_b, entry_a) is False


def test_copy_entry_safe_skips_older_duplicate(tmp_path: Path) -> None:
    merged_kp = make_kp(tmp_path / "merged.kdbx")
    existing = merged_kp.add_entry(merged_kp.root_group, "Shared", "user", "keep-me")
    existing.mtime = datetime.now(timezone.utc)
    merged_kp.save()

    source_kp = make_kp(tmp_path / "source.kdbx")
    source_entry = source_kp.add_entry(source_kp.root_group, "Shared", "user", "should-not-apply")
    source_entry.mtime = datetime.now(timezone.utc) - timedelta(days=1)
    source_kp.save()

    copy_entry_safe(merged_kp, source_entry, merged_kp.root_group)

    assert len(merged_kp.entries) == 1
    assert merged_kp.entries[0].password == "keep-me"


def test_copy_entry_safe_ignores_time_copy_failure(tmp_path: Path) -> None:
    merged_kp = make_kp(tmp_path / "merged.kdbx")

    # Not a real datetime, so assigning it to the new entry's ctime/mtime raises
    # inside pykeepass; that failure must be swallowed rather than propagate.
    source_entry = cast(
        Entry,
        SimpleNamespace(
            uuid=uuid4(),
            title="Title",
            username="user",
            password="pass",
            url=None,
            notes=None,
            ctime="not-a-datetime",
            mtime="not-a-datetime",
        ),
    )

    copy_entry_safe(merged_kp, source_entry, merged_kp.root_group)

    assert [e.title for e in merged_kp.entries] == ["Title"]


def test_copy_group_safe_merges_nested_subgroups(tmp_path: Path) -> None:
    merged_kp = make_kp(tmp_path / "merged.kdbx")

    source_kp = make_kp(tmp_path / "source.kdbx")
    subgroup = source_kp.add_group(source_kp.root_group, "Work")
    source_kp.add_entry(subgroup, "Ticket", "user", "pass")
    source_kp.save()

    copy_group_safe(merged_kp, source_kp.root_group, merged_kp.root_group)

    merged_subgroup = merged_kp.find_groups(name="Work", first=True)
    assert merged_subgroup is not None
    assert [e.title for e in merged_subgroup.entries] == ["Ticket1"]
