#!/usr/bin/env python3
"""Byte-exact execution check for the provenance-preserving memcpy provider."""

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

SYMBOL = "ebpfos_test_memcpy_provider"


class MemcpySemanticBoundaries(unittest.TestCase):
    def test_disjoint_copy_preserves_bytes_and_canaries(self):
        ir = providers.memory_provider(SYMBOL, "llvm.memcpy.p0.p0.i64")
        self.assertNotIn("ptrtoint", ir)
        with tempfile.TemporaryDirectory(prefix="ebpfos-memcpy-") as directory:
            source = pathlib.Path(directory) / "provider.ll"
            library = pathlib.Path(directory) / "provider.so"
            source.write_text('source_filename = "ebpfos-memcpy-test"\n\n' + ir,
                              encoding="utf-8")
            subprocess.run(["/usr/bin/clang", "-shared", "-fPIC", "-O2",
                            str(source), "-o", str(library)], check=True,
                           capture_output=True, text=True)
            copy = ctypes.CDLL(str(library))[SYMBOL]
            copy.argtypes = [ctypes.c_void_p, ctypes.c_void_p,
                             ctypes.c_uint64, ctypes.c_bool]
            copy.restype = None
            for source_alignment in range(8):
                for destination_alignment in range(8):
                    for length in (0, 1, 7, 8, 31, 32, 63, 64, 255, 257):
                        src = ctypes.create_string_buffer(400)
                        dst = ctypes.create_string_buffer(400)
                        src_base, dst_base = ctypes.addressof(src), ctypes.addressof(dst)
                        src_offset = 8 + (-src_base % 8) + source_alignment
                        dst_offset = 8 + (-dst_base % 8) + destination_alignment
                        payload = bytes((i * 73 + 19) % 256 for i in range(length))
                        ctypes.memset(src_base, 0xA5, 400)
                        ctypes.memset(dst_base, 0xEE, 400)
                        ctypes.memmove(src_base + src_offset, payload, length)
                        source_before = ctypes.string_at(src_base, 400)
                        expected = bytearray(ctypes.string_at(dst_base, 400))
                        expected[dst_offset:dst_offset + length] = payload
                        copy(dst_base + dst_offset, src_base + src_offset,
                             length, False)
                        self.assertEqual(ctypes.string_at(dst_base, 400), expected)
                        self.assertEqual(ctypes.string_at(src_base, 400), source_before)


if __name__ == "__main__":
    unittest.main()
