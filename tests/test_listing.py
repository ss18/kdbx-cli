import subprocess
from pathlib import Path

from pykeepass import PyKeePass, create_database

LIST_CMD = ["uv", "run", "kdbx-cli", "list"]


def create_test_db(path: Path, password: str, entries: list[dict[str, str]]) -> None:
    create_database(str(path), password=password)
    kp = PyKeePass(str(path), password=password)
    for entry in entries:
        kp.add_entry(kp.root_group, **entry)
    kp.save()


def test_list_hides_passwords_by_default(tmp_path: Path) -> None:
    db = tmp_path / "list.kdbx"
    password = "testpass"
    create_test_db(db, password, [{"title": "A", "username": "user", "password": "secret"}])

    result = subprocess.run(
        [*LIST_CMD, "--db", str(db), "--password", password],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    assert "A" in result.stdout
    assert "secret" not in result.stdout
    assert "Password: <hidden>" in result.stdout


def test_list_show_passwords(tmp_path: Path) -> None:
    db = tmp_path / "list.kdbx"
    password = "testpass"
    create_test_db(db, password, [{"title": "A", "username": "user", "password": "secret"}])

    result = subprocess.run(
        [*LIST_CMD, "--db", str(db), "--password", password, "--show-passwords"],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    assert "secret" in result.stdout


def test_list_displays_nested_groups_as_tree(tmp_path: Path) -> None:
    db = tmp_path / "list_tree.kdbx"
    password = "testpass"
    create_test_db(db, password, [])
    kp = PyKeePass(str(db), password=password)
    work = kp.add_group(kp.root_group, "Work")
    kp.add_entry(work, "Email", "user", "secret")
    kp.add_group(work, "Engineering")
    kp.save()

    result = subprocess.run(
        [*LIST_CMD, "--db", str(db), "--password", password],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    assert "└── Work/" in result.stdout
    assert "    ├── Email" in result.stdout
    assert "    └── Engineering/" in result.stdout
