# collectors/

Host-side tools that talk to the Flipper over USB serial. **Authorized use only:**
your own Flipper, your own devices and radio links.

## Requirements
```bash
# Debian/Ubuntu/Pop!_OS block system-wide pip (PEP 668) — use the kit's venv:
python3 -m venv .venv            # from the repo root, once
.venv/bin/pip install pyserial
.venv/bin/python collectors/check_ready.py
```
Add yourself to the `dialout` group (or use sudo) so you can open `/dev/ttyACM0`:
```bash
sudo usermod -aG dialout "$USER"   # log out/in afterwards
```

The port is found automatically. To choose one yourself, add `--port /dev/ttyACM0` (or `--port COM5` on Windows).
Close qFlipper first: only one program can use the port.

## check_ready.py
Battery, SD card space and apps, compared with `loadout/loadout.manifest.json`.
```bash
.venv/bin/python collectors/check_ready.py
```

## flipper_cli.py
Look around, or read one file.
```bash
.venv/bin/python collectors/flipper_cli.py --info
.venv/bin/python collectors/flipper_cli.py --list /ext/subghz
.venv/bin/python collectors/flipper_cli.py --read /ext/subghz/foo.sub > foo.sub
```

## pull_captures.py
Copies a folder into the git-ignored `captures/` tree and records each file in `captures/provenance.json`.
```bash
.venv/bin/python collectors/pull_captures.py --src /ext/nfc --kind nfc --dry-run
.venv/bin/python collectors/pull_captures.py --src /ext/subghz --kind subghz --recursive
```
- Every file is checked against the Flipper's own md5. A damaged or cut-off copy is an error.
- Files you already have are skipped. A changed file gets a new name.
- Nothing is written to or deleted from the Flipper.

## Serial console
See [the rescue console](../docs/04-rescue-console.md).

## Tests
No Flipper needed:
```bash
python3 -m unittest discover -s tests
```
