#!/usr/bin/env python3
"""Guard against routing a BTF name to the wrong lowered source body."""

import unittest

from entry import build_arg_helper, build_entry


class SourcePrototypeTest(unittest.TestCase):
    def test_btf_argument_count_must_match_source(self):
        ir = 'define internal fastcc i32 @target(ptr %argv) {\n ret i32 0\n}'
        with self.assertRaisesRegex(ValueError, 'BTF has 2 arguments'):
            build_entry(ir, 'target', 's32', ['struct x *', 's32'])

    def test_matching_weak_source_is_allowed(self):
        ir = ('define weak hidden void @target(ptr %a) {\n'
              ' call void @llvm.dbg.value(metadata ptr %a, metadata !1, metadata !2)\n'
              ' ret void\n}')
        needed = set()
        entry = build_entry(ir, 'target', 'void', ['struct x *'], needed)
        self.assertIn('define i32 @ebpfos_function_entry', entry)
        self.assertIn('call void @target(ptr null)', entry)
        self.assertNotIn('@ebpfos_function_arg_0', entry)
        self.assertEqual(needed, set())

    def test_live_pointer_argument_keeps_typed_accessor_and_fallback(self):
        ir = 'define i32 @target(ptr %a) {\n %v = load i32, ptr %a\n ret i32 %v\n}'
        needed = set()
        entry = build_entry(ir, 'target', 's32', ['struct x *'], needed)
        self.assertIn('call ptr @ebpfos_function_arg_0', entry)
        self.assertIn('label %fallback', entry)
        self.assertEqual(needed, {0})

    def test_only_used_pointer_gets_a_typed_helper(self):
        ir = ('define void @target(ptr %unused, ptr %used) {\n'
              ' %v = load i32, ptr %used\n ret void\n}')
        needed = set()
        entry = build_entry(ir, 'target', 'void', ['struct x *', 'struct y *'],
                            needed)
        helper = build_arg_helper('target', 'void',
                                  ['struct x *', 'struct y *'], needed)
        self.assertIn('call void @target(ptr null, ptr %a1)', entry)
        self.assertNotIn('ebpfos_function_arg_0', helper)
        self.assertIn('ebpfos_function_arg_1', helper)

    def test_nested_parameter_attributes_do_not_split_arguments(self):
        ir = ('define internal fastcc i32 @target('
              'ptr byval(%struct.x) %arg, i64 %n) {\n ret i32 0\n}')
        entry = build_entry(ir, 'target', 's32', ['struct x *', 'u64'])
        self.assertIn('define i32 @ebpfos_function_entry', entry)


if __name__ == '__main__':
    unittest.main()
