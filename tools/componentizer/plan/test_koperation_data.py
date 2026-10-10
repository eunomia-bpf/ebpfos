#!/usr/bin/env python3
"""Orchestrate tests of the C++ MC encoder; Python produces no product data."""
import argparse
import csv
import ctypes
import json
import mmap
import os
from pathlib import Path
import random
import resource
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]


def generate(plugin, out, candidates=None, module='/dev/null', output=None):
    env = dict(os.environ, P_X86_KOP_DATA_OUT=str(out))
    env.pop('P_X86_KOP_CANDIDATES', None)
    if candidates:
        env['P_X86_KOP_CANDIDATES'] = str(candidates)
    return subprocess.run(['opt', '-load-pass-plugin=' + str(plugin),
                           '-passes=p-x86-koperation-data,verify',
                           *(['-S', '-o', str(output)] if output else ['-disable-output']),
                           str(module)],
                          env=env, capture_output=True, text=True)


class DataTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='kop-cxx-')
        cls.out = Path(cls.temp.name)
        result = generate(PLUGIN, cls.out, ROOT/'experiments/p-planner/kop-opcodes/candidates.json')
        if result.returncode:
            raise RuntimeError(result.stderr)
        with (cls.out/'opcode-manifest.tsv').open() as stream:
            cls.opcodes = {r['recipe_id']: r for r in csv.DictReader(stream, delimiter='\t')}

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_pinned_descriptor_compatibility(self):
        headers = list(self.out.glob('*.h'))
        self.assertTrue(headers)
        for header in headers:
            with self.subTest(header=header.name):
                # The generated-by comment changed; all C data must remain exact.
                expected = (ROOT/'kernel/kernel/ebpfos'/header.name).read_text().splitlines()
                actual = header.read_text().splitlines()
                self.assertEqual(actual[:1]+actual[2:], expected[:1]+expected[2:])

    def test_direct_mc_instruction_binding(self):
        with tempfile.TemporaryDirectory(prefix='kop-mc-api-') as temp:
            probe = Path(temp)/'mc-probe'
            flags = subprocess.check_output([
                'llvm-config', '--cxxflags', '--ldflags', '--libs',
                'core', 'passes', 'mc', 'mcparser', 'x86'], text=True).split()
            build = subprocess.run([
                'clang++', '-O2', str(ROOT/'tools/componentizer/plan/test_koperation_mc.cpp'),
                '-o', str(probe), *flags, '-Wl,-z,defs'], capture_output=True, text=True)
            self.assertEqual(build.returncode, 0, build.stderr)
            result = subprocess.run([str(probe)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('MCINST_BINDING_PASS reviewed=6 unreviewed=2 relocation_rejected=1',
                          result.stdout)
            self.assertIn('POINTER_TAG_MCINST_PASS reviewed=3 unreviewed=7 relocation_rejected=1',
                          result.stdout)

    def test_btf_bindings_come_from_the_mc_recipe_catalog(self):
        with (self.out/'btf-bindings.tsv').open() as stream:
            rows = {row['recipe_id']: row for row in csv.DictReader(stream, delimiter='\t')}
        self.assertEqual(set(rows), (set(self.opcodes)-{'PAUSE'}) | {'PTR_TAG_PARTS'})
        for ident, row in rows.items():
            if ident == 'PTR_TAG_PARTS':
                pointer_rows = json.loads((self.out/'pointer-tag-manifest.json').read_text())
                self.assertEqual(row['mc_opcode'], 'AND64ri8')
                self.assertEqual(row['encoding_hex'], ','.join(
                    recipe['instructions'][2]['encoding'] for recipe in pointer_rows))
                self.assertEqual(row['descriptor'], 'bpf_ebpfos_kop_ptr_tag_parts')
                self.assertEqual(row['operation'], 'ptr_tag_parts')
                self.assertEqual(row['service'], '-')
                self.assertEqual(row['abi'], 'void*(void*,u64,u64*)')
                continue
            recipe = self.opcodes[ident]
            self.assertEqual(row['mc_opcode'], recipe['mc_opcode'])
            self.assertEqual(row['encoding_hex'], recipe['instruction_hex'])
            self.assertEqual(row['descriptor'], recipe['kfunc_name'])
            self.assertEqual(row['abi'], recipe['kfunc_abi'])
        self.assertEqual(rows['CPUID']['abi'], 'u64(u32,u32,u64*)')
        self.assertEqual(rows['CLI']['service'], 'bpf_local_irq_save')
        for ident in ['POPF64', 'STI']:
            self.assertEqual(rows[ident]['service'], 'bpf_local_irq_restore')
        self.assertEqual(rows['MOV64rc']['operation'], 'read_cr3')

    def test_reused_directory_drops_unrequested_candidate_report(self):
        with tempfile.TemporaryDirectory(prefix='kop-reuse-') as temp:
            out = Path(temp)
            candidates = ROOT/'experiments/p-planner/kop-opcodes/candidates.json'
            unrelated = out/'retained.log'
            unrelated.write_text('keep other run output\n')
            for empty_env in (False, True):
                result = generate(PLUGIN, out, candidates)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertTrue((out/'candidate-opcodes.tsv').is_file())
                headers = {p.name: p.read_bytes() for p in out.glob('*.h')}
                if empty_env:
                    result = subprocess.run([
                        'opt', '-load-pass-plugin='+str(PLUGIN),
                        '-passes=p-x86-koperation-data,verify', '-disable-output', '/dev/null'],
                        env=dict(os.environ, P_X86_KOP_DATA_OUT=str(out),
                                 P_X86_KOP_CANDIDATES=''), capture_output=True, text=True)
                else:
                    result = generate(PLUGIN, out)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertFalse((out/'candidate-opcodes.tsv').exists())
                self.assertEqual(headers, {p.name: p.read_bytes() for p in out.glob('*.h')})
                self.assertEqual(unrelated.read_text(), 'keep other run output\n')

    def test_encoding_binds_control_register_and_scope(self):
        self.assertEqual(len(self.opcodes), 20)
        expected = {'MOV64rc': '0f20d8', 'READ_CR0': '0f20c0',
                    'READ_CR2': '0f20d0', 'READ_CR4': '0f20e0'}
        for name, encoding in expected.items():
            self.assertEqual(self.opcodes[name]['instruction_hex'], encoding)
        with (self.out/'candidate-opcodes.tsv').open() as stream:
            rows = {r['bound_assembly']:r for r in csv.DictReader(stream, delimiter='\t')}
        self.assertEqual(rows['mov %rax, %cr3']['source_requirement'], 'adjacent_CR3_read_value_only')
        self.assertEqual(rows['mov %rax, %cr3']['descriptor_status'], 'source_proof_required')
        for assembly in ['mov %rax, %cr4', 'invpcid (%rdi), %rax', 'invlpgb', 'tlbsync', 'rdpkru', 'wrpkru']:
            self.assertEqual(rows[assembly]['descriptor_status'], 'semantic_proof_needed')
        for assembly in ['cli', 'sti', 'pushfq', 'popfq']:
            self.assertEqual(rows[assembly]['descriptor_status'], 'source_proof_required')
        for row in rows.values():
            if row['source_kind'] == 'intrinsic':
                self.assertEqual(row['mc_opcode'], 'MOV64rr')
                self.assertEqual(row['descriptor_status'], 'semantic_proof_needed')
                self.assertEqual(row['source_requirement'], 'stack_ownership_and_continuation_proof')

    def test_source_bytes_and_fixups_cannot_borrow_a_descriptor(self):
        invalid = [
            {'source_form': '.byte 0x0f,0x01,0xff', 'bound_assembly': 'invlpgb'},
            {'source_form': '.byte 0x0f,0x01,0xfe,0x90', 'bound_assembly': 'invlpgb'},
            {'bound_assembly': 'movq target(%rip), %rax'},
            {'bound_assembly': 'cli; sti'},
        ]
        for row in invalid:
            with self.subTest(candidate=row):
                with tempfile.TemporaryDirectory(prefix='kop-invalid-') as temp:
                    out = Path(temp)
                    candidates = out/'candidates.json'
                    candidates.write_text(json.dumps([dict(family='test', **row)]))
                    self.assertNotEqual(generate(PLUGIN, out, candidates).returncode, 0)

    def test_pointer_pair_native_semantics(self):
        rows = json.loads((self.out/'pointer-tag-manifest.json').read_text())
        self.assertEqual(rows, json.loads((ROOT/'experiments/p-planner/kop-pointer-tags/recipes.json').read_text()))
        randomizer = random.Random(913)
        for row in rows:
            mask = row['mask']
            self.assertEqual(row['instructions'][2]['opcode'], 'AND64ri8')
            page = mmap.mmap(-1, mmap.PAGESIZE, prot=mmap.PROT_READ|mmap.PROT_WRITE|mmap.PROT_EXEC)
            page.write(bytes.fromhex(row['native'])+b'\xc3')
            address = ctypes.addressof(ctypes.c_char.from_buffer(page))
            function = ctypes.CFUNCTYPE(ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint64,
                                       ctypes.POINTER(ctypes.c_uint64))(address)
            for pointer in [0,1,3,7,0x1234,address,address+1]:
                for flags in [0,(1<<64)-1,*[randomizer.getrandbits(64) for _ in range(16)]]:
                    output = ctypes.c_uint64(0xfeed)
                    self.assertEqual(function(pointer,flags,ctypes.byref(output)),pointer)
                    self.assertEqual(output.value,flags&mask)
            del function
            page.close()

    def test_directives_cannot_disappear_from_source_encoding(self):
        directives = ['.zero 1', '.space 1', '.fill 1,1,0', '.org 4',
                      '.nops 1', '.uleb128 1', '.sleb128 1',
                      '.quad target', '.uleb128 target', '.sleb128 target']
        forms = [directive + '\nrdtsc' for directive in directives]
        forms += ['rdtsc\n.p2align 4', 'rdtsc\n.balign 16,0']
        for form in forms:
            with self.subTest(source=form):
                with tempfile.TemporaryDirectory(prefix='kop-directive-') as temp:
                    out = Path(temp)
                    candidates = out/'candidates.json'
                    candidates.write_text(json.dumps([dict(
                        family='test', source_form=form, bound_assembly='rdtsc')]))
                    result = generate(PLUGIN, out, candidates)
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn('unbound KOperation assembly', result.stderr)
        # Concrete integer/literal emission still decodes to an exact MCInst.
        for form in ['.byte 0x0f,0x31', '.short 0x310f', 'rdtsc']:
            with self.subTest(source=form):
                with tempfile.TemporaryDirectory(prefix='kop-literal-') as temp:
                    out = Path(temp)
                    candidates = out/'candidates.json'
                    candidates.write_text(json.dumps([dict(
                        family='test', source_form=form, bound_assembly='rdtsc')]))
                    result = generate(PLUGIN, out, candidates)
                    self.assertEqual(result.returncode, 0, result.stderr)

    def test_other_sections_cannot_borrow_a_text_opcode(self):
        invalid = ['.section .data\nrdtsc',
                   '.pushsection .data\nrdtsc\n.popsection',
                   '.pushsection .data\n.byte 0x0f,0x31\n.popsection',
                   '.pushsection .alternative,"ax"\nrdtsc\n.popsection',
                   '.subsection 1\nrdtsc']
        for form in [*invalid, '.text\nrdtsc', '.section .text\nrdtsc']:
            with self.subTest(source=form), tempfile.TemporaryDirectory(prefix='kop-section-') as temp:
                out = Path(temp)
                candidates = out/'candidates.json'
                candidates.write_text(json.dumps([dict(
                    family='test', source_form=form, bound_assembly='rdtsc')]))
                result = generate(PLUGIN, out, candidates)
                if form in invalid:
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn('unbound KOperation assembly', result.stderr)
                else:
                    self.assertEqual(result.returncode, 0, result.stderr)

    def test_explicit_relocations_cannot_borrow_a_concrete_opcode(self):
        forms = ['rdtsc\n.reloc 0, R_X86_64_16, target',
                 '.reloc 0, R_X86_64_16, target\nrdtsc',
                 '.byte 0x0f, 0x31\n.reloc 0, R_X86_64_16, target']
        for form in forms:
            with self.subTest(source=form), tempfile.TemporaryDirectory(prefix='kop-reloc-') as temp:
                out = Path(temp)
                candidates = out/'candidates.json'
                candidates.write_text(json.dumps([dict(
                    family='test', source_form=form, bound_assembly='rdtsc')]))
                result = generate(PLUGIN, out, candidates)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('unbound KOperation assembly', result.stderr)

    def test_candidate_report_preserves_multiline_fields(self):
        with tempfile.TemporaryDirectory(prefix='kop-report-') as temp:
            out = Path(temp)
            family = 'test\t"family"\nwith separators'
            source = '.text\n\trdtsc # "quoted comment"'
            assembly = '\trdtsc'
            candidates = out/'candidates.json'
            candidates.write_text(json.dumps([dict(
                family=family, source_form=source, bound_assembly=assembly)]))
            result = generate(PLUGIN, out, candidates)
            self.assertEqual(result.returncode, 0, result.stderr)
            with (out/'candidate-opcodes.tsv').open(newline='') as stream:
                rows = list(csv.DictReader(stream, delimiter='\t'))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]['family'], family)
            self.assertEqual(rows[0]['source_name'], source)
            self.assertEqual(rows[0]['bound_assembly'], assembly)
            self.assertEqual(rows[0]['mc_opcode'], 'RDTSC')
            self.assertEqual(rows[0]['encoding_hex'], '0f31')
            self.assertEqual(rows[0]['descriptor_status'], 'ready')

    def test_intrinsic_report_preserves_quoted_function_names(self):
        with tempfile.TemporaryDirectory(prefix='kop-report-ir-') as temp:
            out = Path(temp)
            module = out/'source.ll'
            module.write_text(r'''
target triple = "x86_64-pc-linux-gnu"
declare i64 @llvm.x86.rdtsc()
define i64 @"function\09\22\0Aname"() {
  %value = call i64 @llvm.x86.rdtsc()
  ret i64 %value
}
''')
            result = generate(PLUGIN, out, module=module)
            self.assertEqual(result.returncode, 0, result.stderr)
            with (out/'intrinsic-opcodes.tsv').open(newline='') as stream:
                rows = list(csv.DictReader(stream, delimiter='\t'))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]['function'], 'function\t"\nname')
            self.assertEqual(rows[0]['mc_opcode'], 'RDTSC')
            self.assertEqual(rows[0]['encoding_hex'], '0f31')

    def test_real_intrinsic_sites_use_mc_encodings_without_mutating_ir(self):
        source = '''
target triple = "x86_64-pc-linux-gnu"
declare i64 @llvm.x86.rdtsc()
declare { i64, i32 } @llvm.x86.rdtscp()
declare void @llvm.x86.sse2.pause()
declare void @llvm.x86.sse2.clflush(ptr)
declare void @llvm.x86.xsave(ptr, i32, i32)
declare void @llvm.x86.xsave64(ptr, i32, i32)
declare void @llvm.x86.xrstor64(ptr, i32, i32)
declare i64 @llvm.read_register.i64(metadata)
declare void @llvm.write_register.i64(metadata, i64)
declare <4 x float> @llvm.x86.sse.rcp.ss(<4 x float>)
define void @fixture(ptr %p) {
  %tsc = call i64 @llvm.x86.rdtsc()
  %tscp = call { i64, i32 } @llvm.x86.rdtscp()
  call void @llvm.x86.sse2.pause()
  call void @llvm.x86.sse2.clflush(ptr %p)
  call void @llvm.x86.xsave(ptr %p, i32 1, i32 0)
  call void @llvm.x86.xsave64(ptr %p, i32 1, i32 0)
  call void @llvm.x86.xrstor64(ptr %p, i32 1, i32 0)
  %rsp = call i64 @llvm.read_register.i64(metadata !0)
  call void @llvm.write_register.i64(metadata !0, i64 %rsp)
  %unknown = call i64 @llvm.read_register.i64(metadata !1)
  %simd = call <4 x float> @llvm.x86.sse.rcp.ss(<4 x float> zeroinitializer)
  ret void
}
!0 = !{!"rsp"}
!1 = !{!"unmodeled_register"}
'''
        with tempfile.TemporaryDirectory(prefix='kop-intrinsic-') as temp:
            out = Path(temp)
            module = out/'fixture.ll'
            module.write_text(source)
            before, after = out/'before.ll', out/'after.ll'
            subprocess.run(['opt', '-passes=verify', '-S', str(module), '-o', str(before)], check=True)
            result = generate(PLUGIN, out, module=module, output=after)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(before.read_bytes(), after.read_bytes())
            with (out/'intrinsic-opcodes.tsv').open() as stream:
                rows = list(csv.DictReader(stream, delimiter='\t'))
            self.assertEqual(len(rows), 11)
            mapped = {row['intrinsic']:row for row in rows if not row['register']}
            for name, opcode, encoding, recipe in [
                    ('rdtsc','RDTSC','0f31','RDTSC'),
                    ('rdtscp','RDTSCP','0f01f9','RDTSCP'),
                    ('sse2.pause','PAUSE','f390','PAUSE'),
                    ('sse2.clflush','CLFLUSH','0fae3f','CLFLUSH'),
                    ('xsave','XSAVE','0fae27',''),
                    ('xsave64','XSAVE64','480fae27',''),
                    ('xrstor64','XRSTOR64','480fae2f','')]:
                row = mapped['llvm.x86.'+name]
                self.assertEqual((row['mc_opcode'],row['encoding_hex'],row['recipe_id']),
                                 (opcode,encoding,recipe))
                self.assertEqual(row['source_requirement'],
                                 'bind_intrinsic_arguments_results_and_feature_guard' if recipe else
                                 'semantic_proof_needed')
            registers = [row for row in rows if row['register']=='rsp']
            self.assertEqual([row['encoding_hex'] for row in registers], ['4889e0','4889fc'])
            self.assertTrue(all(row['source_requirement']=='stack_ownership_and_continuation_proof'
                                for row in registers))
            unknown = [row for row in rows if row['register']=='unmodeled_register'][0]
            self.assertEqual(unknown['encoding_hex'], '')
            self.assertEqual(mapped['llvm.x86.sse.rcp.ss']['mc_opcode'], '')
            self.assertTrue(all(row['lowering_status']=='not_lowered' for row in rows))
            module.write_text(source.replace('x86_64-pc-linux-gnu','aarch64-pc-linux-gnu'))
            result = generate(PLUGIN, out, module=module)
            self.assertEqual(result.returncode, 0, result.stderr)
            with (out/'intrinsic-opcodes.tsv').open() as stream:
                rows = list(csv.DictReader(stream, delimiter='\t'))
            self.assertTrue(all(not row['encoding_hex'] and
                                row['source_requirement']=='x86_64_source_required' for row in rows))

    def test_register_intrinsic_width_cannot_borrow_64_bit_encoding(self):
        source = '''
target triple = "x86_64-pc-linux-gnu"
declare i32 @llvm.read_register.i32(metadata)
declare void @llvm.write_register.i32(metadata, i32)
declare i64 @llvm.read_register.i64(metadata)
declare void @llvm.write_register.i64(metadata, i64)
declare i128 @llvm.read_register.i128(metadata)
declare void @llvm.write_register.i128(metadata, i128)
define void @fixture() {
  %narrow = call i32 @llvm.read_register.i32(metadata !0)
  call void @llvm.write_register.i32(metadata !0, i32 %narrow)
  %whole = call i64 @llvm.read_register.i64(metadata !0)
  call void @llvm.write_register.i64(metadata !0, i64 %whole)
  %wide = call i128 @llvm.read_register.i128(metadata !0)
  call void @llvm.write_register.i128(metadata !0, i128 %wide)
  ret void
}
!0 = !{!"rsp"}
'''
        with tempfile.TemporaryDirectory(prefix='kop-register-width-') as temp:
            out = Path(temp)
            module = out/'fixture.ll'
            module.write_text(source)
            before, after = out/'before.ll', out/'after.ll'
            subprocess.run(['opt', '-passes=verify', '-S', str(module), '-o', str(before)], check=True)
            result = generate(PLUGIN, out, module=module, output=after)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(before.read_bytes(), after.read_bytes())
            with (out/'intrinsic-opcodes.tsv').open() as stream:
                rows = list(csv.DictReader(stream, delimiter='\t'))
            self.assertEqual(len(rows), 6)
            for row in rows:
                with self.subTest(intrinsic=row['intrinsic']):
                    if row['intrinsic'].endswith('.i64'):
                        self.assertEqual(row['mc_opcode'], 'MOV64rr')
                        self.assertEqual(row['source_requirement'],
                                         'stack_ownership_and_continuation_proof')
                    else:
                        self.assertEqual(row['mc_opcode'], '')
                        self.assertEqual(row['encoding_hex'], '')
                        self.assertEqual(row['recipe_id'], '')
                        self.assertEqual(row['source_requirement'],
                                         'register_width_requires_binding')
                    self.assertEqual(row['lowering_status'], 'not_lowered')

    def test_bound_intrinsics_lower_and_preflight_agree(self):
        source = '''
target triple = "x86_64-pc-linux-gnu"
declare i64 @llvm.x86.rdtsc()
declare { i64, i32 } @llvm.x86.rdtscp()
declare void @llvm.x86.sse2.pause()
declare void @llvm.x86.sse2.clflush(ptr)
declare i64 @llvm.read_register.i64(metadata)
define i64 @fixture(ptr %p) {
  call void @llvm.x86.sse2.pause()
  %first = call i64 @llvm.x86.rdtsc()
  %serial = call { i64, i32 } @llvm.x86.rdtscp()
  %tsc = extractvalue { i64, i32 } %serial, 0
  %aux = extractvalue { i64, i32 } %serial, 1
  %aux64 = zext i32 %aux to i64
  %sum = add i64 %first, %tsc
  %result = add i64 %sum, %aux64
  call void @llvm.x86.sse2.clflush(ptr %p)
  %stack = call i64 @llvm.read_register.i64(metadata !0)
  ret i64 %result
}
!0 = !{!"rsp"}
'''
        with tempfile.TemporaryDirectory(prefix='kop-bound-intrinsics-') as temp:
            out = Path(temp)
            module = out/'fixture.ll'
            module.write_text(source)
            table = out/'table.tsv'
            table.write_text('')
            env = {key:value for key,value in os.environ.items()
                   if not key.startswith('P_X86_KOP_')}
            env.update(P_X86_TABLE=str(table), P_X86_RECORD=str(out/'forms.tsv'),
                       P_X86_READY_RECORD=str(out/'ready.tsv'))
            def run(passes, output):
                result = subprocess.run(['opt', '-load-pass-plugin='+str(PLUGIN),
                                         '-passes='+passes+',verify', '-S', str(module),
                                         '-o', str(output)], env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                return output.read_text()
            unbound = run('p-x86-lower', out/'unbound.ll')
            self.assertIn('call i64 @llvm.x86.rdtsc()', unbound)
            self.assertIn('call { i64, i32 } @llvm.x86.rdtscp()', unbound)
            self.assertIn('call void @llvm.x86.sse2.pause()', unbound)
            env.update(P_X86_KOP_RDTSC_BTF_ID='123', P_X86_KOP_RDTSCP_BTF_ID='124',
                       P_X86_KOP_COMPILER_BARRIER_BTF_ID='125')
            run('p-x86-inventory', out/'inventory.ll')
            ready = (out/'ready.tsv').read_text().splitlines()
            self.assertEqual(len(ready), 3)
            self.assertEqual([row.split('\t',1)[0] for row in ready], ['0','1','2'])
            lowered = run('p-x86-lower', out/'lowered.ll')
            for call in ['call i64 @llvm.x86.rdtsc()',
                         'call { i64, i32 } @llvm.x86.rdtscp()',
                         'call void @llvm.x86.sse2.pause()']:
                self.assertNotIn(call, lowered)
            self.assertIn('call void @llvm.x86.sse2.clflush', lowered)
            self.assertIn('call i64 @llvm.read_register.i64', lowered)
            self.assertIn('alloca i32', lowered)
            self.assertIn('store i32 0', lowered)
            self.assertIn('load i32', lowered)
            module.write_text(source.replace('x86_64-pc-linux-gnu','aarch64-pc-linux-gnu'))
            run('p-x86-inventory', out/'non-x86-inventory.ll')
            self.assertEqual((out/'ready.tsv').read_text(), '')
            non_x86 = run('p-x86-lower', out/'non-x86.ll')
            self.assertIn('call i64 @llvm.x86.rdtsc()', non_x86)

    def test_cache_intrinsics_bind_the_original_pointer(self):
        source = '''
target triple = "x86_64-pc-linux-gnu"
declare void @llvm.x86.sse2.clflush(ptr)
declare void @llvm.x86.clflushopt(ptr)
declare void @llvm.x86.clwb(ptr)
declare void @llvm.x86.xsave(ptr, i32, i32)
define ptr @fixture(ptr %p) {
  call void @llvm.x86.sse2.clflush(ptr %p)
  call void @llvm.x86.clflushopt(ptr %p)
  call void @llvm.x86.clwb(ptr %p)
  call void @llvm.x86.xsave(ptr %p, i32 1, i32 0)
  ret ptr %p
}
'''
        with tempfile.TemporaryDirectory(prefix='kop-cache-intrinsics-') as temp:
            out = Path(temp)
            module = out/'fixture.ll'
            module.write_text(source)
            table = out/'table.tsv'
            table.write_text('')
            env = {key:value for key,value in os.environ.items()
                   if not key.startswith('P_X86_KOP_')}
            env.update(P_X86_TABLE=str(table), P_X86_RECORD=str(out/'forms.tsv'),
                       P_X86_READY_RECORD=str(out/'ready.tsv'))
            def run(passes, output):
                result = subprocess.run(['opt', '-load-pass-plugin='+str(PLUGIN),
                                         '-passes='+passes+',verify', '-S', str(module),
                                         '-o', str(output)], env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                return output.read_text()
            unbound = run('p-x86-lower', out/'unbound.ll')
            for name in ['sse2.clflush','clflushopt','clwb']:
                self.assertIn('call void @llvm.x86.'+name+'(ptr %p)', unbound)
            env.update(P_X86_KOP_CLFLUSH_BTF_ID='123', P_X86_KOP_CLFLUSHOPT_BTF_ID='124',
                       P_X86_KOP_CLWB_BTF_ID='125')
            run('p-x86-inventory', out/'inventory.ll')
            ready = (out/'ready.tsv').read_text().splitlines()
            self.assertEqual([row.split('\t',1)[0] for row in ready], ['0','1','2'])
            lowered = run('p-x86-lower', out/'lowered.ll')
            for name in ['sse2.clflush','clflushopt','clwb']:
                self.assertNotIn('call void @llvm.x86.'+name+'(ptr %p)', lowered)
            self.assertIn('call void @llvm.x86.xsave(ptr %p', lowered)
            self.assertNotIn('ptrtoint', lowered)
            self.assertNotIn('inttoptr', lowered)
            self.assertIn('ret ptr %p', lowered)

    def test_rdseed64_intrinsic_preserves_value_and_success(self):
        source = '''
target triple = "x86_64-pc-linux-gnu"
declare { i64, i32 } @llvm.x86.rdseed.64()
declare { i32, i32 } @llvm.x86.rdseed.32()
declare { i16, i32 } @llvm.x86.rdseed.16()
define { i64, i32 } @fixture() {
  %result = call { i64, i32 } @llvm.x86.rdseed.64()
  %narrow = call { i32, i32 } @llvm.x86.rdseed.32()
  %short = call { i16, i32 } @llvm.x86.rdseed.16()
  ret { i64, i32 } %result
}
'''
        with tempfile.TemporaryDirectory(prefix='kop-rdseed-intrinsic-') as temp:
            out = Path(temp)
            module = out/'fixture.ll'
            module.write_text(source)
            table = out/'table.tsv'
            table.write_text('')
            env = {key:value for key,value in os.environ.items()
                   if not key.startswith('P_X86_KOP_')}
            env.update(P_X86_TABLE=str(table), P_X86_RECORD=str(out/'forms.tsv'),
                       P_X86_READY_RECORD=str(out/'ready.tsv'))
            def run(passes, name):
                output = out/name
                result = subprocess.run(['opt', '-load-pass-plugin='+str(PLUGIN),
                                         '-passes='+passes+',verify', '-S', str(module),
                                         '-o', str(output)], env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                return output.read_text()
            self.assertIn('call { i64, i32 } @llvm.x86.rdseed.64()',
                          run('p-x86-lower', 'unbound.ll'))
            env['P_X86_KOP_RDSEED64_BTF_ID'] = '126'
            run('p-x86-inventory', 'inventory.ll')
            self.assertEqual([row.split('\t',1)[0] for row in
                              (out/'ready.tsv').read_text().splitlines()], ['0'])
            lowered = run('p-x86-lower', 'lowered.ll')
            self.assertNotIn('call { i64, i32 } @llvm.x86.rdseed.64()', lowered)
            self.assertIn('alloca i8', lowered)
            self.assertIn('store i8 0', lowered)
            self.assertIn('load i8', lowered)
            self.assertIn('zext i8', lowered)
            self.assertIn('to i32', lowered)
            self.assertIn('insertvalue { i64, i32 }', lowered)
            for bits in [16,32]:
                self.assertIn('call { i'+str(bits)+', i32 } @llvm.x86.rdseed.'+str(bits)+'()', lowered)
            module.write_text(source.replace('x86_64-pc-linux-gnu','aarch64-pc-linux-gnu'))
            run('p-x86-inventory', 'non-x86-inventory.ll')
            self.assertEqual((out/'ready.tsv').read_text(), '')
            self.assertIn('call { i64, i32 } @llvm.x86.rdseed.64()',
                          run('p-x86-lower', 'non-x86.ll'))

    def test_reload_cr3_catalog_requires_the_adjacent_unshared_read(self):
        source = '''
target triple = "x86_64-pc-linux-gnu"
define void @direct() {
  %cr = call i64 asm sideeffect "mov %cr3,$0", "=r"()
  call void asm sideeffect "mov $0,%cr3", "r,~{memory}"(i64 %cr)
  ret void
}
define void @cr4_write() {
  %cr = call i64 asm sideeffect "mov %cr3,$0", "=r"()
  call void asm sideeffect "mov $0,%cr4", "r,~{memory}"(i64 %cr)
  ret void
}
define void @wrong_register() {
  %cr = call i64 asm sideeffect "mov %cr3,$0", "=r"()
  call void asm sideeffect "mov %rax,%cr3", "r,~{memory}"(i64 %cr)
  ret void
}
define void @extra_write() {
  %cr = call i64 asm sideeffect "mov %cr3,$0", "=r"()
  call void asm sideeffect "mov $0,%cr3; nop", "r,~{memory}"(i64 %cr)
  ret void
}
define i64 @shared_read() {
  %cr = call i64 asm sideeffect "mov %cr3,$0", "=r"()
  call void asm sideeffect "mov $0,%cr3", "r,~{memory}"(i64 %cr)
  ret i64 %cr
}
define void @scalar_write(i64 %input) {
  call void asm sideeffect "mov $0,%cr3", "r,~{memory}"(i64 %input)
  ret void
}
'''
        with tempfile.TemporaryDirectory(prefix='kop-reload-cr3-catalog-') as temp:
            out = Path(temp)
            module = out/'fixture.ll'
            module.write_text(source)
            table = out/'table.tsv'
            table.write_text('')
            env = {key:value for key,value in os.environ.items()
                   if not key.startswith('P_X86_KOP_')}
            env.update(P_X86_TABLE=str(table), P_X86_RECORD=str(out/'forms.tsv'),
                       P_X86_READY_RECORD=str(out/'ready.tsv'))
            def run(passes, name):
                output = out/name
                result = subprocess.run(['opt', '-load-pass-plugin='+str(PLUGIN),
                                         '-passes='+passes+',verify', '-S', str(module),
                                         '-o', str(output)], env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                return output.read_text()
            self.assertNotIn('.byte 0x85,0x40', run('p-x86-lower', 'unbound.ll'))
            env['P_X86_KOP_RELOAD_CR3_BTF_ID'] = '130'
            run('p-x86-inventory', 'inventory.ll')
            self.assertEqual([row.split('\t',1)[0] for row in
                              (out/'ready.tsv').read_text().splitlines()], ['0','1'])
            lowered = run('p-x86-lower', 'lowered.ll')
            self.assertEqual(lowered.count('.byte 0x85,0x40'), 1)
            direct = lowered.split('@direct()',1)[1].split('\n}',1)[0]
            self.assertNotIn('mov %cr3', direct)
            self.assertNotIn('mov $0,%cr3', direct)
            for name in ['cr4_write','wrong_register','extra_write','shared_read','scalar_write']:
                body = lowered.split('@'+name+'(',1)[1].split('\n}',1)[0]
                self.assertNotIn('.byte 0x85,0x40', body)
                self.assertIn('asm sideeffect "mov ', body)

    def test_rdseed_asm_catalog_preserves_value_and_carry_contract(self):
        source = '''
target triple = "x86_64-pc-linux-gnu"
define { i8, i64 } @fixture(i64 %input) {
  %a = call { i8, i64 } asm sideeffect "rdseed $1", "={@ccc},=r,~{flags}"()
  %extra = call { i8, i64 } asm sideeffect "rdseed $1; nop", "={@ccc},=r,~{flags}"()
  %random = call { i8, i64 } asm sideeffect "rdrand $1", "={@ccc},=r,~{flags}"()
  %wrong = call { i8, i64 } asm sideeffect "rdseed %r11", "={@ccc},=r,~{flags}"()
  %narrow = call { i8, i64 } asm sideeffect "rdseed %ax", "={@ccc},=r,~{flags}"()
  %zero = call { i8, i64 } asm sideeffect "rdseed $1", "={@ccz},=r,~{flags}"()
  %arg = call { i8, i64 } asm sideeffect "rdseed $1", "={@ccc},=r,r,~{flags}"(i64 %input)
  %small = call { i8, i32 } asm sideeffect "rdseed $1", "={@ccc},=r,~{flags}"()
  ret { i8, i64 } %a
}
'''
        with tempfile.TemporaryDirectory(prefix='kop-rdseed-asm-catalog-') as temp:
            out = Path(temp)
            module = out/'fixture.ll'
            module.write_text(source)
            table = out/'table.tsv'
            table.write_text('')
            env = {key:value for key,value in os.environ.items()
                   if not key.startswith('P_X86_KOP_')}
            env.update(P_X86_TABLE=str(table), P_X86_RECORD=str(out/'forms.tsv'),
                       P_X86_READY_RECORD=str(out/'ready.tsv'))
            def run(passes, name):
                output = out/name
                result = subprocess.run(['opt', '-load-pass-plugin='+str(PLUGIN),
                                         '-passes='+passes+',verify', '-S', str(module),
                                         '-o', str(output)], env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                return output.read_text()
            self.assertIn('"rdseed $1", "={@ccc},=r,~{flags}"()',
                          run('p-x86-lower', 'unbound.ll'))
            env['P_X86_KOP_RDSEED64_BTF_ID'] = '129'
            run('p-x86-inventory', 'inventory.ll')
            self.assertEqual([row.split('\t',1)[0] for row in
                              (out/'ready.tsv').read_text().splitlines()], ['0'])
            lowered = run('p-x86-lower', 'lowered.ll')
            # The shared MC emitter also handles NOP sequences, ZF and an
            # unused bound input. Each remaining form still needs its own ABI.
            self.assertEqual(lowered.count('.byte 0x85,0x40'), 4)
            for instruction in ['alloca i8', 'store i8 0', 'load i8',
                                'insertvalue { i8, i64 }']:
                self.assertIn(instruction, lowered)
            for form in ['rdrand $1', 'rdseed %r11', 'rdseed %ax']:
                self.assertIn('"'+form+'"', lowered)
            self.assertNotIn('"rdseed $1; nop"', lowered)
            self.assertNotIn('"rdseed $1", "={@ccz},=r,~{flags}"()', lowered)
            self.assertNotIn('"={@ccc},=r,r,~{flags}"(i64 %input)', lowered)
            self.assertIn('call { i8, i32 } asm sideeffect "rdseed $1"', lowered)

    def test_cpuid_catalog_preserves_implicit_register_inputs_and_outputs(self):
        source = '''
target triple = "x86_64-pc-linux-gnu"
define { i32, i32, i32, i32 } @fixture(i32 %leaf, i32 %subleaf) {
  %good = call { i32, i32, i32, i32 } asm sideeffect " cpuid ", "={ax},={bx},={cx},={dx},0,2,~{flags}"(i32 %leaf, i32 %subleaf)
  %extra = call { i32, i32, i32, i32 } asm sideeffect "cpuid; nop", "={ax},={bx},={cx},={dx},0,2"(i32 %leaf, i32 %subleaf)
  %opcode = call { i32, i32, i32, i32 } asm sideeffect "rdtsc", "={ax},={bx},={cx},={dx},0,2"(i32 %leaf, i32 %subleaf)
  %input = call { i32, i32, i32, i32 } asm sideeffect "cpuid", "={ax},={bx},={cx},={dx},0,1"(i32 %leaf, i32 %subleaf)
  %output = call { i32, i32, i32, i32 } asm sideeffect "cpuid", "={ax},={cx},={bx},={dx},0,2"(i32 %leaf, i32 %subleaf)
  %wide = call { i64, i64, i64, i64 } asm sideeffect "cpuid", "={ax},={bx},={cx},={dx},0,2"(i32 %leaf, i32 %subleaf)
  %arg = call { i32, i32, i32, i32 } asm sideeffect "cpuid", "={ax},={bx},={cx},={dx},0,2"(i64 0, i32 %subleaf)
  %short = call { i32, i32, i32 } asm sideeffect "cpuid", "={ax},={bx},={cx},0,2"(i32 %leaf, i32 %subleaf)
  %pure = call { i32, i32, i32, i32 } asm "cpuid", "={ax},={bx},={cx},={dx},0,2"(i32 %leaf, i32 %subleaf)
  ret { i32, i32, i32, i32 } %good
}
'''
        with tempfile.TemporaryDirectory(prefix='kop-cpuid-catalog-') as temp:
            out = Path(temp)
            module = out/'fixture.ll'
            module.write_text(source)
            table = out/'table.tsv'
            table.write_text('')
            env = {key:value for key,value in os.environ.items()
                   if not key.startswith('P_X86_KOP_')}
            env.update(P_X86_TABLE=str(table), P_X86_RECORD=str(out/'forms.tsv'),
                       P_X86_READY_RECORD=str(out/'ready.tsv'))
            def run(passes, name):
                output = out/name
                result = subprocess.run(['opt', '-load-pass-plugin='+str(PLUGIN),
                                         '-passes='+passes+',verify', '-S', str(module),
                                         '-o', str(output)], env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                return output.read_text()
            self.assertIn('asm sideeffect " cpuid "', run('p-x86-lower', 'unbound.ll'))
            env['P_X86_KOP_CPUID_BTF_ID'] = '130'
            run('p-x86-inventory', 'inventory.ll')
            self.assertEqual([row.split('\t',1)[0] for row in
                              (out/'ready.tsv').read_text().splitlines()], ['0'])
            lowered = run('p-x86-lower', 'lowered.ll')
            markers = [line for line in lowered.splitlines() if '.byte 0x85,0x40' in line]
            self.assertEqual(len(markers), 1)
            self.assertIn('(i32 %leaf, i32 %subleaf, ptr %kop.cpuid.cd)', markers[0])
            self.assertIn('!ebpfos.koperation.func', markers[0])
            self.assertEqual(lowered.count('insertvalue { i32, i32, i32, i32 }'), 4)
            self.assertEqual(lowered.count('lshr i64'), 2)
            for instruction in ['alloca i64', 'store i64 0', 'load i64',
                                '"cpuid; nop"', '"rdtsc"',
                                '"={ax},={bx},={cx},={dx},0,1"',
                                '"={ax},={cx},={bx},={dx},0,2"',
                                'call { i64, i64, i64, i64 } asm',
                                '(i64 0, i32 %subleaf)',
                                'call { i32, i32, i32 } asm',
                                'asm "cpuid"']:
                self.assertIn(instruction, lowered)

    def test_asm_catalog_requires_x86_64_source_architecture(self):
        source = '''
target triple = "x86_64-pc-linux-gnu"
define void @fixture(i64 %address) {
  %flags = call i64 asm sideeffect "pushfq; popq $0", "=r,~{memory}"()
  call void asm sideeffect "invlpg ($0)", "r,~{memory}"(i64 %address)
  %cr0 = call i64 asm sideeffect "mov %cr0, $0", "=r"()
  %cr2 = call i64 asm sideeffect "mov %cr2, $0", "=r"()
  %cr3 = call i64 asm sideeffect "mov %cr3, $0", "=r"()
  %cr4 = call i64 asm sideeffect "mov %cr4, $0", "=r"()
  %reload = call i64 asm sideeffect "mov %cr3, $0", "=r"()
  call void asm sideeffect "mov $0, %cr3", "r,~{memory}"(i64 %reload)
  %seed = call { i8, i64 } asm sideeffect "rdseed $1", "={@ccc},=r,~{flags}"()
  %cpu = call { i32, i32, i32, i32 } asm sideeffect "cpuid", "={ax},={bx},={cx},={dx},0,2"(i32 0, i32 0)
  %tsc = call { i32, i32 } asm sideeffect "rdtsc", "={ax},={dx}"()
  %tscp = call { i32, i32, i32 } asm sideeffect "rdtscp", "={ax},={dx},={cx}"()
  ret void
}
'''
        with tempfile.TemporaryDirectory(prefix='kop-source-arch-') as temp:
            out = Path(temp)
            module = out/'fixture.ll'
            table = out/'table.tsv'
            table.write_text('')
            env = {key:value for key,value in os.environ.items()
                   if not key.startswith('P_X86_KOP_')}
            env.update(P_X86_TABLE=str(table), P_X86_RECORD=str(out/'forms.tsv'),
                       P_X86_READY_RECORD=str(out/'ready.tsv'))
            names = ['PUSHF64', 'INVLPG', 'READ_CR0', 'READ_CR2', 'READ_CR3',
                     'READ_CR4', 'RELOAD_CR3', 'RDSEED64', 'CPUID', 'RDTSC', 'RDTSCP']
            for ident, name in enumerate(names, 121):
                env['P_X86_KOP_'+name+'_BTF_ID'] = str(ident)
            for triple in ['x86_64-pc-linux-gnu', 'aarch64-unknown-linux-gnu',
                           'i386-pc-linux-gnu', 'bpf', '']:
                with self.subTest(triple=triple):
                    module.write_text(source.replace('x86_64-pc-linux-gnu', triple))
                    for phase in ['inventory', 'lower']:
                        result = subprocess.run([
                            'opt', '-load-pass-plugin='+str(PLUGIN),
                            '-passes=p-x86-'+phase+',verify', '-S', str(module),
                            '-o', str(out/(phase+'.ll'))],
                            env=env, capture_output=True, text=True)
                        self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(len((out/'forms.tsv').read_text().splitlines()), 12)
                    ready = (out/'ready.tsv').read_text().splitlines()
                    lowered = (out/'lower.ll').read_text()
                    if triple.startswith('x86_64'):
                        self.assertEqual(len(ready), 12)
                        self.assertEqual(lowered.count('.byte 0x85,0x40'), 11)
                    else:
                        self.assertEqual(ready, [])
                        self.assertNotIn('.byte 0x85,0x40', lowered)
                        self.assertEqual(lowered.count('asm sideeffect'), 12)

    def test_timestamp_catalog_preserves_words_and_auxiliary_register(self):
        source = '''
target triple = "x86_64-pc-linux-gnu"
define { i64, i64 } @fixture() {
  %a = call { i64, i64 } asm sideeffect "rdtsc", "={ax},={dx},~{flags}"()
  %b = call { i32, i32 } asm sideeffect " rdtsc ", "={ax},={dx}"()
  %c = call { i32, i32, i32 } asm sideeffect "rdtscp", "={ax},={dx},={cx},~{memory}"()
  %d = call { i64, i64 } asm sideeffect "rdtscp", "={ax},={dx},~{ecx}"()
  %missing = call { i64, i64 } asm sideeffect "rdtscp", "={ax},={dx}"()
  %swapped = call { i64, i64 } asm sideeffect "rdtsc", "={dx},={ax}"()
  %extra = call { i64, i64 } asm sideeffect "lfence; rdtsc", "={ax},={dx}"()
  %pad = call { i64, i64 } asm sideeffect "rdtsc; nop", "={ax},={dx}"()
  %opcode = call { i64, i64 } asm sideeffect "cpuid", "={ax},={dx}"()
  %narrow = call { i16, i16 } asm sideeffect "rdtsc", "={ax},={dx}"()
  %third = call { i32, i32, i32 } asm sideeffect "rdtsc", "={ax},={dx},={cx}"()
  %arg = call { i64, i64 } asm sideeffect "rdtsc", "={ax},={dx},r"(i64 0)
  %pure = call { i64, i64 } asm "rdtsc", "={ax},={dx}"()
  ret { i64, i64 } %a
}
'''
        with tempfile.TemporaryDirectory(prefix='kop-tsc-catalog-') as temp:
            out = Path(temp)
            module = out/'fixture.ll'
            module.write_text(source)
            table = out/'table.tsv'
            table.write_text('')
            env = {key:value for key,value in os.environ.items()
                   if not key.startswith('P_X86_KOP_')}
            env.update(P_X86_TABLE=str(table), P_X86_RECORD=str(out/'forms.tsv'),
                       P_X86_READY_RECORD=str(out/'ready.tsv'))
            def run(passes, name):
                output = out/name
                result = subprocess.run(['opt', '-load-pass-plugin='+str(PLUGIN),
                                         '-passes='+passes+',verify', '-S', str(module),
                                         '-o', str(output)], env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                return output.read_text()
            self.assertIn('asm sideeffect "rdtsc"', run('p-x86-lower', 'unbound.ll'))
            env['P_X86_KOP_RDTSC_BTF_ID'] = '131'
            env['P_X86_KOP_RDTSCP_BTF_ID'] = '132'
            run('p-x86-inventory', 'inventory.ll')
            self.assertEqual([row.split('\t',1)[0] for row in
                              (out/'ready.tsv').read_text().splitlines()], ['0','1','2','3'])
            lowered = run('p-x86-lower', 'lowered.ll')
            self.assertEqual(lowered.count('.byte 0x85,0x40'), 4)
            self.assertEqual(lowered.count('alloca i32'), 2)
            self.assertEqual(lowered.count('store i32 0'), 2)
            self.assertEqual(lowered.count('load i32'), 2)
            self.assertEqual(lowered.count('lshr i64'), 4)
            self.assertEqual(lowered.count('zext i32'), 4)
            for instruction in ['"rdtscp", "={ax},={dx}"',
                                '"rdtsc", "={dx},={ax}"',
                                '"lfence; rdtsc"', '"rdtsc; nop"', '"cpuid"',
                                'call { i16, i16 } asm',
                                '"rdtsc", "={ax},={dx},={cx}"',
                                '"rdtsc", "={ax},={dx},r"(i64 0)',
                                'asm "rdtsc"']:
                self.assertIn(instruction, lowered)

    def test_pushf_catalog_requires_a_balanced_64_bit_pair(self):
        source = '''
target triple = "x86_64-pc-linux-gnu"
define i64 @fixture() {
  %a = call i64 asm sideeffect "pushf; pop $0", "=r,~{memory}"()
  %b = call i64 asm sideeffect "pushfq; popq $0", "=q,~{memory}"()
  %extra = call i64 asm sideeffect "pushfq; popq $0; nop", "=r,~{memory}"()
  %wrong = call i64 asm sideeffect "pushfq; popq %rax", "=r,~{memory}"()
  %narrow = call i64 asm sideeffect "pushfw; popq $0", "=r,~{memory}"()
  call void asm sideeffect "pushfq", "~{memory}"()
  call void asm sideeffect "popfq", "~{memory}"()
  ret i64 %a
}
'''
        with tempfile.TemporaryDirectory(prefix='kop-pushf-catalog-') as temp:
            out = Path(temp)
            module = out/'fixture.ll'
            module.write_text(source)
            table = out/'table.tsv'
            table.write_text('')
            env = {key:value for key,value in os.environ.items()
                   if not key.startswith('P_X86_KOP_')}
            env.update(P_X86_TABLE=str(table), P_X86_RECORD=str(out/'forms.tsv'),
                       P_X86_READY_RECORD=str(out/'ready.tsv'))
            def run(passes, name):
                output = out/name
                result = subprocess.run(['opt', '-load-pass-plugin='+str(PLUGIN),
                                         '-passes='+passes+',verify', '-S', str(module),
                                         '-o', str(output)], env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                return output.read_text()
            self.assertIn('"pushf; pop $0"', run('p-x86-lower', 'unbound.ll'))
            env['P_X86_KOP_PUSHF64_BTF_ID'] = '128'
            run('p-x86-inventory', 'inventory.ll')
            self.assertEqual([row.split('\t',1)[0] for row in
                              (out/'ready.tsv').read_text().splitlines()], ['0','1'])
            lowered = run('p-x86-lower', 'lowered.ll')
            self.assertEqual(lowered.count('.byte 0x85,0x40'), 2)
            for form in ['pushfq; popq $0; nop', 'pushfq; popq %rax',
                         'pushfw; popq $0', 'pushfq', 'popfq']:
                self.assertIn('"'+form+'"', lowered)

    def test_invlpg_catalog_binding_preserves_the_scalar_address(self):
        source = '''
target triple = "x86_64-pc-linux-gnu"
define void @fixture(i64 %address, ptr %pointer) {
  call void asm sideeffect "invlpg ($0)", "r,~{memory}"(i64 %address)
  call void asm sideeffect "invlpg 8($0)", "r,~{memory}"(i64 %address)
  call void asm sideeffect "invlpg ($0,$0,2)", "r,~{memory}"(i64 %address)
  call void asm sideeffect "invlpg %gs:($0)", "r,~{memory}"(i64 %address)
  call void asm sideeffect "invlpg ($0); nop", "r,~{memory}"(i64 %address)
  call void asm sideeffect "invlpg target(%rip)", "r,~{memory}"(i64 %address)
  call void asm sideeffect "invlpg ($0)", "r,~{memory}"(ptr %pointer)
  ret void
}
'''
        with tempfile.TemporaryDirectory(prefix='kop-invlpg-catalog-') as temp:
            out = Path(temp)
            module = out/'fixture.ll'
            module.write_text(source)
            table = out/'table.tsv'
            table.write_text('')
            env = {key:value for key,value in os.environ.items()
                   if not key.startswith('P_X86_KOP_')}
            env.update(P_X86_TABLE=str(table), P_X86_RECORD=str(out/'forms.tsv'),
                       P_X86_READY_RECORD=str(out/'ready.tsv'))
            def run(passes, name):
                output = out/name
                result = subprocess.run(['opt', '-load-pass-plugin='+str(PLUGIN),
                                         '-passes='+passes+',verify', '-S', str(module),
                                         '-o', str(output)], env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
                return output.read_text()
            self.assertIn('"invlpg ($0)", "r,~{memory}"(i64 %address)',
                          run('p-x86-lower', 'unbound.ll'))
            env['P_X86_KOP_INVLPG_BTF_ID'] = '127'
            run('p-x86-inventory', 'inventory.ll')
            self.assertEqual([row.split('\t',1)[0] for row in
                              (out/'ready.tsv').read_text().splitlines()], ['0'])
            lowered = run('p-x86-lower', 'lowered.ll')
            self.assertNotIn('"invlpg ($0)", "r,~{memory}"(i64 %address)', lowered)
            markers = [line for line in lowered.splitlines() if '.byte 0x85,0x40' in line]
            self.assertEqual(len(markers), 1)
            self.assertIn('(i64 %address)', markers[0])
            self.assertIn('!ebpfos.koperation.func', markers[0])
            self.assertNotIn('inttoptr', lowered)
            self.assertNotIn('ptrtoint', lowered)
            for form in ['invlpg 8($0)', 'invlpg ($0,$0,2)', 'invlpg %gs:($0)',
                         'invlpg ($0); nop', 'invlpg target(%rip)']:
                self.assertIn('"'+form+'"', lowered)
            self.assertIn('"invlpg ($0)", "r,~{memory}"(ptr %pointer)', lowered)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', required=True, type=Path)
    args, remaining = parser.parse_known_args()
    PLUGIN = args.plugin.resolve()
    # Expected LLVM_FATAL_ERROR cases must not consume shared disk with cores.
    resource.setrlimit(resource.RLIMIT_CORE, (0,0))
    unittest.main(argv=[str(Path(__file__)), *remaining])
