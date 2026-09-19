"""Executable value correctness for the canonical memset provider.

The memset provider (``target_component_providers.memory_provider``) is the
only admitted implementation of ``llvm.memset.p0.i64`` in the tiny image.
Its contract is a byte-exact fill: every byte of ``[destination,
destination + length)`` must equal ``value`` regardless of alignment,
length, or which store shape (32-byte wide, 8-byte word, byte loop) the
emitted IR takes.  The wide stores write
``value64 * 72340172838076673`` (``0x0101010101010101``); because
``value64`` is the zero-extended fill byte, every byte lane of that
product is ``value`` itself, so a broken lane or a carry into a
neighbouring lane corrupts the fill.

The verifier's job and this test's job differ: the upstream BPF verifier
type-checks the provider's BPF execution inside the guest; nothing in its
lattice says that the *bytes* written by the native lowering of the same
IR are correct.  This test therefore executes the emitted provider IR
natively (``clang -shared`` from the provider module) and checks the
byte-exact result, including the canaries that a wide store which
over-extended backwards or forwards would clobber.  The native execution
is the ground truth the emitted BPF execution must match; a divergent
fill here is a counterexample to the component's value semantics, not a
verifier concern.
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

# The fill byte, the length, and the alignment of the destination within
# its 8-byte window are the three axes of the provider's behaviour: the
# wide path runs only when aligned and length >= 32, the word path when
# the remaining count is >= 8, and the byte loop otherwise.  An unaligned
# destination enters the byte loop directly.  Values 0 and 0xFF pin the
# sign edge of the i8 argument; 0x5a, 0x7f, 0x80 and 0xa5 pin the data
# lanes (0x80 the sign-bit lane).  Lengths pin the shape boundaries at
# 0, 1, 7, 8, 31, 32, 33, 63, 64, 65 and the tails; alignments 1..7
# force the byte loop at every length, and alignment 0 with length >= 32
# is the wide entry.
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
        # Layout: 0xEE canary, then the length-byte destination window,
        # then an 8-byte 0xDD canary.  The destination sits at offset
        # 32 + alignment; a wide store that over-extended backwards or
        # forwards clobbers a canary, and a broken fill constant corrupts
        # the destination window itself.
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

    def test_byte_exact_fill_across_all_shapes_and_alignments(self) -> None:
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
        # Independence of what the verifier saw: the provider is
        # self-contained (no helper call, no portal), so the native build
        # links with no BPF helper table and the byte result above is
        # computed by the component's own arithmetic, not a donor call.
        # The wide-store fill must stay the replicated-byte product
        # value64 * 0x0101010101010101 (every byte lane of the constant
        # is 1, so every lane of the product is the fill byte): a
        # different constant would let a carry corrupt neighbouring lanes.
        ir = provider_ir()
        self.assertNotIn("call ", ir)
        self.assertIn("mul i64 %value64, 72340172838076673", ir)


if __name__ == "__main__":
    unittest.main(verbosity=2)
