import argparse
import getpass

from pykeepass import PyKeePass, create_database
from pykeepass.entry import Entry
from pykeepass.group import Group

from kdbx_cli.database import open_database


def find_or_create_group(kp: PyKeePass, parent: Group, name: str) -> Group:
    existing = kp.find_groups(name=name, first=True, group=parent)
    if existing:
        return existing
    return kp.add_group(parent, name)


def find_entry_safe(kp: PyKeePass, group: Group, entry: Entry) -> Entry | None:
    if entry.uuid:
        match = kp.find_entries(uuid=entry.uuid, first=True)
        if match:
            return match
    return kp.find_entries(
        title=entry.title, username=entry.username, url=entry.url, group=group, first=True
    )


def is_newer(entry_a: Entry, entry_b: Entry) -> bool:
    if not entry_a.mtime or not entry_b.mtime:
        return False
    return entry_a.mtime > entry_b.mtime


def safe_str(value: str | None) -> str:
    return value if value is not None else ""


def copy_entry_safe(merged_kp: PyKeePass, source_entry: Entry, target_group: Group) -> None:
    existing = find_entry_safe(merged_kp, target_group, source_entry)
    if existing:
        if is_newer(source_entry, existing):
            existing.title = safe_str(source_entry.title)
            existing.username = safe_str(source_entry.username)
            existing.password = safe_str(source_entry.password)
            existing.url = safe_str(source_entry.url)
            existing.notes = safe_str(source_entry.notes)
        return
    new_entry = merged_kp.add_entry(
        target_group,
        safe_str(source_entry.title),
        safe_str(source_entry.username),
        safe_str(source_entry.password),
        safe_str(source_entry.url),
        safe_str(source_entry.notes),
    )
    try:
        new_entry.ctime = source_entry.ctime
        new_entry.mtime = source_entry.mtime
    except Exception:
        pass


def copy_group_safe(merged_kp: PyKeePass, source_group: Group, target_group: Group) -> None:
    for entry in source_group.entries:
        copy_entry_safe(merged_kp, entry, target_group)
    for group in source_group.subgroups:
        new_subgroup = find_or_create_group(merged_kp, target_group, group.name)
        copy_group_safe(merged_kp, group, new_subgroup)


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
