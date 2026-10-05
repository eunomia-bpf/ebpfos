#!/usr/bin/env python3
"""Preserve BTF bitfield spans when spelling a native integer register."""
import subprocess
import tempfile
import unittest
from pathlib import Path

from entry import build_entry
from generate import generate, parse_btf, signature


BTF = """[1] INT 'unsigned int' size=4 bits_offset=0 nr_bits=32 encoding=(none)
[2] STRUCT 'flags' size=4 vlen=2
    'first' type_id=1 bits_offset=0 bitfield_size=16
    'second' type_id=1 bits_offset=16 bitfield_size=1
[3] FUNC_PROTO '(anon)' ret_type_id=2 vlen=1
    'value' type_id=2
[4] FUNC 'target' type_id=3 linkage=global
"""


class BTFBitfieldTest(unittest.TestCase):
    def test_native_bitfield_register_and_real_source_agree(self):
        types = parse_btf(BTF)
        self.assertEqual(types.bitfields, {(2, 0): 16, (2, 1): 1})
        self.assertEqual(types[2][3], [('first', 1, 0), ('second', 1, 16)])
        ret, args = signature(types, 'target')
        self.assertEqual((ret, args), ('u32', ['u32']))
        self.assertIn('stub_0(u32 a0)', generate(types, ['target']))
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'flags.c'
            source.write_text('struct flags { unsigned first:16; unsigned second:1; };\n'
                              'struct flags target(struct flags value) {\n'
                              ' value.second ^= 1; return value; }\n')
            ir = subprocess.check_output(['clang', '-target', 'x86_64-linux-gnu',
                                          '-O2', '-S', '-emit-llvm', source,
                                          '-o', '-'], text=True)
            entry = build_entry(ir, 'target', ret, args)
            self.assertIn('call i32 @target(i32 %a0)', entry)
            assembly = Path(directory) / 'entry.ll'
            assembly.write_text(entry)
            subprocess.run(['llvm-as', assembly, '-o', Path(directory) / 'entry.bc'],
                           check=True)
        with self.assertRaisesRegex(ValueError, 'BTF return'):
            build_entry('define i64 @target(i32 %v) {\n ret i64 0\n}\n',
                        'target', ret, args)

    def test_missing_overlapping_or_invalid_spans_cannot_infer_a_register(self):
        for text in (
                BTF.replace('bitfield_size=16', 'bitfield_size=33'),
                BTF.replace('bits_offset=16', 'bits_offset=8'),
                BTF.replace('bits_offset=16', 'bits_offset=32'),
                BTF.replace('bitfield_size=1\n', 'bitfield_size=0\n'),
                BTF.replace(' bitfield_size=16', '').replace(' bitfield_size=1', ''),
                BTF.replace('size=4 vlen=2', 'size=8 vlen=2'),
                BTF.replace('size=4 vlen=2', 'size=16 vlen=2'),
                BTF.replace('nr_bits=32', 'nr_bits=16'),
                BTF.replace("INT 'unsigned int'", "FLOAT 'float'")):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    signature(parse_btf(text), 'target')
        # Losing the member widths must not silently reinterpret them as INTs.
        with self.assertRaisesRegex(ValueError, 'by-value STRUCT'):
            signature(dict(parse_btf(BTF)), 'target')

    def test_typedef_members_and_naturally_aligned_integer_fields(self):
        text = BTF.replace('type_id=1 bits_offset', 'type_id=5 bits_offset')
        text += "[5] TYPEDEF 'word' type_id=6\n[6] CONST '(anon)' type_id=1\n"
        self.assertEqual(signature(parse_btf(text), 'target'), ('u32', ['u32']))
        text = BTF.replace('size=4 vlen=2', 'size=8 vlen=2')
        text = text.replace(' bitfield_size=16', '').replace(' bitfield_size=1', '')
        text = text.replace('bits_offset=16', 'bits_offset=32')
        self.assertEqual(signature(parse_btf(text), 'target'), ('u64', ['u64']))
        # A packed unaligned ordinary field has a different native ABI.
        with self.assertRaises(ValueError):
            signature(parse_btf(text.replace('bits_offset=32', 'bits_offset=16')), 'target')


if __name__ == '__main__':
    unittest.main()
