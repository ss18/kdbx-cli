import argparse
import getpass

from lxml import etree

from kdbx_cli.database import fail, open_database


def run_change_password(args: argparse.Namespace) -> None:
    kp = open_database(args.db, args.password)

    if args.new_password is None:
        new_password = getpass.getpass("New database password: ")
        confirmation = getpass.getpass("Confirm new database password: ")
        if new_password != confirmation:
            fail("new passwords do not match")
    else:
        new_password = args.new_password

    if not new_password:
        fail("new password must not be empty")

    if kp._xpath("/KeePassFile/Meta/MasterKeyChanged", first=True) is None:
        meta = kp._xpath("/KeePassFile/Meta", first=True)
        if meta is None:
            fail("database metadata is missing; cannot update the master password")
        etree.SubElement(meta, "MasterKeyChanged")

    kp.password = new_password
    kp.save()
    print("Database password changed successfully →", args.db)
