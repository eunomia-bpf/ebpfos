"""Executable byte-value check for the canonical memset provider.

The provider must fill exactly [destination, destination + length) at every
alignment and length without changing surrounding canaries. This native
execution test checks value semantics; upstream BPF verifier acceptance
remains a separate in-guest test. The typed byte-store IR also avoids a
runtime pointer-to-integer alignment check that loses BPF provenance.
"""
from __future__ import annotations

import ctypes
import pathlib
import subprocess
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/component-gen"))
import target_component_providers as providers  # noqa: E402

SYMBOL = "ebpfos_test_memset_provider"
CLANG = "/usr/bin/clang"

# Exercise byte values, lengths and all destination alignments.
# These boundaries also catch accidental stores before or after the range.
VALUES = (0x00, 0x01, 0x5a, 0x7f, 0x80, 0xa5, 0xff)
LENGTHS = (0, 1, 7, 8, 9, 31, 32, 33, 40, 63, 64, 65, 100, 255, 256, 257)
ALIGNMENTS = tuple(range(8))


def provider_ir() -> str:
    return "source_filename = \"ebpfos-memset-test\"\n\n" + providers.memory_provider(
        SYMBOL, "llvm.memset.p0.i64")


class MemsetSemanticBoundaries(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = tempfile.mkdtemp(prefix="ebpfos-memset-semantics-")
        source = pathlib.Path(directory) / "provider.ll"
        source.write_text(provider_ir(), encoding="utf-8")
        cls.library = pathlib.Path(directory) / "provider.so"
        compiled = subprocess.run(
            [CLANG, "-shared", "-fPIC", "-O2", str(source),
             "-o", str(cls.library)], text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
        if compiled.returncode != 0:
            raise AssertionError(
                f"native provider compile failed:\n"
                f"{compiled.stdout}\n{compiled.stderr}")
        cls.fill = ctypes.CDLL(str(cls.library))[SYMBOL]
        cls.fill.argtypes = [
            ctypes.c_void_p, ctypes.c_int8, ctypes.c_int64, ctypes.c_int]
        cls.fill.restype = None
        cls.directory = directory

    @classmethod
    def tearDownClass(cls):
        import shutil
        shutil.rmtree(cls.directory, ignore_errors=True)

    def assert_fill(self, value: int, length: int, alignment: int) -> None:
        region = bytearray(b"\xee" * (32 + alignment) + b"\x00" * length
                           + b"\xdd" * 8)
        # Canary bytes on both sides detect writes outside the destination.
        base = ctypes.create_string_buffer(bytes(region), len(region))
        destination = ctypes.addressof(base) + 32 + alignment
        self.fill(destination, ctypes.c_int8(value),
                  ctypes.c_int64(length), ctypes.c_int(0))
        # The native write lands in the ctypes buffer, not the source
        # bytearray: ``create_string_buffer`` copies the initializer.
        observed = bytes(base.raw)
        filled = observed[32 + alignment:32 + alignment + length]
        self.assertEqual(
            filled, bytes([value]) * length,
            f"value={value:#04x} length={length} alignment={alignment}: "
            f"byte-exact fill failed ({filled[:8]}...{filled[-8:]})")
        self.assertEqual(
            observed[:32 + alignment], b"\xee" * (32 + alignment),
            f"value={value:#04x} length={length} alignment={alignment}: "
            f"canary before the destination was clobbered")
        self.assertEqual(
            observed[32 + alignment + length:],
            b"\xdd" * 8,
            f"value={value:#04x} length={length} alignment={alignment}: "
            f"canary after the destination was clobbered")

    def test_byte_exact_fill_across_lengths_and_alignments(self) -> None:
        for value in VALUES:
            for length in LENGTHS:
                for alignment in ALIGNMENTS:
                    with self.subTest(value=value, length=length,
                                      alignment=alignment):
                        self.assert_fill(value, length, alignment)

    def test_volatile_flag_changes_no_byte(self) -> None:
        # The flag selects store semantics only; the byte result is the
        # same.  Without this pin, an "optimization" that skipped stores
        # on the non-volatile path would pass the shape grid above only
        # by luck of the O2 pipeline.
        buffer = (ctypes.c_uint8 * 48)()
        self.fill(ctypes.addressof(buffer), ctypes.c_int8(0xc3),
                  ctypes.c_int64(33), ctypes.c_int(0))
        reference = bytes(buffer[:33])
        self.fill(ctypes.addressof(buffer), ctypes.c_int8(0xc3),
                  ctypes.c_int64(33), ctypes.c_int(1))
        self.assertEqual(bytes(buffer[:33]), reference)

    def test_emitted_ir_is_self_contained(self) -> None:
        # The provider has no donor call or pointer-to-integer check.
        ir = provider_ir()
        self.assertNotIn("call ", ir)
        self.assertNotIn("ptrtoint", ir)
        self.assertIn("store volatile i8 %value, ptr %target, align 1", ir)


if __name__ == "__main__":
    unittest.main(verbosity=2)
