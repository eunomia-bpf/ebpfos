#!/usr/bin/env python3
"""MC function-lifter diagnostics. Host execution is not KVM eBPF evidence."""
import ctypes
import json
import os
import random
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE=Path(__file__).resolve().parent
LIFTER=Path(os.environ.get('ASM_FILE_LIFTER','.build/p-asm-files/lift')).resolve()


class AssemblyFiles(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.work=Path(self.tmp.name)
        subprocess.run(['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',
            HERE/'fixtures/asm_files.S','-o',self.work/'fixture.o'],check=True,capture_output=True)

    def lift(self,ir,names,success=True,features=None):
        (self.work/'input.ll').write_text('target triple = "x86_64-pc-linux-gnu"\n'+ir)
        (self.work/'names.txt').write_text('\n'.join(names)+'\n')
        options=[]
        if features is not None:
            (self.work/"features.tsv").write_text(features)
            options=["--features",self.work/"features.tsv"]
        run=subprocess.run([LIFTER,self.work/'input.ll',self.work/'fixture.o',self.work/'names.txt',
            self.work/'lifted.bc',self.work/'report.json',*options],capture_output=True,text=True)
        self.assertEqual(run.returncode,0 if success else 3,run.stderr+(self.work/'report.json').read_text())
        return json.loads((self.work/'report.json').read_text())['functions']

    def test_immediate_stores_width_sign_extension_and_flags(self):
        records=self.lift('declare i32 @store_immediates(ptr,i64,i64)\n',['store_immediates'])
        self.assertTrue(records[0]['lifted'])
        (self.work/'external.c').write_text('void external_symbol(void) {}\n')
        subprocess.run(['clang-18','-shared','-fPIC',self.work/'fixture.o',self.work/'external.c','-o',self.work/'native.so'],check=True,capture_output=True)
        subprocess.run(['clang-18','-shared','-fPIC','-O2',self.work/'lifted.bc','-o',self.work/'lifted.so'],check=True,capture_output=True)
        libraries=[ctypes.CDLL(str(self.work/name)) for name in ('native.so','lifted.so')]
        for library in libraries:
            library.store_immediates.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64]
            library.store_immediates.restype=ctypes.c_uint32
        rng=random.Random(0x4d4f566d69)
        for case in range(256):
            a,b=rng.getrandbits(64),rng.getrandbits(64)
            if case%3==0:b=a
            offset=1+(case&7)
            arrays=[(ctypes.c_ubyte*32)(*range(32)) for _ in libraries]
            values=[lib.store_immediates(ctypes.byref(buf,offset),a,b) for lib,buf in zip(libraries,arrays)]
            self.assertEqual(values,[int(b<a)|(int(b==a)<<1)]*2)
            expected=bytearray(range(32))
            expected[offset:offset+15]=bytes.fromhex('8000ffefbeadde00000080ffffffff')
            self.assertEqual(*map(bytes,arrays))
            self.assertEqual(bytes(arrays[0]),bytes(expected))

    def test_memory_logical_effect_and_flag_contract(self):
        source=""".text
.globl memory_logical
.type memory_logical,@function
memory_logical:
 orb $1,(%rdi)
 andw $-128,(%rdi)
 orl %esi,(%rdi)
 andq $0,(%rdi)
 setz %al
 movzbl %al,%eax
 retq
.size memory_logical,.-memory_logical
"""
        (self.work/'logical.S').write_text(source)
        subprocess.run(['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',
            self.work/'logical.S','-o',self.work/'fixture.o'],check=True,capture_output=True)
        recipes=('local_or8','local_and16','local_or32','local_and64')
        bindings='!ebpfos.koperation.bindings=!{!0,!1,!2,!3}\n'+''.join(
            f'!{i}=!{{!"{recipe}",i32 {101+i}}}\n' for i,recipe in enumerate(recipes))
        ir='declare i32 @memory_logical(ptr,i32)\n'+bindings
        self.assertTrue(self.lift(ir,['memory_logical'])[0]['lifted'])
        output=subprocess.check_output(['llvm-dis-18',self.work/'lifted.bc','-o','-'],text=True)
        self.assertNotIn('load volatile',output)
        self.assertNotIn('freeze',output)
        # A data-dependent flag cannot be recovered by rereading the memory.
        (self.work/'logical.S').write_text(source.replace('andq $0','andq $1'))
        subprocess.run(['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',
            self.work/'logical.S','-o',self.work/'fixture.o'],check=True,capture_output=True)
        self.assertIn('flag result requires',self.lift(ir,['memory_logical'],False)[0]['failure'])

    def test_shared_exception_recovery_uses_sized_original_code(self):
        source=(HERE/'fixtures/asm_shared_fixup.S').read_text()
        names=['shared_load'+str(bits) for bits in (8,16,32,64)]
        bindings='!ebpfos.koperation.bindings = !{!0,!1,!2,!3}\n'+''.join(
            f'!{i} = !{{!"fault_mov{bits}", i32 {101+i}}}\n' for i,bits in enumerate((8,16,32,64)))
        ir=''.join(f'declare i64 @{name}(ptr,i64)\n' for name in names)+bindings
        def assemble(text):
            (self.work/'shared.S').write_text(text)
            subprocess.run(['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',
                self.work/'shared.S','-o',self.work/'fixture.o'],check=True,capture_output=True)
        # The recovery is before the functions, in another executable section,
        # and has STT_NOTYPE rather than STT_FUNC (Linux SYM_CODE conventions).
        assemble(source)
        records=self.lift(ir,names)
        self.assertTrue(all(row['lifted'] for row in records))
        output=subprocess.check_output(['llvm-dis-18',self.work/'lifted.bc','-o','-'],text=True)
        self.assertNotIn('call i64 @shared_recovery',output)
        self.assertIn('-14',output)
        subprocess.run(['opt-18','-passes=verify','-disable-output',self.work/'lifted.bc'],check=True,capture_output=True)
        # Same-section MC branches have no relocations; physical offsets must
        # still map to the appended logical range, including backward targets.
        assemble(source.replace('.section .fixup,"ax",@progbits','.text'))
        self.assertTrue(all(row['lifted'] for row in self.lift(ir,names)))
        # No extent guessing, and no invented fallthrough into another range.
        assemble(source.replace('.size shared_recovery,.-shared_recovery',''))
        self.assertIn('no sized executable symbol',self.lift(ir,names,False)[0]['failure'])
        assemble(source.replace(' movq $-14,%rax\n retq',' movq $-14,%rax'))
        self.assertIn('reachable fallthrough',self.lift(ir,names,False)[0]['failure'])
        assemble(source.replace('.long 3\n','.long 1\n'))
        self.assertIn('exception recovery required',self.lift(ir,names,False)[0]['failure'])

    def test_fault_movzx_memory_width_and_register_width_are_distinct(self):
        source=(HERE/'fixtures/asm_fault_movzx.S').read_text()
        (self.work/'zx.S').write_text(source)
        subprocess.run(['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',
            self.work/'zx.S','-o',self.work/'fixture.o'],check=True,capture_output=True)
        pairs=[(16,8),(32,8),(32,16),(64,8),(64,16)]
        names=[f'zx{dest}_{memory}' for dest,memory in pairs]
        ir=''.join(f'declare i64 @{name}(ptr,i64,i64)\n' for name in names)
        ir+='!ebpfos.koperation.bindings = !{!0,!1,!2,!3,!4}\n'+''.join(
            f'!{i}=!{{!"fault_movzx{dest}rm{memory}",i32 {101+i}}}\n'
            for i,(dest,memory) in enumerate(pairs))
        self.assertTrue(all(row['lifted'] for row in self.lift(ir,names)))
        output=subprocess.check_output(['llvm-dis-18',self.work/'lifted.bc','-o','-'],text=True)
        self.assertIn('!{i32 1, i32 1, i1 false}',output)
        self.assertIn('!{i32 1, i32 2, i1 false}',output)
        self.assertIn('asm.load.success',output)
        self.assertIn('-65536',output) # AX updates preserve the upper 48 bits.
        self.assertFalse(self.lift(ir.replace('i32 101','i32 0'),names,False)[0]['lifted'])
        (self.work/'zx.S').write_text(source.replace('.long 3\n','.long 20\n'))
        subprocess.run(['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',
            self.work/'zx.S','-o',self.work/'fixture.o'],check=True,capture_output=True)
        self.assertIn('type/data 20',self.lift(ir,names,False)[0]['failure'])

    def test_safe_rdmsr_whole_function_recovery(self):
        source='''.text
.globl safe_msr
.type safe_msr,@function
safe_msr:
 movl %edi,%ecx
 stc
1: rdmsr
 xorq %r10,%r10
2: movq %r10,%rax
 retq
.size safe_msr,.-safe_msr
.pushsection __ex_table,"a"
.balign 4
.long 1b-.
.long 2b-.
.long 2571
.popsection
'''
        ir='declare i64 @safe_msr(i32)\n!ebpfos.koperation.bindings=!{!0}\n!0=!{!"rdmsr",i32 101}\n'
        for text,bindings,accepted in ((source,ir,True),
                (source,ir.replace('i32 101','i32 0'),False),
                (source.replace('.long 2571','.long 9'),ir,False),
                (source.replace('.long 2571','.long 6667'),ir,False)):
            (self.work/'msr.S').write_text(text)
            subprocess.run(['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',
                self.work/'msr.S','-o',self.work/'fixture.o'],check=True,capture_output=True)
            self.assertEqual(self.lift(bindings,['safe_msr'],accepted)[0]['lifted'],accepted)

    def test_protected_prefetch_requires_same_fallthrough_and_exact_handler(self):
        source=(HERE/'fixtures/asm_fault_prefetch.S').read_text()
        ir='declare i64 @protected_hint(ptr,i64,i64)\n!ebpfos.koperation.bindings=!{!0}\n!0=!{!"prefetcht0",i32 101}\n'
        for text,bindings,accepted in ((source,ir,True),
                (source,ir.replace('i32 101','i32 0'),False),
                (source.replace('.long 1\n','.long 3\n'),ir,False),
                (source.replace('.long 2b-.','.long 1b-.'),ir,False),
                (source.replace('prefetcht0','prefetchnta'),ir,False)):
            (self.work/'hint.S').write_text(text)
            subprocess.run(['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',
                self.work/'hint.S','-o',self.work/'fixture.o'],check=True,capture_output=True)
            rows=self.lift(bindings,['protected_hint'],accepted)
            self.assertEqual(rows[0]['lifted'],accepted)
            if accepted:
                output=subprocess.check_output(['llvm-dis-18',self.work/'lifted.bc','-o','-'],text=True)
                self.assertIn('!ebpfos.koperation.func',output)
                self.assertNotIn('!ebpfos.koperation.memory',output)
                self.assertNotRegex(output,r'(?m)^\s*%[^=\n]+?=\s*load\b')

    def test_cfg_flags_loop_and_memory_against_native_instructions(self):
        records=self.lift('declare i64 @arith_branch(i64,i64)\ndeclare i64 @sum_loop(i64)\n'
                          'declare i64 @read_write(ptr,i64)\n',
                          ['arith_branch','sum_loop','read_write'])
        self.assertTrue(all(r['lifted'] for r in records))
        (self.work/'external.c').write_text('void external_symbol(void) {}\n')
        subprocess.run(['clang-18','-shared','-fPIC',self.work/'fixture.o',self.work/'external.c','-o',self.work/'native.so'],check=True,capture_output=True)
        subprocess.run(['clang-18','-shared','-fPIC','-O2',self.work/'lifted.bc','-o',self.work/'lifted.so'],check=True,capture_output=True)
        native=ctypes.CDLL(str(self.work/'native.so'))
        lifted=ctypes.CDLL(str(self.work/'lifted.so'))
        for library in (native,lifted):
            library.arith_branch.argtypes=[ctypes.c_uint64]*2
            library.arith_branch.restype=ctypes.c_uint64
            library.sum_loop.argtypes=[ctypes.c_uint64]
            library.sum_loop.restype=ctypes.c_uint64
            library.read_write.argtypes=[ctypes.POINTER(ctypes.c_uint64),ctypes.c_uint64]
            library.read_write.restype=ctypes.c_uint64
        rng=random.Random(20261007)
        boundaries=[0,1,2,127,128,255,256,2**31-1,2**31,2**63-1,2**63,2**64-1]
        cases=[(a,b) for a in boundaries for b in boundaries]
        cases += [(rng.getrandbits(64),rng.getrandbits(64)) for _ in range(2048)]
        for a,b in cases:
            self.assertEqual(lifted.arith_branch(a,b),native.arith_branch(a,b),(a,b))
            original,translated=ctypes.c_uint64(a),ctypes.c_uint64(a)
            self.assertEqual(lifted.read_write(ctypes.byref(translated),b),native.read_write(ctypes.byref(original),b))
            self.assertEqual(original.value,translated.value)
        for n in range(129):self.assertEqual(lifted.sum_loop(n),native.sum_loop(n))

    def test_unresolved_state_relocations_and_invalid_cfg_stay_errors(self):
        records=self.lift('declare i64 @external_branch()\ndeclare i64 @unbound()\n'
            'declare i64 @narrow_input(i8)\ndeclare i64 @undefined_flags(i64)\n'
            'declare i64 @inconsistent_stack(i64)\ndeclare i64 @instruction_middle(i64)\n',
            ['external_branch','unbound','narrow_input','undefined_flags','inconsistent_stack','instruction_middle'],False)
        expected={'external_branch':'linked scalar C register ABI','unbound':'incoming state',
            'narrow_input':'incoming state','undefined_flags':'undefined flags',
            'inconsistent_stack':'stack','instruction_middle':'instruction boundary'}
        for record in records:
            self.assertFalse(record['lifted'])
            self.assertIn(expected[record['function']],record['failure'])
        subprocess.run(['opt-18','-passes=verify','-disable-output',self.work/'lifted.bc'],check=True,capture_output=True)

    def test_linux_alternative_selection_relocation_and_fault_records(self):
        ir='declare i32 @alt_choice()\ndeclare i64 @alt_branch(i64)\n'
        for features,expected,delta in [('7 0\n8 1\n',1,4),('7 1\n8 1\n',2,3),('7 1\n8 0\n',3,3)]:
            records=self.lift(ir,['alt_choice','alt_branch'],features=features)
            self.assertTrue(all(r['lifted'] for r in records))
            subprocess.run(['clang-18','-shared','-fPIC','-O2',self.work/'lifted.bc','-o',self.work/'alt.so'],check=True,capture_output=True)
            # Each dlopen needs a distinct file to avoid the process loader's cache.
            path=self.work/f'choice-{expected}.so'
            path.write_bytes((self.work/'alt.so').read_bytes())
            library=ctypes.CDLL(str(path));library.alt_branch.argtypes=[ctypes.c_uint64];library.alt_branch.restype=ctypes.c_uint64
            self.assertEqual(library.alt_choice(),expected)
            self.assertEqual(library.alt_branch(17),17+delta)
        record=self.lift(ir,['alt_choice'],False)[0]
        self.assertIn('machine features required',record['failure'])
        record=self.lift('declare i64 @fault_record(ptr)\n',['fault_record'],False)[0]
        self.assertIn('type/data 14',record['failure'])
        self.assertIn('offset 0',record['failure'])

    def test_rep_strings_preserve_byte_order_and_direction(self):
        self.lift('declare ptr @rep_copy(ptr,ptr,i64)\ndeclare ptr @rep_set(ptr,i32,i64)\n'
                  'declare ptr @rep_reverse(ptr,ptr,i64)\ndeclare ptr @rep_word_copy(ptr,ptr,i64)\n', ['rep_copy','rep_set','rep_reverse','rep_word_copy'])
        (self.work/'external.c').write_text('void external_symbol(void) {}\n')
        subprocess.run(['clang-18','-shared','-fPIC',self.work/'fixture.o',self.work/'external.c','-o',self.work/'native.so'],check=True,capture_output=True)
        subprocess.run(['clang-18','-shared','-fPIC','-O2',self.work/'lifted.bc','-o',self.work/'strings.so'],check=True,capture_output=True)
        native=ctypes.CDLL(str(self.work/'native.so'));lifted=ctypes.CDLL(str(self.work/'strings.so'))
        for library in (native,lifted):
            for name in ('rep_copy','rep_set','rep_reverse','rep_word_copy'):
                function=getattr(library,name);function.argtypes=[ctypes.c_void_p,ctypes.c_int if name=='rep_set' else ctypes.c_void_p,ctypes.c_uint64];function.restype=ctypes.c_void_p
        for length in range(0,33):
            for offset in (0,1,3,8):
                for name in ('rep_copy','rep_set','rep_reverse','rep_word_copy'):
                    arrays=[];returns=[]
                    for library in (native,lifted):
                        array=(ctypes.c_ubyte*512)(*[i%251 for i in range(512)])
                        base=ctypes.addressof(array)
                        # Overlap deliberately checks sequential MOVS semantics,
                        # including zero count and descending eight-byte elements.
                        dest=base+256+offset if name=='rep_reverse' else base+8+offset
                        src=base+248 if name=='rep_reverse' else base+8
                        ret=getattr(library,name)(dest,0xa5 if name=='rep_set' else src,length)
                        arrays.append(bytes(array));returns.append(ret-dest)
                    self.assertEqual(arrays[0],arrays[1],(name,length,offset))
                    self.assertEqual(returns,[0,0])
        record=self.lift('declare void @broken_direction()\n',['broken_direction'],False)[0]
        self.assertIn('direction flag',record['failure'])
        records=self.lift('declare void @locked_add(ptr)\ndeclare void @address_override(ptr,ptr,i64)\n',
                          ['locked_add','address_override'],False)
        for record in records:self.assertIn('prefix',record['failure'].lower())

    def test_tail_transfer_uses_live_registers_and_links_real_body(self):
        records=self.lift('declare i64 @tail_forward(i64,i64)\ndeclare i64 @tail_leaf(i64,i64)\n',
                          ['tail_forward','tail_leaf'])
        self.assertTrue(all(r['lifted'] for r in records))
        ir=subprocess.check_output(['llvm-dis-18',self.work/'lifted.bc','-o','-'],text=True)
        self.assertIn('call i64 @tail_leaf',ir)
        subprocess.run(['clang-18','-shared','-fPIC','-O2',self.work/'lifted.bc','-o',self.work/'tail.so'],check=True,capture_output=True)
        library=ctypes.CDLL(str(self.work/'tail.so'));library.tail_forward.argtypes=[ctypes.c_uint64]*2;library.tail_forward.restype=ctypes.c_uint64
        for a,b in ((0,0),(17,42),((1<<64)-1,7)):
            self.assertEqual(library.tail_forward(a,b),(a+b+3)&((1<<64)-1))

    def test_defined_tail_body_acquires_abi_from_observed_caller(self):
        records=self.lift('declare i64 @tail_forward(i64,i64)\n',['tail_forward','tail_leaf'])
        self.assertTrue(all(r['lifted'] for r in records))
        ir=subprocess.check_output(['llvm-dis-18',self.work/'lifted.bc','-o','-'],text=True)
        self.assertIn('define i64 @tail_leaf(i64',ir)

    def test_elf_constants_have_typed_shared_storage(self):
        self.lift('declare i64 @constant_word(i64)\ndeclare ptr @constant_address_a()\n'
                  'declare ptr @constant_address_b()\n',['constant_word','constant_address_a','constant_address_b'])
        subprocess.run(['clang-18','-shared','-fPIC','-O2',self.work/'lifted.bc','-o',self.work/'constants.so'],check=True,capture_output=True)
        library=ctypes.CDLL(str(self.work/'constants.so'))
        library.constant_word.argtypes=[ctypes.c_uint64];library.constant_word.restype=ctypes.c_uint64
        library.constant_address_a.restype=ctypes.c_void_p;library.constant_address_b.restype=ctypes.c_void_p
        values=[0x0102030405060708,0xfedcba9876543210,0x1122334455667788,0xaabbccddeeff0011]
        for i in range(32):self.assertEqual(library.constant_word(i),values[i&3])
        self.assertEqual(library.constant_address_a(),library.constant_address_b())
        records=self.lift('declare ptr @mutable_address()\ndeclare ptr @code_address()\n'
                          'declare ptr @relocated_constant()\n',
                          ['mutable_address','code_address','relocated_constant'],False)
        for record in records:
            self.assertFalse(record['lifted'])
            self.assertIn('typed data binding',record['failure'])

    def test_fixed_register_call_constraints_bind_directly(self):
        records=self.lift('''define {i64,i64} @caller(i64 %value,i64 %sp) {
 %result = call {i64,i64} asm sideeffect "call fixed", "={ax},={rsp},{di},{rsp},~{flags}"(i64 %value,i64 %sp)
 ret {i64,i64} %result
}
''',['fixed'])
        self.assertEqual(records[0]['rebound_single_call_sites'],1)
        ir=subprocess.check_output(['llvm-dis-18',self.work/'lifted.bc','-o','-'],text=True)
        self.assertNotIn('asm sideeffect',ir)
        self.assertIn('call { i64, i64 } @__ebpfos_asm_view_fixed',ir)
        self.assertIn('define { i64, i64 } @fixed(i64',ir)
        self.assertIn('"ebpfos.asm.native-entry"',ir)
        self.assertIn('"ebpfos.asm.input-registers"="RDI,RSP"',ir)
        self.assertIn('"ebpfos.asm.output-registers"="RAX,RSP"',ir)
        subprocess.run(['clang-18','-O2','-shared','-fPIC',self.work/'lifted.bc','-o',self.work/'bound.so'],check=True,capture_output=True)
        class Results(ctypes.Structure):_fields_=[('value',ctypes.c_uint64),('sp',ctypes.c_uint64)]
        library=ctypes.CDLL(str(self.work/'bound.so'))
        library.caller.argtypes=[ctypes.c_uint64,ctypes.c_uint64]
        library.caller.restype=Results
        for value,sp in ((0,0),(1,0xfeedface),(2**64-1,2**64-1)):
            result=library.caller(value,sp)
            self.assertEqual(result.value,(value*7)&(2**64-1))
            self.assertEqual(result.sp,sp)

    def test_scalar_vector_lanes_against_native_instructions(self):
        self.lift('declare i32 @vector_compute(ptr,ptr,ptr,i32)\n',['vector_compute'])
        (self.work/'external.c').write_text('void external_symbol(void) {}\n')
        subprocess.run(['clang-18','-shared','-fPIC',self.work/'fixture.o',self.work/'external.c','-o',self.work/'native.so'],check=True,capture_output=True)
        subprocess.run(['clang-18','-shared','-fPIC','-O2',self.work/'lifted.bc','-o',self.work/'vector.so'],check=True,capture_output=True)
        libraries=[ctypes.CDLL(str(self.work/name)) for name in ('native.so','vector.so')]
        for library in libraries:
            library.vector_compute.argtypes=[ctypes.c_void_p]*3+[ctypes.c_uint32]
            library.vector_compute.restype=ctypes.c_int
        rng=random.Random(0x53534533)
        masks=[bytes(range(16)),bytes(reversed(range(16))),bytes([128]*16),bytes([255]*16),bytes([0x70+i for i in range(16)])]
        cases=[(bytes([255]*16),mask,7) for mask in masks]
        cases += [(rng.randbytes(16),rng.randbytes(16),rng.getrandbits(32)) for _ in range(512)]
        for a,b,inc in cases:
            inputs=[ctypes.create_string_buffer(value) for value in (a,b)]
            outputs=[ctypes.create_string_buffer(bytes([0xa5]*64)) for _ in libraries]
            returns=[library.vector_compute(*inputs,output,inc) for library,output in zip(libraries,outputs)]
            self.assertEqual(bytes(outputs[0]),bytes(outputs[1]),(a,b,inc))
            self.assertEqual(returns,[int(inc==7)]*2)
        record=self.lift('declare void @vector_unbound(ptr)\n',['vector_unbound'],False)[0]
        self.assertIn('incoming state',record['failure'])
        record=self.lift('declare void @vector_unaligned_fact(ptr,ptr)\n',['vector_unaligned_fact'],False)[0]
        self.assertIn('alignment fact',record['failure'])

    def test_narrow_abi_state_flows_through_cfg(self):
        self.lift('declare i64 @defined_across_join(i8)\n',['defined_across_join'])
        subprocess.run(['clang-18','-shared','-fPIC','-O2',self.work/'lifted.bc','-o',self.work/'joined.so'],check=True,capture_output=True)
        library=ctypes.CDLL(str(self.work/'joined.so'))
        library.defined_across_join.argtypes=[ctypes.c_uint8];library.defined_across_join.restype=ctypes.c_uint64
        for value in range(256):self.assertEqual(library.defined_across_join(value),value)
        record=self.lift('declare i64 @partial_across_join(i8)\n',['partial_across_join'],False)[0]
        self.assertIn('incoming state',record['failure'])
        self.lift('declare i32 @dead_partial_loop(i32)\n',['dead_partial_loop'])

    def test_avx_upper_aliases_against_native_instructions(self):
        self.lift('declare i32 @avx_aliases(ptr,ptr,ptr,i32)\n',['avx_aliases'])
        (self.work/'external.c').write_text('void external_symbol(void) {}\n')
        subprocess.run(['clang-18','-shared','-fPIC',self.work/'fixture.o',self.work/'external.c','-o',self.work/'native.so'],check=True,capture_output=True)
        subprocess.run(['clang-18','-shared','-fPIC','-O2',self.work/'lifted.bc','-o',self.work/'avx.so'],check=True,capture_output=True)
        libraries=[ctypes.CDLL(str(self.work/name)) for name in ('native.so','avx.so')]
        for library in libraries:
            library.avx_aliases.argtypes=[ctypes.c_void_p]*3+[ctypes.c_uint32]
            library.avx_aliases.restype=ctypes.c_int
        rng=random.Random(0x41565832)
        for case in range(256):
            inputs=[ctypes.create_string_buffer(rng.randbytes(32)) for _ in range(2)]
            outputs=[ctypes.create_string_buffer(bytes([0xa5]*128)) for _ in libraries]
            inc=7 if case==0 else rng.getrandbits(32)
            returns=[library.avx_aliases(*inputs,output,inc) for library,output in zip(libraries,outputs)]
            self.assertEqual(bytes(outputs[0]),bytes(outputs[1]))
            self.assertEqual(returns,[int(inc==7)]*2)

    def test_evex_scalar_semantics_against_bounded_mathematics(self):
        # This CPU lacks AVX512. Do not call the assembled EVEX fixture and
        # present it as native differential evidence; check scalar IR instead.
        names=['evex_permute','evex_rotate_extend','ternary_zero','ternary_one','ternary_xor','ternary_select']
        self.lift('declare void @evex_rotate_extend(ptr,ptr)\n'+''.join(
            f'declare void @{name}(ptr,ptr,ptr,ptr)\n' for name in names if name!='evex_rotate_extend'),names)
        subprocess.run(['clang-18','-shared','-fPIC','-O2',self.work/'lifted.bc','-o',self.work/'evex.so'],check=True,capture_output=True)
        library=ctypes.CDLL(str(self.work/'evex.so'))
        library.evex_rotate_extend.argtypes=[ctypes.c_void_p]*2
        for name in names:
            if name!='evex_rotate_extend':getattr(library,name).argtypes=[ctypes.c_void_p]*4
        rng=random.Random(0x45564558)
        for case in range(256):
            a=[rng.getrandbits(32) for _ in range(8)];b=[rng.getrandbits(32) for _ in range(8)]
            c=[rng.getrandbits(32) for _ in range(8)]
            inputs=[(ctypes.c_uint32*8)(*v) for v in (a,b,c)]
            out=(ctypes.c_uint32*8)()
            library.evex_permute(*inputs,out)
            self.assertEqual(list(out),[(a+b)[index&15] for index in c])
            for name,table in [('ternary_zero',0),('ternary_one',255),('ternary_xor',150),('ternary_select',202)]:
                getattr(library,name)(*inputs,out)
                expected=[sum(((table>>((((a[i]>>bit)&1)<<2)|(((b[i]>>bit)&1)<<1)|((c[i]>>bit)&1)))&1)<<bit for bit in range(32)) for i in range(4)]
                self.assertEqual(list(out),expected+[0]*4)
            data=rng.randbytes(8);raw=ctypes.create_string_buffer(data);wide=(ctypes.c_uint32*24)()
            library.evex_rotate_extend(raw,wide)
            rotate=lambda x:((x>>31)|(x<<1))&0xffffffff
            self.assertEqual(list(wide),list(data[:4])+[0]*4+[rotate(x) for x in data[:4]]+[0]*4+list(data))
