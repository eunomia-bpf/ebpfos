#!/usr/bin/env python3
"""Guard against routing a BTF name to the wrong lowered source body."""

import ctypes
import subprocess
import tempfile
import unittest
from pathlib import Path

from entry import build_arg_helper, build_entry, export_source_body, inline_source
from output_contract import contract, scalar_inout_contract, word_array_inout_contract
from generate import arg_word_kfunc, generate, signature, tagged_pointer_args
from pointer_refinement import refinements
from identity_contract import contract as identity_contract
from field_contract import contract as field_contract, stage_store


class SourcePrototypeTest(unittest.TestCase):
    def test_promoted_local_definition_is_valid_for_bpf_import_pass(self):
        ir = 'define internal fastcc i32 @target() {\n ret i32 0\n}\n'
        self.assertIn('define dso_local fastcc i32 @target()',
                      export_source_body(ir, 'target'))

    def test_btf_type_tag_keeps_pointer_call_abi(self):
        btf = {
            1: ['STRUCT', 'task_struct', 'size=8 vlen=0', []],
            2: ['TYPE_TAG', 'user', 'type_id=1', []],
            3: ['PTR', '', 'type_id=2', []],
            4: ['FUNC_PROTO', '', 'ret_type_id=0 vlen=1', [('task', 3)]],
            5: ['FUNC', 'target', 'type_id=4 linkage=global', []],
        }
        self.assertEqual(signature(btf, 'target'), ('void', ['void *']))
        self.assertEqual(tagged_pointer_args(btf, 'target'), {0})
        self.assertIn('stub_0(void * a0)', generate(btf, ['target']))
        btf[6] = ['PTR', '', 'type_id=1', []]
        btf[7] = ['TYPE_TAG', 'rcu', 'type_id=6', []]
        btf[8] = ['FUNC_PROTO', '', 'ret_type_id=7 vlen=0', []]
        btf[9] = ['FUNC', 'tagged_result', 'type_id=8 linkage=global', []]
        self.assertEqual(signature(btf, 'tagged_result'), ('void *', []))

    def test_boolean_argument_uses_llvm_i1_at_source_call(self):
        ir = ('define i32 @target(ptr %p, i1 %flag) {\n'
              ' %v = zext i1 %flag to i32\n'
              ' ret i32 %v\n}\n')
        entry = build_entry(ir, 'target', 's32', ['struct vm_area_struct *', 'u8'])
        self.assertIn('declare i32 @target(ptr, i1)', entry)
        self.assertIn('trunc i64 %v1 to i1', entry)
        self.assertIn('call i32 @target(ptr null, i1 %a1)', entry)
        with self.assertRaisesRegex(ValueError, 'BTF argument 0'):
            build_entry(ir, 'target', 's32', ['u32', 'u8'])

    def test_six_argument_boolean_source_uses_inlinable_llvm_abi(self):
        ir = ('define i1 @target(ptr %p, i32 %a, i64 %b, i32 %c, '
              'i32 %d, i64 %e) local_unnamed_addr #1 {\n'
              ' ret i1 true\n}\nattributes #1 = { nounwind }\n')
        args = ['struct zone *', 'u32', 'u64', 's32', 'u32', 's64']
        entry = build_entry(ir, 'target', 'u8', args)
        self.assertIn('declare i1 @target(', entry)
        self.assertIn('%result = call i1 @target(', entry)
        self.assertIn('%return = zext i1 %result to i64', entry)
        marked = inline_source(ir, 'target')
        self.assertIn('local_unnamed_addr alwaysinline #1', marked)

    def test_two_register_struct_argument_and_result(self):
        btf = {
            1: ['INT', 'long', 'size=8 bits_offset=0 nr_bits=64 encoding=SIGNED', []],
            2: ['STRUCT', 'pair', 'size=16 vlen=2',
                [('first', 1, 0), ('second', 1, 64)]],
            3: ['STRUCT', 'inode', 'size=8 vlen=1', [('value', 1, 0)]],
            4: ['PTR', '', 'type_id=3', []],
            5: ['FUNC_PROTO', '', 'ret_type_id=2 vlen=2', [('pair', 2), ('inode', 4)]],
            6: ['FUNC', 'target', 'type_id=5 linkage=global', []],
        }
        ret, args = signature(btf, 'target')
        self.assertEqual((ret, args), ('struct ebpfos_route_pair64',
                                      ['u64', 'u64', 'struct inode *']))
        ir = ('define { i64, i64 } @target(i64 %first, i64 %second, ptr %inode) {\n'
              ' %a = insertvalue { i64, i64 } poison, i64 %first, 0\n'
              ' %b = insertvalue { i64, i64 } %a, i64 %second, 1\n'
              ' ret { i64, i64 } %b\n}\n')
        entry = build_entry(ir, 'target', ret, args)
        self.assertIn('call { i64, i64 } @target(i64 %v0, i64 %v1, ptr null)', entry)
        self.assertIn('extractvalue { i64, i64 } %result, 1', entry)
        self.assertIn('ebpfos_function_writeback_1', entry)
        helper = build_arg_helper('target', ret, args)
        self.assertIn('ebpfos_function_writeback_1', helper)
        stub = generate(btf, ['target'])
        self.assertIn('args, 10, 16, &result', stub)
        self.assertIn('return pair_result;', stub)
        btf[2][3][1] = ('second', 1, 32)
        with self.assertRaisesRegex(ValueError, 'by-value STRUCT'):
            signature(btf, 'target')

    def test_single_integer_member_by_value_uses_scalar_register(self):
        btf = {
            1: ['INT', 'unsigned int', 'size=4 bits_offset=0 nr_bits=32 encoding=(none)', []],
            2: ['STRUCT', '(anon)', 'size=4 vlen=1', [('value', 1, 0)]],
            3: ['TYPEDEF', 'wrapped', 'type_id=2', []],
            4: ['FUNC_PROTO', '', 'ret_type_id=1 vlen=1', [('arg', 3)]],
            5: ['FUNC', 'target', 'type_id=4 linkage=global', []],
        }
        self.assertEqual(signature(btf, 'target'), ('u32', ['u32']))
        self.assertIn('stub_0(u32 a0)', generate(btf, ['target']))
        btf[2][2] = 'size=8 vlen=1'
        with self.assertRaisesRegex(ValueError, 'by-value STRUCT'):
            signature(btf, 'target')

    def test_one_register_pointer_union_uses_opaque_pointer(self):
        btf = {
            1: ['STRUCT', 'page', 'size=8 vlen=0', []],
            2: ['PTR', '', 'type_id=1', []],
            3: ['UNION', '(anon)', 'size=8 vlen=2',
                [('page', 2, 0), ('folio', 2, 0)]],
            4: ['FUNC_PROTO', '', 'ret_type_id=0 vlen=1', [('arg', 3)]],
            5: ['FUNC', 'target', 'type_id=4 linkage=global', []],
            6: ['INT', 'long', 'size=8 bits_offset=0 nr_bits=64 encoding=SIGNED', []],
        }
        self.assertEqual(signature(btf, 'target'), ('void', ['void *']))
        self.assertIn('stub_0(void * a0)', generate(btf, ['target']))
        btf[7] = ['STRUCT', 'wrapped_pointer', 'size=8 vlen=1',
                  [('choice', 3, 0)]]
        btf[4][3] = [('arg', 7)]
        self.assertEqual(signature(btf, 'target'), ('void', ['void *']))
        btf[8] = ['FWD', 'opaque_page', 'fwd_kind=struct', []]
        btf[9] = ['PTR', '', 'type_id=8', []]
        btf[3][3][1] = ('folio', 9, 0)
        self.assertEqual(signature(btf, 'target'), ('void', ['void *']))
        btf[3][3][1] = ('scalar', 6, 0)
        with self.assertRaisesRegex(ValueError, 'by-value UNION'):
            signature(btf, 'target')

    def test_single_typed_field_store_stages_through_route(self):
        btf = {
            1: ['INT', 'long', 'size=8 bits_offset=0 nr_bits=64 encoding=SIGNED', []],
            2: ['STRUCT', 'sample', 'size=24 vlen=2',
                [('first', 1, 0), ('second', 1, 128)]],
            3: ['PTR', '', 'type_id=2', []],
            4: ['FUNC_PROTO', '', 'ret_type_id=1 vlen=1', [('a', 3)]],
            5: ['FUNC', 'target', 'type_id=4 linkage=static', []],
        }
        ir = ('%struct.sample = type { i64, i64, i64 }\n'
              'define i64 @target(ptr nocapture %a) {\n'
              ' %p = getelementptr inbounds %struct.sample, ptr %a, i64 0, i32 1\n'
              ' %v = load i64, ptr %p\n'
              ' %q = getelementptr inbounds %struct.sample, ptr %a, i64 0, i32 1\n'
              ' store i64 %v, ptr %q, align 8\n'
              ' ret i64 %v\n}\n')
        field = field_contract(ir, 'target', btf)
        self.assertEqual(field, [0, 16, 8])
        self.assertIn('call void @ebpfos_function_field_writeback(i64 %v)',
                      stage_store(ir, 'target', field))
        self.assertIn('ebpfos_function_route_call_field',
                      generate(btf, ['target'], field_contracts={'target': field}))
        self.assertIn('ebpfos_function_field_writeback',
                      build_arg_helper('target', 's64', ['struct sample *'],
                                       field_contract=field))
        twice = ir.replace(' ret i64 %v', ' store i64 7, ptr %q\n ret i64 %v')
        self.assertEqual(field_contract(twice, 'target', btf), field)
        self.assertEqual(stage_store(twice, 'target', field).count(
            'call void @ebpfos_function_field_writeback'), 2)
        duplicate = dict(btf)
        duplicate[6] = ['STRUCT', 'sample', 'size=24 vlen=2',
                        [('first', 3, 0), ('second', 1, 128)]]
        self.assertEqual(field_contract(twice, 'target', duplicate), field)
        duplicate[6] = ['STRUCT', 'sample', 'size=24 vlen=2',
                        [('first', 3, 0), ('second', 1, 64)]]
        self.assertIsNone(field_contract(twice, 'target', duplicate))
        self.assertIsNone(field_contract(ir.replace(' ret i64 %v',
                                                  ' %later = load i64, ptr %q\n ret i64 %v'),
                                          'target', btf))
        self.assertIsNone(field_contract(ir.replace(' ret i64 %v',
                                                  ' store i64 0, ptr %p\n ret i64 %v'),
                                          'target', btf))
        self.assertIsNone(field_contract(ir.replace(' ret i64 %v',
                                                  ' store ptr null, ptr %p\n ret i64 %v'),
                                          'target', btf))
        self.assertIsNone(field_contract(ir.replace(' ret i64 %v',
                                                  ' call void asm sideeffect "", ""()\n ret i64 %v'),
                                          'target', btf))
        barrier = ir.replace(' ret i64 %v',
                             ' call void asm sideeffect "", "~{memory}"()\n ret i64 %v')
        self.assertEqual(field_contract(barrier, 'target', btf), field)
        self.assertIsNone(field_contract(ir.replace(' ret i64 %v',
                                                  ' call void asm sideeffect "nop", "~{memory}"()\n ret i64 %v'),
                                          'target', btf))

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

    def test_nullable_entry_distinguishes_null_from_failed_lookup(self):
        # Execute the generated entry: a failed lookup must not silently
        # turn a nonzero argument into a source-level null argument.
        ir = ('define i32 @target(ptr %arg) {\n'
              ' %isnull = icmp eq ptr %arg, null\n'
              ' br i1 %isnull, label %empty, label %read\n'
              'empty:\n ret i32 42\n'
              'read:\n %v = load i32, ptr %arg\n ret i32 %v\n}\n')
        entry = build_entry(ir, 'target', 's32', ['s32 *'])
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            (work / 'entry.ll').write_text(entry)
            (work / 'source.ll').write_text(ir)
            (work / 'helpers.c').write_text('''
                void *lookup;
                unsigned long output;
                void *ebpfos_function_arg_0(unsigned long token) { return lookup; }
                void ebpfos_function_output(unsigned long token, unsigned long value)
                { output = value; }
            ''')
            subprocess.run(['clang', '-target', 'x86_64-unknown-linux-gnu',
                            '-Wno-override-module', '-O2', '-shared', '-fPIC',
                            str(work / 'entry.ll'), str(work / 'source.ll'),
                            str(work / 'helpers.c'), '-o', str(work / 'entry.so')],
                           check=True, capture_output=True)
            library = ctypes.CDLL(str(work / 'entry.so'))
            call = library.ebpfos_function_entry
            call.argtypes = [ctypes.POINTER(ctypes.c_uint64)]
            call.restype = ctypes.c_int
            lookup = ctypes.c_void_p.in_dll(library, 'lookup')
            output = ctypes.c_ulong.in_dll(library, 'output')
            ctx = (ctypes.c_uint64 * 12)()
            ctx[11] = 123
            self.assertEqual(call(ctx), 0)
            self.assertEqual(output.value, 42)
            value = ctypes.c_int32(97)
            ctx[0] = ctypes.addressof(value)
            output.value = 999
            self.assertEqual(call(ctx), 1)
            self.assertEqual(output.value, 999)
            lookup.value = ctypes.addressof(value)
            self.assertEqual(call(ctx), 0)
            self.assertEqual(output.value, 97)

    def test_source_checked_write_pointer_reaches_verifier(self):
        ir = ('define void @target(ptr %arg) #1 {\n'
              ' %isnull = icmp eq ptr %arg, null\n'
              ' br i1 %isnull, label %done, label %write\n'
              'write:\n store i32 1, ptr %arg\n br label %done\n'
              'done:\n ret void\n}\nattributes #1 = { memory(readwrite) }')
        entry = build_entry(ir, 'target', 'void', ['struct x *'],
                            nullable_checked_pointers=True)
        self.assertNotIn('%nonnull0', entry)

    def test_scalar_inout_requires_no_other_effects(self):
        btf = {1: ['INT', 'unsigned int', 'size=4 encoding=(none)', []],
               2: ['PTR', '', 'type_id=1', []],
               3: ['FUNC_PROTO', '', 'ret_type_id=1 vlen=1', [('arg', 2)]],
               4: ['FUNC', 'target', 'type_id=3 linkage=global', []]}
        ir = ('define i32 @target(ptr nocapture %arg) {\n'
              ' %old = load i32, ptr %arg\n'
              ' %new = add i32 %old, 1\n'
              ' store i32 %new, ptr %arg\n'
              ' ret i32 %new\n}\n')
        output = scalar_inout_contract(ir, 'target', btf)
        self.assertEqual(output, [0, 4, 'copyin'])
        entry = build_entry(ir, 'target', 'u32', ['u32 *'], output_contract=output)
        self.assertIn('%outbuf = alloca i32', entry)
        self.assertIn('call ptr @ebpfos_function_arg_0', entry)
        self.assertIn('call void @ebpfos_function_writeback_0', entry)
        self.assertIsNone(scalar_inout_contract(
            ir.replace(' ret i32 %new', ' call void @effect()\n ret i32 %new'),
            'target', btf))

    def test_word_array_copyin_requires_complete_bounded_span(self):
        btf = {1: ['INT', 'unsigned long long', 'size=8 encoding=(none)', []],
               2: ['PTR', '', 'type_id=1', []],
               3: ['FUNC_PROTO', '', 'ret_type_id=0 vlen=2', [('arg', 2), ('seed', 1)]],
               4: ['FUNC', 'target', 'type_id=3 linkage=global', []]}
        ir = ('define void @target(ptr nocapture %arg, i64 %seed) {\n'
              ' %next = getelementptr i64, ptr %arg, i64 1\n'
              ' %old0 = load i64, ptr %arg\n'
              ' %old1 = load i64, ptr %next\n'
              ' %new = call i64 @llvm.fshl.i64(i64 %old1, i64 %old1, i64 13)\n'
              ' store i64 %new, ptr %arg\n'
              ' store i64 %seed, ptr %next\n'
              ' ret void\n}\n')
        output = word_array_inout_contract(ir, 'target', btf)
        self.assertEqual(output, [0, 16, 'copyin_words'])
        entry = build_entry(ir, 'target', 'void', ['u64 *', 'u64'],
                            output_contract=output)
        self.assertIn('call ptr @ebpfos_function_arg_0_word1', entry)
        self.assertIn('call void @ebpfos_function_writeback_1', entry)
        stubs = generate(None, ['target'], {'target': ['void', ['u64 *', 'u64']]},
                         output_contracts={'target': output})
        self.assertIn(arg_word_kfunc('target', 0, 1), stubs)
        self.assertIn('ebpfos_function_route_call_inout', stubs)
        self.assertIsNone(word_array_inout_contract(
            ir.replace(' ret void', ' store i64 %seed, ptr @other\n ret void'),
            'target', btf))
        self.assertIsNone(word_array_inout_contract(
            ir.replace(' ret void', ' call void @effect()\n ret void'),
            'target', btf))

    def test_readonly_void_pointer_refines_to_unique_btf_struct(self):
        btf = {1: ['STRUCT', 'item', 'size=16 vlen=1', [('value', 3, 64)]],
               2: ['PTR', '', 'type_id=0', []],
               3: ['INT', 'unsigned long long', 'size=8 encoding=(none)', []],
               4: ['FUNC_PROTO', '', 'ret_type_id=3 vlen=1', [('arg', 2)]],
               5: ['FUNC', 'target', 'type_id=4 linkage=global', []]}
        ir = ('define i64 @target(ptr nocapture readonly %arg) {\n'
              ' %field = getelementptr inbounds %struct.item, ptr %arg, i64 0, i32 0\n'
              ' %value = load i64, ptr %field\n'
              ' ret i64 %value\n}\n')
        refined = refinements(ir, 'target', btf)
        self.assertEqual(refined, {'0': 'struct item *'})
        stubs = generate(None, ['target'], {'target': ['u64', ['void *']]},
                         pointer_refinements={'target': refined})
        self.assertIn('struct item * bpf_ebpfos_function_arg_', stubs)
        helper = build_arg_helper('target', 'u64', ['void *'], {0},
                                  pointer_refinements=refined)
        self.assertIn('extern struct item * bpf_ebpfos_function_arg_', helper)
        self.assertEqual(refinements(
            ir.replace('readonly ', ''), 'target', btf), {})
        self.assertEqual(refinements(
            ir.replace(' ret i64 %value', ' call void @escape(ptr %arg)\n ret i64 %value'),
            'target', btf), {})
        self.assertEqual(refinements(
            ir.replace(' ret i64 %value', ' call void @escape(ptr %field)\n ret i64 %value'),
            'target', btf), {})
        btf[6] = ['TYPE_TAG', 'user', 'type_id=2', []]
        btf[4][3] = [('arg', 6)]
        self.assertEqual(tagged_pointer_args(btf, 'target'), {0})
        self.assertEqual(refinements(ir, 'target', btf), {})
        with self.assertRaisesRegex(ValueError, 'tagged pointer'):
            generate(btf, ['target'], pointer_refinements={
                'target': {'0': 'struct item *'}})

    def test_nested_parameter_attributes_do_not_split_arguments(self):
        ir = ('define internal fastcc i32 @target('
              'ptr byval(%struct.x) %arg, i64 %n) {\n ret i32 0\n}')
        entry = build_entry(ir, 'target', 's32', ['struct x *', 'u64'])
        self.assertIn('define i32 @ebpfos_function_entry', entry)

    def test_complete_writeonly_struct_is_staged_before_commit(self):
        ir = ('define void @target(ptr nocapture writeonly %out, i64 %n) {\n'
              ' %left = add i64 %n, -1000000000\n'
              ' %right = add i64 %n, 1000000000\n'
              'done:\n'
              ' %field = getelementptr inbounds %struct.pair, ptr %out, i64 0, i32 1\n'
              ' store i64 %n, ptr %out, align 8\n'
              ' store i64 %n, ptr %field, align 8\n'
              ' ret void\n}\n')
        btf = {1: ['STRUCT', 'pair', 'size=16 vlen=2',
                   [('first', 3, 0), ('second', 3, 64)]],
               2: ['PTR', '', 'type_id=1', []],
               3: ['INT', 'long', 'size=8 encoding=SIGNED', []],
               4: ['FUNC_PROTO', '', 'ret_type_id=0 vlen=2',
                   [('out', 2), ('n', 3)]],
               5: ['FUNC', 'target', 'type_id=4 linkage=global', []]}
        output = contract(ir, 'target', btf)
        self.assertEqual(output, [0, 16, 4000000000])
        entry = build_entry(ir, 'target', 'void', ['struct pair *', 's64'],
                            output_contract=output)
        self.assertIn('%outbuf = alloca [2 x i64]', entry)
        self.assertIn('call void @target(ptr %outbuf, i64 %boundval1)', entry)
        self.assertIn('icmp sge i64 %boundval1, -4000000000', entry)
        self.assertIn('@ebpfos_function_writeback_1', entry)
        self.assertNotIn('@ebpfos_function_arg_0', entry)

    def test_partial_output_remains_ineligible(self):
        ir = ('define void @target(ptr nocapture writeonly %out, i64 %n) {\n'
              'done:\n store i64 %n, ptr %out, align 8\n ret void\n}\n')
        btf = {1: ['STRUCT', 'pair', 'size=16 vlen=2',
                   [('first', 3, 0), ('second', 3, 64)]],
               2: ['PTR', '', 'type_id=1', []],
               3: ['INT', 'long', 'size=8 encoding=SIGNED', []],
               4: ['FUNC_PROTO', '', 'ret_type_id=0 vlen=2',
                   [('out', 2), ('n', 3)]],
               5: ['FUNC', 'target', 'type_id=4 linkage=global', []]}
        self.assertIsNone(contract(ir, 'target', btf))

    def test_scalar_result_with_output_written_on_every_predecessor(self):
        ir = ('define i32 @target(i64 %a, ptr nocapture writeonly %out) {\n'
              'entry:\n br i1 true, label %yes, label %no\n'
              'yes:\n store i64 %a, ptr %out\n br label %done\n'
              'no:\n store i64 0, ptr %out\n br label %done\n'
              'done:\n ret i32 1\n}\n')
        btf = {1: ['INT', 'long', 'size=8 encoding=SIGNED', []],
               2: ['PTR', '', 'type_id=1', []],
               3: ['INT', 'int', 'size=4 encoding=SIGNED', []],
               4: ['FUNC_PROTO', '', 'ret_type_id=3 vlen=2',
                   [('a', 1), ('out', 2)]],
               5: ['FUNC', 'target', 'type_id=4 linkage=global', []]}
        output = contract(ir, 'target', btf)
        self.assertEqual(output, [1, 8])
        entry = build_entry(ir, 'target', 's32', ['s64', 's64 *'],
                            output_contract=output)
        self.assertIn('@ebpfos_function_writeback_0', entry)
        self.assertIn('@ebpfos_function_output', entry)

    def test_returned_void_pointer_uses_checked_identity_result(self):
        ir = ('define ptr @target(i32 %kind, ptr readnone returned %data) {\n'
              ' ret ptr %data\n}\n')
        btf = {1: ['STRUCT', 'item', 'size=8 vlen=1', []],
               2: ['PTR', '', 'type_id=1', []],
               3: ['PTR', '', 'type_id=0', []],
               4: ['INT', 'int', 'size=4 encoding=SIGNED', []],
               5: ['FUNC_PROTO', '', 'ret_type_id=2 vlen=2',
                   [('kind', 4), ('data', 3)]],
               6: ['FUNC', 'target', 'type_id=5 linkage=global', []]}
        self.assertEqual(identity_contract(ir, 'target', btf), 1)
        entry = build_entry(ir, 'target', 'struct item *', ['s32', 'void *'],
                            identity_result_arg=1)
        self.assertIn('ptr %result)', entry)
        self.assertIn('@ebpfos_function_result_identity', entry)
        self.assertNotIn('%nonnull1', entry)
        helper = build_arg_helper('target', 'struct item *', ['s32', 'void *'],
                                  {1}, identity_result_arg=1)
        self.assertIn('ebpfos_function_result_identity', helper)

    def test_identity_contract_rejects_computed_pointer(self):
        ir = ('define ptr @target(ptr readnone returned %data) {\n'
              ' %field = getelementptr i8, ptr %data, i64 8\n'
              ' ret ptr %field\n}\n')
        btf = {1: ['STRUCT', 'item', 'size=8 vlen=0', []],
               2: ['PTR', '', 'type_id=1', []],
               3: ['PTR', '', 'type_id=0', []],
               4: ['FUNC_PROTO', '', 'ret_type_id=2 vlen=1', [('data', 3)]],
               5: ['FUNC', 'target', 'type_id=4 linkage=global', []]}
        self.assertIsNone(identity_contract(ir, 'target', btf))


if __name__ == '__main__':
    unittest.main()
