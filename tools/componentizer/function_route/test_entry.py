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

    def test_source_checked_null_pointer_can_reach_source(self):
        ir = ('define i32 @target(ptr %file, ptr %pos) #1 {\n'
              ' %f = load i32, ptr %file\n'
              ' %isnull = icmp eq ptr %pos, null\n'
              ' br i1 %isnull, label %done, label %read\n'
              'read:\n %v = load i64, ptr %pos\n br label %done\n'
              'done:\n %result = phi i32 [ 0, %0 ], [ 1, %read ]\n'
              ' ret i32 %result\n}\nattributes #1 = { memory(read) }')
        entry = build_entry(ir, 'target', 's32', ['struct file *', 's64 *'],
                            nullable_checked_pointers=True)
        self.assertIn('call ptr @ebpfos_function_arg_1', entry)
        self.assertNotIn('%nonnull1', entry)
        self.assertIn('%nonnull0', entry)

    def test_no_source_null_check_retains_fallback(self):
        ir = 'define i32 @target(ptr %arg) {\n %v = load i32, ptr %arg\n ret i32 %v\n}'
        entry = build_entry(ir, 'target', 's32', ['struct x *'],
                            nullable_checked_pointers=True)
        self.assertIn('%nonnull0', entry)

    def test_writing_source_does_not_use_nullable_variant(self):
        ir = ('define void @target(ptr %arg) #1 {\n'
              ' %isnull = icmp eq ptr %arg, null\n'
              ' br i1 %isnull, label %done, label %write\n'
              'write:\n store i32 1, ptr %arg\n br label %done\n'
              'done:\n ret void\n}\nattributes #1 = { memory(readwrite) }')
        entry = build_entry(ir, 'target', 'void', ['struct x *'],
                            nullable_checked_pointers=True)
        self.assertIn('%nonnull0', entry)

    def test_nested_parameter_attributes_do_not_split_arguments(self):
        ir = ('define internal fastcc i32 @target('
              'ptr byval(%struct.x) %arg, i64 %n) {\n ret i32 0\n}')
        entry = build_entry(ir, 'target', 's32', ['struct x *', 'u64'])
        self.assertIn('define i32 @ebpfos_function_entry', entry)


if __name__ == '__main__':
    unittest.main()
