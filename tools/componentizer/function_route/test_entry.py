#!/usr/bin/env python3
"""Guard against routing a BTF name to the wrong lowered source body."""

import unittest

from entry import build_entry


class SourcePrototypeTest(unittest.TestCase):
    def test_btf_argument_count_must_match_source(self):
        ir = 'define internal fastcc i32 @target(ptr %argv) {\n ret i32 0\n}'
        with self.assertRaisesRegex(ValueError, 'BTF has 2 arguments'):
            build_entry(ir, 'target', 's32', ['struct x *', 's32'])

    def test_matching_weak_source_is_allowed(self):
        ir = 'define weak hidden void @target(ptr %a) {\n ret void\n}'
        entry = build_entry(ir, 'target', 'void', ['struct x *'])
        self.assertIn('define i32 @ebpfos_function_entry', entry)

    def test_nested_parameter_attributes_do_not_split_arguments(self):
        ir = ('define internal fastcc i32 @target('
              'ptr byval(%struct.x) %arg, i64 %n) {\n ret i32 0\n}')
        entry = build_entry(ir, 'target', 's32', ['struct x *', 'u64'])
        self.assertIn('define i32 @ebpfos_function_entry', entry)


if __name__ == '__main__':
    unittest.main()
