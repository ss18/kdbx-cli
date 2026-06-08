# kdbx-cli

A CLI utility for performing simple operations on KeePass (.kdbx) database files.

## Purpose

Provides command-line tools to work with `.kdbx` files without opening a GUI password manager. Planned operations include merging databases, listing entries, searching, exporting, and more.

## Stack

- Python 3.13+
- [`pykeepass`](https://github.com/libkeepass/pykeepass) for reading/writing `.kdbx` files
- `argparse` + `getpass` from stdlib (no CLI framework dependency)
- `uv` for dependency management

## Project conventions

- All commands are implemented in `main.py` and exposed via `argparse` subcommands
- Passwords are never hardcoded — always use `--password` flags or `getpass` prompts
- No module-level side effects — logic lives inside functions, entry point is `if __name__ == "__main__": main()`
- `*.kdbx` files are not committed to the repo

## Running

```sh
uv run python main.py --help
```
