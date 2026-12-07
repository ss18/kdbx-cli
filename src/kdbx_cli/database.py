import getpass
import os
import sys
from typing import NoReturn

from pykeepass import PyKeePass
from pykeepass.exceptions import CredentialsError


def fail(message: str) -> NoReturn:
    print(f"Error: {message}", file=sys.stderr)
    sys.exit(1)


def open_database(path: str, password: str | None) -> PyKeePass:
    if not os.path.isfile(path):
        fail(f"database not found: {path}")

    password = password or getpass.getpass(f"Password for {path}: ")
    try:
        return PyKeePass(path, password=password)
    except CredentialsError:
        fail(f"wrong password for database: {path}")
