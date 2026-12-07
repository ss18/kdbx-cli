import subprocess
from pathlib import Path

import pytest
from pykeepass import PyKeePass, create_database
from pykeepass.exceptions import CredentialsError

CHANGE_PASSWORD_CMD = ["uv", "run", "kdbx-cli", "change-password"]


def create_test_db(path: Path, password: str) -> None:
    create_database(str(path), password=password)
    kp = PyKeePass(str(path), password=password)
    kp.add_entry(kp.root_group, "Email", "user", "entry-secret")
    kp.save()


def test_change_password_reencrypts_database_with_new_password(tmp_path: Path) -> None:
    db = tmp_path / "database.kdbx"
    create_test_db(db, "old-password")

    result = subprocess.run(
        [
            *CHANGE_PASSWORD_CMD,
            "--db",
            str(db),
            "--password",
            "old-password",
            "--new-password",
            "new-password",
        ],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    kp = PyKeePass(str(db), password="new-password")
    assert kp.find_entries(title="Email", first=True).password == "entry-secret"
    with pytest.raises(CredentialsError):
        PyKeePass(str(db), password="old-password")


def test_change_password_handles_missing_change_timestamp(tmp_path: Path) -> None:
    db = tmp_path / "database.kdbx"
    create_test_db(db, "old-password")
    kp = PyKeePass(str(db), password="old-password")
    timestamp = kp._xpath("/KeePassFile/Meta/MasterKeyChanged", first=True)
    assert timestamp is not None
    timestamp.getparent().remove(timestamp)
    kp.save()

    result = subprocess.run(
        [
            *CHANGE_PASSWORD_CMD,
            "--db",
            str(db),
            "--password",
            "old-password",
            "--new-password",
            "new-password",
        ],
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0
    PyKeePass(str(db), password="new-password")


def test_change_password_rejects_wrong_current_password(tmp_path: Path) -> None:
    db = tmp_path / "database.kdbx"
    create_test_db(db, "old-password")

    result = subprocess.run(
        [
            *CHANGE_PASSWORD_CMD,
            "--db",
            str(db),
            "--password",
            "wrong-password",
            "--new-password",
            "new-password",
        ],
        capture_output=True,
        text=True,
    )

    assert result.returncode != 0
    assert f"wrong password for database: {db}" in result.stderr
    PyKeePass(str(db), password="old-password")


def test_change_password_rejects_mismatched_confirmation(tmp_path: Path) -> None:
    db = tmp_path / "database.kdbx"
    create_test_db(db, "old-password")

    result = subprocess.run(
        [*CHANGE_PASSWORD_CMD, "--db", str(db)],
        input="old-password\nfirst-new-password\nsecond-new-password\n",
        capture_output=True,
        text=True,
    )

    assert result.returncode != 0
    assert "new passwords do not match" in result.stderr
    PyKeePass(str(db), password="old-password")
