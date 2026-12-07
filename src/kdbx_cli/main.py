import argparse
import os

from kdbx_cli.change_password import run_change_password
from kdbx_cli.listing import run_list
from kdbx_cli.merge import run_merge


def build_parser() -> tuple[argparse.ArgumentParser, argparse.ArgumentParser]:
    parser = argparse.ArgumentParser(prog="kdbx-cli", description="Operate on KeePass databases")
    subparsers = parser.add_subparsers(dest="command", required=True)

    list_parser = subparsers.add_parser("list", help="List entries in a KeePass database")
    list_parser.add_argument("--db", required=True, metavar="PATH", help="Path to a .kdbx database")
    list_parser.add_argument(
        "--password",
        metavar="PASSWORD",
        help="Password for the database (prompted if omitted)",
    )
    list_parser.add_argument(
        "--show-passwords",
        "--show-password",
        "--show-secrets",
        dest="show_passwords",
        action="store_true",
        help="Include entry passwords in the output (hidden by default)",
    )

    change_password_parser = subparsers.add_parser(
        "change-password", help="Change a KeePass database's master password"
    )
    change_password_parser.add_argument(
        "--db", required=True, metavar="PATH", help="Path to the .kdbx database"
    )
    change_password_parser.add_argument(
        "--password",
        metavar="PASSWORD",
        help="Current database password (prompted if omitted)",
    )
    change_password_parser.add_argument(
        "--new-password",
        metavar="PASSWORD",
        help="New database password (prompted twice if omitted)",
    )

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


def validate_merge_args(merge_parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    if len(args.dbs) < 2:
        merge_parser.error("at least 2 --db entries are required to merge")

    if args.passwords and len(args.passwords) != len(args.dbs):
        merge_parser.error(
            "--password must be given either once per --db, in the same order, or not at all"
        )

    if os.path.exists(args.output):
        merge_parser.error(f"output file already exists, refusing to overwrite: {args.output}")


def main() -> None:
    parser, merge_parser = build_parser()
    args = parser.parse_args()

    if args.command == "list":
        run_list(args)
    elif args.command == "change-password":
        run_change_password(args)
    elif args.command == "merge":
        validate_merge_args(merge_parser, args)
        run_merge(args)


if __name__ == "__main__":  # pragma: no cover
    main()
