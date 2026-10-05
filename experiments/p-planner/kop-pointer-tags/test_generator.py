#!/usr/bin/env python3
"""Exercise MC-derived native ABI and prevent accidental pointer-bit mutation."""
import ctypes
import json
import mmap
from pathlib import Path
import random
import sys
import unittest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / 'tools/componentizer/plan'))
from pointer_tag_koperation import MASKS, header, recipe
from opcode_koperation import decoded_mc_instruction


class GeneratorTest(unittest.TestCase):
    def test_native_pair_semantics(self):
        randomizer = random.Random(913)
        for mask in MASKS:
            row = recipe(mask)
            instruction = row['instructions'][2]
            self.assertEqual(decoded_mc_instruction(bytes.fromhex(instruction['encoding'])),
                             'AND64ri8')
            code = bytes.fromhex(row['native']) + b'\xc3'
            page = mmap.mmap(-1, mmap.PAGESIZE,
                             prot=mmap.PROT_READ | mmap.PROT_WRITE | mmap.PROT_EXEC)
            page.write(code)
            address = ctypes.addressof(ctypes.c_char.from_buffer(page))
            function = ctypes.CFUNCTYPE(ctypes.c_uint64, ctypes.c_uint64,
                                       ctypes.c_uint64, ctypes.POINTER(ctypes.c_uint64))(address)
            # Unaligned and scalar numerical addresses must remain unchanged:
            # the descriptor itself never masks the pointer or adds trust.
            for pointer in [0, 1, 3, 7, 0x1234, address, address + 1]:
                for flags in [0, (1 << 64) - 1, *[randomizer.getrandbits(64) for _ in range(16)]]:
                    output = ctypes.c_uint64(0xfeed)
                    self.assertEqual(function(pointer, flags, ctypes.byref(output)), pointer)
                    self.assertEqual(output.value, flags & mask)
            del function
            page.close()

    def test_generated_kernel_and_manifest(self):
        rows = [recipe(mask) for mask in MASKS]
        self.assertEqual(header(rows), (ROOT / 'kernel/kernel/ebpfos/pointer_tag.generated.h').read_text())
        self.assertEqual(rows, json.loads(Path(__file__).with_name('recipes.json').read_text()))

    def test_unreviewed_payload(self):
        for mask in [0, 2, 5, -1, 255]:
            with self.assertRaises(ValueError):
                recipe(mask)


if __name__ == '__main__':
    unittest.main()
