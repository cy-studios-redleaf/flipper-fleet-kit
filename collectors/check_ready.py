#!/usr/bin/env python3
"""Is the Flipper ready to pick up? Compares it with loadout/loadout.manifest.json. Only reads.

    python3 check_ready.py
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

from flipper_cli import FlipperCLI, FlipperError
from pull_captures import KIT_ROOT, parse_list


def report(flipper, manifest: dict) -> list[tuple[str, str]]:
    """Rows of (OK | FIX | NOTE, words)."""
    rows = []
    info = flipper.fields("device_info")
    version = info.get("firmware_version", "unknown")
    rows.append(("OK" if version != "unknown" else "NOTE", f"Firmware {version} ({info.get('firmware_origin_fork', 'origin not reported')})"))
    charge = flipper.fields("info power").get("charge.level", "")
    if charge.isdigit():
        rows.append(("OK" if int(charge) >= 50 else "FIX", f"Battery {charge} percent" + ("" if int(charge) >= 50 else ": charge it")))
    else:
        rows.append(("NOTE", "Battery level not reported"))
    try:
        free = re.search(r"(\d+)KiB free", flipper.checked("storage info /ext"))
    except FlipperError:
        free = None
    if not free:
        rows.append(("FIX", "No SD card found. Most of this kit needs one"))
        return rows
    megabytes = int(free[1]) // 1024
    rows.append(("OK" if megabytes >= 100 else "FIX", f"SD card has {megabytes} MB free"))
    _, folders = parse_list(flipper.storage_list("/ext"))
    missing = [name for name in manifest["sd_tree"] if name not in folders]
    rows.append(("NOTE", f"Folders not there yet: {', '.join(missing)}. The Flipper makes them on first use") if missing else ("OK", "Expected folders are there"))
    listed: dict[str, list[str]] = {}
    for app in manifest["apps"]:
        if app.get("builtin"):
            continue
        folder = f"/ext/apps/{app['category']}"
        if folder not in listed:
            try:
                listed[folder] = [name for name, _ in parse_list(flipper.storage_list(folder))[0]]
            except FlipperError:
                listed[folder] = []
        have = f"{app['appid']}.fap" in listed[folder]
        needs = f" (also needs {app['needs']})" if app.get("needs") else ""
        optional = app.get("priority") != "core"
        rows.append(("OK", f"{app['name']} is installed{needs}") if have else
                    ("NOTE" if optional else "FIX", f"{app['name']} is not installed: {app['role']}{needs}"))
    return rows


def main() -> int:
    ap = argparse.ArgumentParser(description="Check that the Flipper is ready (reads only)")
    ap.add_argument("--port", help="serial port; found automatically if left out")
    ap.add_argument("--manifest", type=pathlib.Path, default=KIT_ROOT / "loadout" / "loadout.manifest.json")
    args = ap.parse_args()
    flipper = None
    try:
        manifest = json.loads(args.manifest.read_text())
        flipper = FlipperCLI(args.port)
        rows = report(flipper, manifest)
    except (FlipperError, OSError, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 2
    finally:
        if flipper:
            flipper.close()
    for state, words in rows:
        print(f"{state:5}{words}")
    fixes = sum(state == "FIX" for state, _ in rows)
    print("\nReady." if not fixes else f"\n{fixes} thing(s) to fix first.")
    print("Pack by hand: " + "; ".join(manifest["physical_kit"]) + ".")
    return 1 if fixes else 0


if __name__ == "__main__":
    sys.exit(main())
