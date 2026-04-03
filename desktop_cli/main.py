#!/usr/bin/env python3
"""
desktop-cli — interact with .desktop files from the command line.
"""

import os
import sys
import argparse
from pathlib import Path


def desktop_dirs() -> list[Path]:
    xdg_home = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local/share"))
    xdg_dirs = os.environ.get("XDG_DATA_DIRS", "/usr/share:/usr/local/share")
    return [xdg_home / "applications"] + [
        Path(d) / "applications" for d in xdg_dirs.split(":")
    ]


def find_desktop_file(name: str) -> Path | None:
    """Find a .desktop file by name, searching XDG dirs in order."""
    if not name.endswith(".desktop"):
        name += ".desktop"
    for d in desktop_dirs():
        candidate = d / name
        if candidate.exists():
            return candidate
    return None


def find_all_desktop_files() -> list[Path]:
    seen = set()
    results = []
    for d in desktop_dirs():
        if not d.exists():
            continue
        for f in sorted(d.glob("*.desktop")):
            if f.name not in seen:
                seen.add(f.name)
                results.append(f)
    return results


# ── Commands ──────────────────────────────────────────────────────────────────

def cmd_cat(args):
    """Print the contents of a desktop file."""
    path = find_desktop_file(args.name)
    if not path:
        print(f"desktop: not found: {args.name}", file=sys.stderr)
        sys.exit(1)
    print(path.read_text(), end="")


def cmd_path(args):
    """Print the full path of a desktop file."""
    path = find_desktop_file(args.name)
    if not path:
        print(f"desktop: not found: {args.name}", file=sys.stderr)
        sys.exit(1)
    print(path)


def cmd_list(args):
    """List all available desktop files."""
    for f in find_all_desktop_files():
        if args.full:
            print(f)
        else:
            print(f.stem if args.no_extension else f.name)


def cmd_exec(args):
    """Print the Exec= line of a desktop file."""
    path = find_desktop_file(args.name)
    if not path:
        print(f"desktop: not found: {args.name}", file=sys.stderr)
        sys.exit(1)
    for line in path.read_text().splitlines():
        if line.startswith("Exec="):
            cmd = line[5:].strip()
            if not args.raw:
                for code in ["%u", "%U", "%f", "%F", "%i", "%c", "%k"]:
                    cmd = cmd.replace(code, "")
                cmd = cmd.strip()
            print(cmd)
            return
    print(f"desktop: no Exec= found in {args.name}", file=sys.stderr)
    sys.exit(1)


def cmd_dirs(args):
    """Print the directories searched for desktop files."""
    for d in desktop_dirs():
        print(d)


# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(
        prog="desktop",
        description="Interact with .desktop files from the command line.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_cat = sub.add_parser("cat", help="Print contents of a desktop file")
    p_cat.add_argument("name", help="Desktop file name (with or without .desktop)")
    p_cat.set_defaults(func=cmd_cat)

    p_path = sub.add_parser("path", help="Print full path of a desktop file")
    p_path.add_argument("name")
    p_path.set_defaults(func=cmd_path)

    p_list = sub.add_parser("list", help="List available desktop files")
    p_list.add_argument("--full", action="store_true", help="Print full paths")
    p_list.add_argument("--no-extension", action="store_true", help="Strip .desktop suffix")
    p_list.set_defaults(func=cmd_list)

    p_exec = sub.add_parser("exec", help="Print the Exec= command of a desktop file")
    p_exec.add_argument("name")
    p_exec.add_argument("--raw", action="store_true", help="Don't strip %u/%f/etc placeholders")
    p_exec.set_defaults(func=cmd_exec)

    p_dirs = sub.add_parser("dirs", help="Print directories searched for desktop files")
    p_dirs.set_defaults(func=cmd_dirs)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()