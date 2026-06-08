import argparse
import getpass
import os
import sys
from typing import NoReturn

from pykeepass import PyKeePass, create_database
from pykeepass.exceptions import CredentialsError

from kdbx_cli.merge import copy_group_safe


def build_parser() -> tuple[argparse.ArgumentParser, argparse.ArgumentParser]:
    parser = argparse.ArgumentParser(prog="kdbx-cli", description="Operate on KeePass databases")
    subparsers = parser.add_subparsers(dest="command", required=True)

    merge_parser = subparsers.add_parser(
        "merge", help="Merge two or more KeePass databases into one"
    )
    merge_parser.add_argument(
        "--db",
        dest="dbs",
        action="append",
        required=True,
        metavar="PATH",
        help="Path to a .kdbx database to merge; repeat for each database (at least 2 required)",
    )
    merge_parser.add_argument(
        "--password",
        dest="passwords",
        action="append",
        metavar="PASSWORD",
        help="Password for the corresponding --db, in order (prompted if omitted for that one)",
    )
    merge_parser.add_argument(
        "--output", required=True, metavar="PATH", help="Path for the merged output .kdbx database"
    )
    merge_parser.add_argument(
        "--output-password",
        metavar="PASSWORD",
        help="Password for the output database (prompted if omitted)",
    )

    return parser, merge_parser


def fail(message: str) -> NoReturn:
    print(f"Error: {message}", file=sys.stderr)
    sys.exit(1)


def validate_merge_args(merge_parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    if len(args.dbs) < 2:
        merge_parser.error("at least 2 --db entries are required to merge")

    if args.passwords and len(args.passwords) != len(args.dbs):
        merge_parser.error(
            "--password must be given either once per --db, in the same order, or not at all"
        )

    if os.path.exists(args.output):
        merge_parser.error(f"output file already exists, refusing to overwrite: {args.output}")


def open_database(path: str, password: str | None) -> PyKeePass:
    if not os.path.isfile(path):
        fail(f"database not found: {path}")

    password = password or getpass.getpass(f"Password for {path}: ")
    try:
        return PyKeePass(path, password=password)
    except CredentialsError:
        fail(f"wrong password for database: {path}")


def run_merge(args: argparse.Namespace) -> None:
    passwords = args.passwords or [None] * len(args.dbs)
    source_dbs = [open_database(path, password) for path, password in zip(args.dbs, passwords)]

    output_password = args.output_password or getpass.getpass(
        f"Password for output {args.output}: "
    )
    create_database(args.output, password=output_password)
    merged_kp = PyKeePass(args.output, password=output_password)

    for source_kp in source_dbs:
        copy_group_safe(merged_kp, source_kp.root_group, merged_kp.root_group)

    merged_kp.save()
    print("Merge completed successfully →", args.output)


def main() -> None:
    parser, merge_parser = build_parser()
    args = parser.parse_args()

    if args.command == "merge":  # pragma: no branch — only subcommand that exists so far
        validate_merge_args(merge_parser, args)
        run_merge(args)


if __name__ == "__main__":  # pragma: no cover
    main()
