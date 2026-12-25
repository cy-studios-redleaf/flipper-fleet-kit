#!/usr/bin/env python3
"""Thin Flipper Zero CLI client over USB serial. It only reads.

The Flipper shows up as a USB serial port. This wraps the few commands the kit needs and
checks every file against the md5 that the Flipper itself reports, so a cut-off read is an
error and never a quietly damaged capture.

Authorized use only: for a Flipper you own, talking to devices and links you own.

    python3 flipper_cli.py --info
    python3 flipper_cli.py --list /ext/subghz
    python3 flipper_cli.py --read /ext/subghz/foo.sub > foo.sub
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import re
import sys
import time

BAUD = 115200
PROMPT = b">: "
ANSI = re.compile(rb"\x1b\[[0-9;?]*[A-Za-z]")
PORTS = ("/dev/serial/by-id/*[Ff]lipper*", "/dev/cu.usbmodemflip_*", "/dev/ttyACM*")


class FlipperError(RuntimeError):
    """The Flipper did not answer, or what arrived is not trustworthy."""


def find_port() -> str:
    """The first port that looks like a Flipper. On Windows, pass --port COM5 or similar."""
    for pattern in PORTS:
        found = sorted(glob.glob(pattern))
        if found:
            return found[0]
    raise FlipperError("No Flipper found. Check the USB cable carries data and qFlipper is closed, or name the port with --port.")


def open_serial(port: str, timeout: float):
    try:
        import serial  # type: ignore
    except ImportError:
        raise FlipperError("pyserial is needed: python3 -m venv .venv && .venv/bin/pip install pyserial") from None
    try:
        return serial.Serial(port, BAUD, timeout=timeout)
    except (OSError, serial.SerialException) as exc:
        raise FlipperError(f"Cannot open {port}: {exc}. On Linux you may need to join the dialout group.") from None


def quoted(path: str) -> str:
    if not path.startswith("/") or re.search(r'["\r\n\x00-\x1f]', path):
        raise FlipperError(f"Not a usable Flipper path: {path!r}")
    return f'"{path}"'


class FlipperCLI:
    def __init__(self, port: str | None = None, timeout: float = 0.5, ser=None, patience: float = 10.0):
        self.port = port or (find_port() if ser is None else "test")
        self.ser = ser if ser is not None else open_serial(self.port, timeout)
        self.patience = patience
        self.buffer = b""
        self.ser.write(b"\r")
        self._until(PROMPT)
        self._quiet()

    def _more(self, deadline: float) -> None:
        chunk = self.ser.read(4096 if getattr(self.ser, "in_waiting", 0) > 4096 else max(1, getattr(self.ser, "in_waiting", 0)))
        if chunk:
            self.buffer += chunk
        elif time.monotonic() > deadline:
            raise FlipperError("The Flipper stopped answering before it finished.")

    def _until(self, mark: bytes) -> bytes:
        deadline = time.monotonic() + self.patience
        while mark not in self.buffer:
            before = len(self.buffer)
            self._more(deadline)
            if len(self.buffer) > before:
                deadline = time.monotonic() + self.patience
        out, self.buffer = self.buffer.split(mark, 1)
        return out

    def _exactly(self, size: int) -> bytes:
        deadline = time.monotonic() + self.patience
        while len(self.buffer) < size:
            before = len(self.buffer)
            self._more(deadline)
            if len(self.buffer) > before:
                deadline = time.monotonic() + self.patience
        out, self.buffer = self.buffer[:size], self.buffer[size:]
        return out

    def _quiet(self) -> None:
        """Drop the welcome banner and any second prompt."""
        while self.ser.read(1024):
            pass
        self.buffer = b""

    def _send(self, cmd: str) -> None:
        self.buffer = b""
        self.ser.write(cmd.encode() + b"\r")
        self._until(b"\n")  # the echoed command

    def command(self, cmd: str) -> str:
        """Send one command and return its text, without the echo and the prompt."""
        self._send(cmd)
        text = ANSI.sub(b"", self._until(PROMPT)).decode(errors="replace")
        return "\n".join(line.rstrip() for line in text.splitlines()).strip("\n")

    def checked(self, cmd: str) -> str:
        text = self.command(cmd)
        if "Storage error" in text:
            raise FlipperError(text.strip())
        return text

    def fields(self, cmd: str) -> dict[str, str]:
        rows = (line.split(":", 1) for line in self.command(cmd).splitlines() if ":" in line)
        return {key.strip(): value.strip() for key, value in rows}

    def device_info(self) -> str:
        return self.command("device_info")

    def storage_list(self, path: str) -> str:
        return self.checked(f"storage list {quoted(path)}")

    def storage_stat(self, path: str) -> str:
        return self.checked(f"storage stat {quoted(path)}")

    def md5(self, path: str) -> str:
        text = self.checked(f"storage md5 {quoted(path)}").strip().lower()
        if not re.fullmatch(r"[0-9a-f]{32}", text):
            raise FlipperError(f"No md5 for {path}")
        return text

    def read_file(self, path: str) -> bytes:
        """The exact bytes of a file, checked against the Flipper's own md5."""
        self._send(f"storage read {quoted(path)}")
        first = ANSI.sub(b"", self._until(b"\n")).strip()
        size = re.fullmatch(rb"Size: (\d+)", first)
        if not size:
            raise FlipperError(first.decode(errors="replace") or f"Cannot read {path}")
        data = self._exactly(int(size[1]))
        self._until(PROMPT)
        if hashlib.md5(data).hexdigest() != self.md5(path):
            raise FlipperError(f"{path} arrived damaged. Try again, with a shorter cable if it repeats.")
        return data

    def close(self) -> None:
        self.ser.close()


def main() -> int:
    ap = argparse.ArgumentParser(description="Flipper Zero CLI client (reads only)")
    ap.add_argument("--port", help="serial port; found automatically if left out")
    ap.add_argument("--info", action="store_true", help="print device_info")
    ap.add_argument("--list", metavar="PATH", help="storage list PATH")
    ap.add_argument("--stat", metavar="PATH", help="storage stat PATH")
    ap.add_argument("--read", metavar="PATH", help="write the file at PATH to standard output")
    args = ap.parse_args()
    if not any([args.info, args.list, args.stat, args.read]):
        ap.print_help()
        return 2
    flipper = None
    try:
        flipper = FlipperCLI(args.port)
        if args.info:
            print(flipper.device_info())
        if args.list:
            print(flipper.storage_list(args.list))
        if args.stat:
            print(flipper.storage_stat(args.stat))
        if args.read:
            sys.stdout.buffer.write(flipper.read_file(args.read))
    except FlipperError as exc:
        print(exc, file=sys.stderr)
        return 1
    finally:
        if flipper:
            flipper.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
