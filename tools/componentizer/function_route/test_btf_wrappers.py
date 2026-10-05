#!/usr/bin/env python3
"""BTF spelling regressions from the unified cohort's real-entry failures."""
import subprocess
import tempfile
import unittest
from pathlib import Path

from entry import build_entry
from generate import generate, signature, type_name


class BTFWrapperTest(unittest.TestCase):
    def setUp(self):
        self.types = {
            1: ['INT', 'unsigned long', 'size=8 bits_offset=0 nr_bits=64 encoding=(none)', []],
            2: ['ARRAY', '(anon)', 'type_id=1 index_type_id=1 nr_elems=1', []],
            3: ['TYPEDEF', 'word_array', 'type_id=2', []],
            4: ['CONST', '(anon)', 'type_id=3', []],
            5: ['STRUCT', 'wrapper', 'size=8 vlen=1', [('bits', 4, 0)]],
            6: ['FUNC_PROTO', '(anon)', 'ret_type_id=5 vlen=1', [('value', 5)]],
            7: ['FUNC', 'target', 'type_id=6 linkage=global', []],
        }

    def test_single_array_matches_native_integer_register_abi(self):
        ret, args = signature(self.types, 'target')
        self.assertEqual((ret, args), ('u64', ['u64']))
        self.assertIn('stub_0(u64 a0)', generate(self.types, ['target']))
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'wrapper.c'
            source.write_text('typedef unsigned long word_array[1];\n'
                              'struct wrapper { word_array bits; };\n'
                              'struct wrapper target(struct wrapper value) {\n'
                              ' value.bits[0] ^= 0x1234; return value; }\n')
            ir = subprocess.check_output(['clang', '-target', 'x86_64-linux-gnu',
                                          '-O2', '-S', '-emit-llvm', source,
                                          '-o', '-'], text=True)
            entry = build_entry(ir, 'target', ret, args)
            self.assertIn('call i64 @target(i64 %v0)', entry)
            assembly = Path(directory) / 'entry.ll'
            assembly.write_text(entry)
            subprocess.run(['llvm-as', assembly, '-o', Path(directory) / 'entry.bc'],
                           check=True)
        with self.assertRaisesRegex(ValueError, 'BTF argument 0'):
            build_entry('define i64 @target(i32 %v) {\n ret i64 0\n}\n',
                        'target', ret, args)

    def test_array_extent_and_complete_wrapper_layout_are_required(self):
        for attrs, member, size in (
                ('type_id=1 index_type_id=1 nr_elems=0', ('bits', 4, 0), 8),
                ('type_id=1 index_type_id=1 nr_elems=2', ('bits', 4, 0), 8),
                ('type_id=1 index_type_id=1 nr_elems=1', ('bits', 4, 32), 8),
                ('type_id=1 index_type_id=1 nr_elems=1', ('bits', 4, 0), 4)):
            self.types[2][2] = attrs
            self.types[5][2] = f'size={size} vlen=1'
            self.types[5][3] = [member]
            with self.subTest(attrs=attrs, member=member, size=size):
                with self.assertRaises(ValueError):
                    signature(self.types, 'target')
        # A bare array or pointer-to-array is not a scalar wrapper.
        with self.assertRaisesRegex(ValueError, 'ARRAY'):
            type_name(self.types, 2, set())
        self.types[8] = ['PTR', '(anon)', 'type_id=2', []]
        with self.assertRaisesRegex(ValueError, 'ARRAY'):
            type_name(self.types, 8, set())

    def test_callback_typedef_keeps_opaque_pointer_abi(self):
        self.types.update({
            8: ['TYPEDEF', 'callback', 'type_id=6', []],
            9: ['CONST', '(anon)', 'type_id=8', []],
            10: ['PTR', '(anon)', 'type_id=9', []],
        })
        self.types[6][2] = 'ret_type_id=1 vlen=1'
        self.types[6][3] = [('callback', 10)]
        self.assertEqual(signature(self.types, 'target'), ('u64', ['void *']))
        declarations = set()
        self.assertEqual(type_name(self.types, 10, declarations), 'void *')
        self.assertEqual(declarations, set())
        self.assertIn('stub_0(void * a0)', generate(self.types, ['target']))
        with self.assertRaisesRegex(ValueError, 'FUNC_PROTO'):
            type_name(self.types, 6, set())


if __name__ == '__main__':
    unittest.main()
