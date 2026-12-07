# kdbx-cli

[![PyPI downloads](https://img.shields.io/pypi/dm/kdbx-cli)](https://pypistats.org/packages/kdbx-cli)

A CLI utility for performing simple operations on KeePass (`.kdbx`) database files.

## Requirements

- Python 3.13+
- [`uv`](https://github.com/astral-sh/uv)

## Setup

```sh
make sync
```

This installs `kdbx-cli` itself (editable) into the project's `.venv`, so it's available as a
`kdbx-cli` command via `uv run`.

## Merging databases

Merge two or more `.kdbx` databases into a new output database:

```sh
uv run kdbx-cli merge \
  --db personal.kdbx --db work.kdbx \
  --output merged.kdbx
```

Pass `--db PATH` once per database you want to merge — at least two are required, and you can
repeat it for as many as you like:

```sh
uv run kdbx-cli merge \
  --db personal.kdbx --db work.kdbx --db shared.kdbx \
  --output merged.kdbx
```

The output path must not already exist — `merge` refuses to overwrite an existing file.

If an entry exists in more than one source database (matched by UUID, or by title/username/URL),
the newer one (by modification time) wins.

## Listing entries

List entries in a tree of groups:

```sh
uv run kdbx-cli list --db personal.kdbx
```

Passwords are hidden by default. To include them explicitly:

```sh
uv run kdbx-cli list --db personal.kdbx --show-passwords
```

Pass `--password PASSWORD` for non-interactive use, or omit it to enter the database password
securely at the prompt.

## Changing the database password

Change a database's master password in place:

```sh
uv run kdbx-cli change-password --db personal.kdbx
```

The current password is prompted securely, followed by the new password twice for confirmation.
For scripted use, pass `--password` and `--new-password`.

### Passwords

By default you'll be prompted for the password of each source database and of the new output
database. To avoid interactive prompts (e.g. in scripts), pass `--password` once per `--db`, in
the same order, and `--output-password` for the output database:

```sh
uv run kdbx-cli merge \
  --db personal.kdbx --password "$PERSONAL_PW" \
  --db work.kdbx --password "$WORK_PW" \
  --output merged.kdbx --output-password "$OUTPUT_PW"
```

`--password` is all-or-nothing: either supply one for every `--db`, or omit it entirely and get
prompted for each.

### Options

| Flag | Required | Description |
| --- | --- | --- |
| `--db PATH` | yes (×2+) | Path to a source `.kdbx` database; repeat for each database to merge |
| `--password PASSWORD` | no | Password for the corresponding `--db`, in order; prompted if omitted |
| `--output PATH` | yes | Path for the merged output `.kdbx` database |
| `--output-password PASSWORD` | no | Password for the output database; prompted if omitted |

## Development

```sh
make sync               # install dependencies
make test               # lint, format-check, typecheck, then run tests (with coverage)
make format             # auto-format with isort + black
make precommit-install  # install a git pre-commit hook that runs the checks above
```
