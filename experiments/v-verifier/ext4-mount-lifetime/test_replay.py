# SPDX-License-Identifier: GPL-2.0-only
"""Check mount sample identity with a small, synthetic recording."""
from pathlib import Path
import runpy
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

check_samples = runpy.run_path(str(Path(__file__).with_name("check.py")))["check_samples"]
NAME = "ext4_has_journal_option"
SYMBOL = "bpf_prog_0123456789abcdef_" + NAME


def registration(address, symbol=SYMBOL, flags=0):
    payload = struct.pack("<QIHH", address, 32, 1, flags) + symbol.encode() + b"\0"
    payload += bytes(-len(payload) % 8)
    return struct.pack("<IHH", 17, 0, 8 + len(payload)) + payload


def recording(records):
    header = bytearray(104)
    struct.pack_into("<8sQ", header, 0, b"PERFILE2", len(header))
    struct.pack_into("<QQ", header, 40, len(header), len(records))
    return header + records


def sample(pid):
    return (f"busybox {pid} [001] 1.0: mem:0x1000:x:\n"
            f"  1000 {SYMBOL}+0x0 ({SYMBOL})\n"
            "  2000 get_tree_bdev_flags+0x1 ([kernel.kallsyms])\n")


class RecorderDependencies(unittest.TestCase):
    def test_library_next_to_terminal_library(self):
        here = Path(__file__).resolve().parent
        with patch.object(sys, "path", [str(here), str(here.parents[2]), *sys.path]):
            stage = runpy.run_path(str(here / "run.py"))["stage_recorder"]
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            lib = root / "lib"
            lib.mkdir()
            # The recorder cannot find this dependency in its own directory.
            helper = lib / "libmount_sample.so"
            subprocess.run(["cc", "-shared", "-fPIC", "-x", "c", "-", "-o", helper],
                           input=b"int sample(void) { return 0; }", check=True)
            perf = root / "recorder"
            subprocess.run(["cc", "-x", "c", "-", "-L", lib, "-lmount_sample", "-o", perf],
                           input=b"int sample(void); int main(void) { return sample(); }", check=True)
            terminal = lib / "libslang.so.2.3.3"
            terminal.write_bytes(helper.read_bytes())
            guest = "lib/x86_64-linux-gnu/"
            files = {}
            stage(files, perf, terminal)
            self.assertEqual(files["perf"], perf)
            self.assertEqual(files[guest + "libslang.so.2"], terminal)
            self.assertEqual(files[guest + helper.name], helper)
            self.assertFalse(any(str(root) in "/" + key for key in files))
            existing = root / "already-staged"
            files[guest + helper.name] = existing
            stage(files, perf, terminal)
            self.assertEqual(files[guest + helper.name], existing)


class MountReplay(unittest.TestCase):
    def test_active_frames_follow_the_registered_entry(self):
        other = SYMBOL.replace("0123", "abcd")
        data = recording(registration(0x2000, other) + registration(0x1000))
        text = sample(1) + sample(2)
        self.assertEqual(check_samples(text, [1, 2], "1000", NAME, data), 2)
        for changed in (text.replace(SYMBOL, other, 1), text.replace(SYMBOL, other),
                        text.replace(f"({SYMBOL})", f"({other})")):
            with self.assertRaises(AssertionError):
                check_samples(changed, [1, 2], "1000", NAME, data)

    def test_only_one_live_registration_is_accepted(self):
        valid = registration(0x1000)
        cases = {
            "different entry": registration(0x2000),
            "ambiguous": valid * 2,
            "unregistered": registration(0x1000, flags=1),
            "wrong function": registration(0x1000, SYMBOL.replace(NAME, "other")),
            "truncated": valid[:-1],
            "zero length": valid + bytes(8),
        }
        for reason, records in cases.items():
            with self.subTest(reason=reason), self.assertRaises(AssertionError):
                check_samples(sample(1), [1], "1000", NAME, recording(records))


if __name__ == "__main__":
    unittest.main()
