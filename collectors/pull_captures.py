#!/usr/bin/env python3
"""Copy capture files from the Flipper into the git-ignored captures/ folder.

Each file is checked against the Flipper's md5, written whole or not at all, and noted in
captures/provenance.json. A file you already have is skipped, and a changed file gets a new
name, so nothing you saved is overwritten. Nothing is deleted from the Flipper.

Authorized use only: your own Flipper, your own devices and links.

    python3 pull_captures.py --src /ext/subghz --kind subghz
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import pathlib
import re
import sys

from flipper_cli import FlipperCLI, FlipperError

KIT_ROOT = pathlib.Path(__file__).resolve().parent.parent
KINDS = ("subghz", "nfc", "lfrfid", "infrared", "ibutton", "uart", "other")
_ROW = re.compile(r"^\[([FD])\]\s+(.+?)(?:\s+(\d+)b)?$")


def parse_list(listing: str) -> tuple[list[tuple[str, int]], list[str]]:
    """(files with sizes, folders) from the output of `storage list`."""
    files, folders = [], []
    for line in listing.splitlines():
        match = _ROW.match(line.strip())
        if match and match[1] == "F" and match[3]:
            files.append((match[2], int(match[3])))
        elif match and match[1] == "D":
            folders.append(match[2])
    return files, folders


def safe_name(name: str) -> str:
    name = re.sub(r"[^\w.() -]", "_", name).strip(". ")
    return name or "unnamed"


def load_history(path: pathlib.Path) -> list[dict]:
    if not path.exists():
        return []
    try:
        rows = json.loads(path.read_text())
    except ValueError:
        rows = None
    if not isinstance(rows, list):
        raise FlipperError(f"{path} is damaged. Move it aside first, so its history is not lost.")
    return rows


def write_whole(path: pathlib.Path, data: bytes) -> None:
    part = path.with_name(path.name + ".part")
    part.write_bytes(data)
    os.replace(part, path)


def pull(flipper, src: str, kind: str, root: pathlib.Path, recursive=False, dry_run=False, say=print) -> int:
    captures = root / "captures"
    history_file = captures / "provenance.json"
    history = load_history(history_file)
    held = {row.get("md5") for row in history if (root / str(row.get("dest"))).exists()}
    probe = flipper.fields("device_info").get("hardware_name", "flipper")
    folders, pulled = [src.rstrip("/")], 0
    while folders:
        folder = folders.pop(0)
        files, inside = parse_list(flipper.storage_list(folder))
        if recursive:
            folders += [f"{folder}/{name}" for name in inside if name != "assets"]
        for name, size in files:
            source = f"{folder}/{name}"
            if dry_run:
                say(f"  would copy {source}  ({size} bytes)")
                continue
            data = flipper.read_file(source)
            md5 = hashlib.md5(data).hexdigest()
            if md5 in held:
                say(f"  already have {source}")
                continue
            dest_dir = captures / kind / dt.date.today().isoformat()
            dest_dir.mkdir(parents=True, exist_ok=True)
            dest = dest_dir / safe_name(name)
            if dest.exists():
                dest = dest.with_name(f"{dest.stem}-{md5[:8]}{dest.suffix}")
            write_whole(dest, data)
            history.append({
                "pulled_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "probe": f"flipper:{probe}", "kind": kind, "source": source,
                "dest": str(dest.relative_to(root)), "bytes": len(data), "md5": md5,
                "sha256": hashlib.sha256(data).hexdigest(),
            })
            write_whole(history_file, (json.dumps(history, indent=2) + "\n").encode())
            held.add(md5)
            pulled += 1
            say(f"  copied {source}  ({len(data)} bytes, checked)")
    return pulled


def main() -> int:
    ap = argparse.ArgumentParser(description="Copy Flipper captures into captures/")
    ap.add_argument("--port", help="serial port; found automatically if left out")
    ap.add_argument("--src", required=True, help="folder on the Flipper, e.g. /ext/subghz")
    ap.add_argument("--kind", required=True, choices=KINDS)
    ap.add_argument("--recursive", action="store_true", help="include folders inside")
    ap.add_argument("--dry-run", action="store_true", help="list only")
    args = ap.parse_args()
    flipper = None
    try:
        flipper = FlipperCLI(args.port)
        pulled = pull(flipper, args.src, args.kind, KIT_ROOT, args.recursive, args.dry_run)
    except FlipperError as exc:
        print(exc, file=sys.stderr)
        return 1
    finally:
        if flipper:
            flipper.close()
    print("Nothing was copied (list only)." if args.dry_run else f"Done. {pulled} new file(s) in captures/{args.kind}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
