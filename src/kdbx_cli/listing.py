import argparse

from pykeepass import PyKeePass
from pykeepass.group import Group

from kdbx_cli.database import open_database


def safe_output(value: object) -> str:
    text = "" if value is None else str(value)
    return text.replace("\t", " ").replace("\r", " ").replace("\n", " ")


def list_entries(kp: PyKeePass, database_path: str, show_passwords: bool) -> None:
    print(safe_output(database_path))
    print_group_tree(kp.root_group, show_passwords)


def print_group_tree(group: Group, show_passwords: bool, prefix: str = "") -> None:
    children_count = len(group.entries) + len(group.subgroups)

    for index, entry in enumerate(group.entries):
        is_last = index == children_count - 1
        branch = "└── " if is_last else "├── "
        print(f"{prefix}{branch}{safe_output(entry.title) or '(untitled)'}")
        detail_prefix = prefix + ("    " if is_last else "│   ")
        details = [
            ("Username", entry.username),
            ("Password", entry.password if show_passwords else "<hidden>"),
            ("URL", entry.url),
        ]
        for label, value in details:
            if value:
                print(f"{detail_prefix}{label}: {safe_output(value)}")

    for index, subgroup in enumerate(group.subgroups):
        is_last = len(group.entries) + index == children_count - 1
        branch = "└── " if is_last else "├── "
        print(f"{prefix}{branch}{safe_output(subgroup.name) or '(unnamed group)'}/")
        child_prefix = prefix + ("    " if is_last else "│   ")
        print_group_tree(subgroup, show_passwords, child_prefix)


def run_list(args: argparse.Namespace) -> None:
    kp = open_database(args.db, args.password)
    list_entries(kp, args.db, args.show_passwords)
