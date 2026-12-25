"""A pretend Flipper that answers in the formats printed by the official firmware source."""
import hashlib
import json
import pathlib
import re
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "collectors"))
from check_ready import report  # noqa: E402
from flipper_cli import FlipperCLI, FlipperError, quoted  # noqa: E402
from pull_captures import load_history, pull, safe_name  # noqa: E402

TRICKY = b"Filetype: Flipper SubGhz RAW File\r\n>: not a prompt\nRAW_Data: 1 -2\n" + bytes(range(256)) + b"x" * 9000


class Pretend:
    def __init__(self, files, battery="80", damage=False, cut=False, card=True):
        self.files, self.battery, self.damage, self.cut, self.card = files, battery, damage, cut, card
        self.out, self.typed, self.asked = b"\r\nWelcome to Flipper Zero\r\n\r\n>: ", b"", []

    @property
    def in_waiting(self):
        return len(self.out)

    def read(self, size):
        size = min(size, 700)
        got, self.out = self.out[:size], self.out[size:]
        return got

    def write(self, data):
        self.typed += data
        while b"\r" in self.typed:
            line, self.typed = self.typed.split(b"\r", 1)
            cmd = line.decode()
            self.asked.append(cmd)
            self.out += line + b"\r\n" + (self.answer(cmd) if cmd else b"")
            if not (self.cut and " read " in cmd):
                self.out += b"\r\n>: "

    def answer(self, cmd):
        path = (re.search(r'"(.*)"', cmd) or [None, ""])[1]
        if cmd == "device_info":
            return b"hardware_name                 : Zipper\r\nfirmware_version              : 1.5.1\r\n"
        if cmd == "info power":
            return f"charge.level                  : {self.battery}\r\n".encode()
        if cmd == "storage info /ext":
            return b"Label: SD\r\nType: FAT32\r\n31154688KiB total\r\n30000000KiB free\r\n" if self.card else b"Storage error: not ready\r\n"
        if cmd.startswith("storage list"):
            inside, folders = [], set()
            for name, data in self.files.items():
                if name.startswith(path + "/"):
                    rest = name[len(path) + 1:]
                    folders.add(rest.split("/")[0]) if "/" in rest else inside.append(f"\t[F] {rest} {len(data)}b\r\n")
            text = "".join(f"\t[D] {f}\r\n" for f in sorted(folders)) + "".join(inside)
            return (text or "\tEmpty\r\n").encode()
        if path not in self.files:
            return b"Storage error: file/dir not exist\r\n"
        data = self.files[path]
        if cmd.startswith("storage md5"):
            return hashlib.md5(data).hexdigest().encode() + b"\r\n"
        sent = data[:-1] + b"?" if self.damage else data[:50] if self.cut else data
        return f"Size: {len(data)}\r\n".encode() + sent + (b"" if self.cut else b"\r\n")

    def close(self):
        pass


def flipper(files=None, **kind):
    return FlipperCLI(ser=Pretend(files or {}, **kind), patience=0.2)


class Reading(unittest.TestCase):
    def test_every_byte_arrives_without_the_size_line(self):
        self.assertEqual(flipper({"/ext/subghz/a b.sub": TRICKY}).read_file("/ext/subghz/a b.sub"), TRICKY)

    def test_empty_file(self):
        self.assertEqual(flipper({"/ext/x": b""}).read_file("/ext/x"), b"")

    def test_damaged_cut_off_and_missing_files_are_errors(self):
        for kind in ({"damage": True}, {"cut": True}):
            with self.subTest(kind), self.assertRaises(FlipperError):
                flipper({"/ext/x": TRICKY}, **kind).read_file("/ext/x")
        with self.assertRaisesRegex(FlipperError, "not exist"):
            flipper().read_file("/ext/none")

    def test_two_commands_in_a_row(self):
        f = flipper({"/ext/x": b"one"})
        self.assertEqual(f.fields("device_info")["hardware_name"], "Zipper")
        self.assertEqual(f.read_file("/ext/x"), b"one")

    def test_a_path_cannot_carry_a_second_command(self):
        for bad in ('/ext/a"\rstorage remove /ext', "ext/x", "/ext/a\nb"):
            with self.subTest(bad), self.assertRaises(FlipperError):
                quoted(bad)


class Copying(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = pathlib.Path(folder.name)

    def go(self, files, **options):
        self.pretend = flipper(files)
        return pull(self.pretend, "/ext/subghz", "subghz", self.root, say=lambda _: None, **options)

    def saved(self):
        return sorted(p for p in (self.root / "captures").rglob("*.sub"))

    def test_copy_skip_and_keep_both_versions(self):
        self.assertEqual(self.go({"/ext/subghz/a.sub": TRICKY}), 1)
        self.assertEqual(self.go({"/ext/subghz/a.sub": TRICKY}), 0)
        self.assertEqual(self.go({"/ext/subghz/a.sub": b"changed"}), 1)
        self.assertEqual({p.read_bytes() for p in self.saved()}, {TRICKY, b"changed"})
        rows = load_history(self.root / "captures/provenance.json")
        self.assertEqual([r["probe"] for r in rows], ["flipper:Zipper"] * 2)
        self.assertFalse(list(self.root.rglob("*.part")))

    def test_folders_only_when_asked(self):
        files = {"/ext/subghz/a.sub": b"1", "/ext/subghz/gate/b.sub": b"2", "/ext/subghz/assets/c.sub": b"3"}
        self.assertEqual(self.go(files), 1)
        self.assertEqual(self.go(files, recursive=True), 1)

    def test_dry_run_saves_nothing_and_nothing_is_ever_changed_on_the_flipper(self):
        self.assertEqual(self.go({"/ext/subghz/a.sub": b"1"}, dry_run=True), 0)
        self.assertFalse((self.root / "captures").exists())
        self.go({"/ext/subghz/a.sub": b"1"})
        self.assertFalse([c for c in self.pretend.ser.asked if re.search(r"remove|write|format|rename|mkdir", c)])

    def test_a_damaged_history_is_not_wiped(self):
        (self.root / "captures").mkdir()
        (self.root / "captures/provenance.json").write_text("{broken")
        with self.assertRaisesRegex(FlipperError, "damaged"):
            self.go({"/ext/subghz/a.sub": b"1"})
        self.assertEqual((self.root / "captures/provenance.json").read_text(), "{broken")

    def test_names_stay_inside_the_folder(self):
        self.assertEqual(safe_name("../../x"), "_.._x")
        self.assertEqual(safe_name(".."), "unnamed")


class Ready(unittest.TestCase):
    manifest = json.loads((ROOT / "loadout/loadout.manifest.json").read_text())

    def test_ready_and_not_ready(self):
        core = [a for a in self.manifest["apps"] if not a.get("builtin") and a.get("priority") == "core"]
        files = {f"/ext/apps/{a['category']}/{a['appid']}.fap": b"x" for a in core}
        files.update({f"/ext/{d}/x": b"" for d in self.manifest["sd_tree"]})
        self.assertNotIn("FIX", [s for s, _ in report(flipper(files), self.manifest)])
        poor = report(flipper({}, battery="12"), self.manifest)
        self.assertEqual(sum(s == "FIX" for s, _ in poor), 1 + len(core))
        self.assertIn("No SD card", report(flipper(card=False), self.manifest)[-1][1])

    def test_every_extra_app_says_where_it_lives(self):
        for app in self.manifest["apps"]:
            if not app.get("builtin"):
                self.assertTrue(app["appid"] and app["category"] and app["role"])


if __name__ == "__main__":
    unittest.main()
