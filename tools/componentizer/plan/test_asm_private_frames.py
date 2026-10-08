#!/usr/bin/env python3
"""Private frame and opcode diagnostics; execution evidence comes from KVM."""
import ctypes
import json
import os
from pathlib import Path
import random
import subprocess
import tempfile
import unittest

LIFTER = Path(os.environ.get('ASM_FILE_LIFTER', '.build/p-asm-batch/lift')).resolve()
PROLOGUE = 'pushq %rbp\nmovq %rsp,%rbp\nsubq $32,%rsp\nandq $-16,%rsp\n'
RETURN = 'movq %rbp,%rsp\npopq %rbp\nretq\n'


class PrivateFrames(unittest.TestCase):
    def lift(self, body, signature='i64 (i64, i64)', expected=True, prologue=PROLOGUE, tail=RETURN):
        temporary = tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup)
        work = Path(temporary.name)
        (work/'fixture.S').write_text('.text\n.globl probe\n.type probe,@function\nprobe:\n'+prologue+body+'\n'+tail+'.size probe,.-probe\n.section .note.GNU-stack,"",@progbits\n')
        subprocess.run(['llvm-mc-18', '-triple=x86_64-pc-linux-gnu', '-filetype=obj', work/'fixture.S', '-o', work/'fixture.o'], check=True, capture_output=True)
        result,args = signature.split(' (')
        (work/'input.ll').write_text('target triple = "x86_64-pc-linux-gnu"\ntarget datalayout = "e-p:64:64-i64:64-n8:16:32:64-S128"\ndeclare '+result+' @probe('+args+'\n')
        (work/'symbols').write_text('probe\n')
        run = subprocess.run([LIFTER, work/'input.ll', work/'fixture.o', work/'symbols', work/'lifted.bc', work/'report.json'], capture_output=True, text=True)
        report = json.loads((work/'report.json').read_text())['functions'][0]
        self.assertEqual(run.returncode, 0 if expected else 3, run.stderr+str(report))
        if expected:
            subprocess.run(['opt-18','-passes=verify','-disable-output',work/'lifted.bc'], check=True, capture_output=True)
        return work,report

    def libraries(self, work):
        subprocess.run(['clang-18','-shared','-fPIC',work/'fixture.o','-o',work/'native.so'], check=True, capture_output=True)
        subprocess.run(['clang-18','-shared','-fPIC','-O2',work/'lifted.bc','-o',work/'lifted.so'], check=True, capture_output=True)
        return [ctypes.CDLL(str(work/name)) for name in ('native.so','lifted.so')]

    def test_overlapping_stack_stores_memory_arithmetic_and_rotate(self):
        work,_ = self.lift('movq %rdi,(%rsp)\nmovl %esi,4(%rsp)\nmovq %rsi,8(%rsp)\nmovq (%rsp),%rax\naddq 8(%rsp),%rax\nrorq $17,%rax')
        libraries=self.libraries(work);rng=random.Random(74151);mask=(1<<64)-1
        for library in libraries:
            library.probe.argtypes=[ctypes.c_uint64,ctypes.c_uint64];library.probe.restype=ctypes.c_uint64
        for _ in range(256):
            a,b=rng.getrandbits(64),rng.getrandbits(64)
            value=(((a&0xffffffff)|((b&0xffffffff)<<32))+b)&mask
            expected=((value>>17)|(value<<47))&mask
            self.assertEqual([library.probe(a,b) for library in libraries],[expected]*2)

    def test_vector_alignment_and_qword_shift_in_private_frame(self):
        work,_ = self.lift('movdqu (%rdi),%xmm0\npsrlq $17,%xmm0\nmovdqa %xmm0,16(%rsp)\nmovdqa 16(%rsp),%xmm1\nmovdqu %xmm1,(%rsi)', 'void (ptr, ptr)')
        libraries=self.libraries(work);rng=random.Random(91918)
        for library in libraries:library.probe.argtypes=[ctypes.c_void_p,ctypes.c_void_p];library.probe.restype=None
        for _ in range(64):
            words=[rng.getrandbits(64),rng.getrandbits(64)]
            source=(ctypes.c_uint64*2)(*words)
            outputs=[(ctypes.c_uint64*2)() for _ in libraries]
            for library,output in zip(libraries,outputs):library.probe(source,output)
            self.assertEqual([list(output) for output in outputs],[[w>>17 for w in words]]*2)

    def test_rotate_and_double_shift_masked_counts_and_flags(self):
        rng=random.Random(63129)
        for width in (32,64):
            suffix='l' if width==32 else 'q';destination='%eax' if width==32 else '%rax'
            source='%esi' if width==32 else '%rsi';input_reg='%edi' if width==32 else '%rdi'
            mask=(1<<width)-1
            for opcode in ('ror','rol','shld'):
                for count in (0,1,width,width-1):
                    with self.subTest(width=width,opcode=opcode,count=count):
                        operands=f'${count},'+(source+',' if opcode=='shld' else '')+destination
                        # Establish CF=1, OF=0. MOV and Jcc preserve these flags.
                        body=f'movq $-1,%rcx\naddq $1,%rcx\nmov{suffix} {input_reg},{destination}\n{opcode}{suffix} {operands}\n'
                        body+='movq $0,%rax\njnc .Lcarry\nmovq $1,%rax\n.Lcarry:\n'
                        effective=count&(width-1)
                        if effective<=1:body+='jno .Loverflow\norq $2,%rax\n.Loverflow:\n'
                        work,_=self.lift(body)
                        libraries=self.libraries(work)
                        for library in libraries:
                            library.probe.argtypes=[ctypes.c_uint64]*2;library.probe.restype=ctypes.c_uint64
                        for _ in range(32):
                            a,b=rng.getrandbits(64),rng.getrandbits(64);left=a&mask;right=b&mask
                            carry=1;overflow=0
                            if effective:
                                result=(((left>>effective)|(left<<(width-effective))) if opcode=='ror' else
                                        ((left<<effective)|(right>>(width-effective))) if opcode=='shld' else
                                        ((left<<effective)|(left>>(width-effective))))&mask
                                carry=((left>>(width-effective))&1) if opcode=='shld' else (result>>(width-1)) if opcode=='ror' else result&1
                                if effective==1:
                                    overflow=(((result>>(width-1))^((result>>(width-2))&1)) if opcode=='ror' else
                                        ((left^result)>>(width-1)) if opcode=='shld' else (result>>(width-1))^carry)
                            expected=carry|(overflow<<1)
                            self.assertEqual([library.probe(a,b) for library in libraries],[expected]*2)

    def test_vector_qword_shifts_saturate_at_the_lane_width(self):
        words=[0xfedcba9876543210,0x0123456789abcdef];mask=(1<<64)-1
        for opcode in ('psrlq','psllq'):
            for count in (0,63,64,255):
                with self.subTest(opcode=opcode,count=count):
                    work,_=self.lift(f'movdqu (%rdi),%xmm0\n{opcode} ${count},%xmm0\nmovdqu %xmm0,(%rsi)','void (ptr, ptr)')
                    for library in self.libraries(work):
                        library.probe.argtypes=[ctypes.c_void_p]*2;library.probe.restype=None
                        source=(ctypes.c_uint64*2)(*words);output=(ctypes.c_uint64*2)()
                        library.probe(source,output)
                        expected=[0 if count>=64 else w>>count if opcode=='psrlq' else (w<<count)&mask for w in words]
                        self.assertEqual(list(output),expected)

    def test_vector_table_induction_requires_aligned_start_and_stride(self):
        for aligned,stride in ((True,16),(True,4),(False,16)):
            with self.subTest(aligned=aligned,stride=stride):
                body=f'testq %rdx,%rdx\njz .Ldone\n.Lloop:\nmovdqa (%rdi),%xmm0\nmovdqu %xmm0,(%rsi)\naddq ${stride},%rdi\nsubq $1,%rdx\njnz .Lloop\n.Ldone:\n'
                success=aligned and stride==16
                work,report=self.lift(body,'void (ptr'+(' align 16' if aligned else '')+', ptr, i64)',
                    expected=success,prologue='',tail='retq\n')
                if not success:
                    self.assertIn('alignment fact',report['failure']);continue
                for library in self.libraries(work):
                    library.probe.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_uint64];library.probe.restype=None
                    source=(ctypes.c_uint32*16)(*range(16));self.assertEqual(ctypes.addressof(source)%16,0)
                    for count in range(5):
                        output=(ctypes.c_uint32*4)(*[0xffffffff]*4);library.probe(source,output,count)
                        self.assertEqual(list(output),list(range((count-1)*4,count*4)) if count else [0xffffffff]*4)

    def test_uninitialized_bytes_are_not_chosen_by_scalar_replacement(self):
        _,report=self.lift('movw %di,(%rsp)\nmovq (%rsp),%rax', expected=False)
        self.assertIn('incoming state',report['failure'])

    def test_access_width_must_fit_the_frame(self):
        _,report=self.lift('movl $0,29(%rsp)\nmovl $0,%eax', expected=False)
        self.assertIn('exceeds its allocated frame',report['failure'])

    def test_incoming_stack_is_not_a_private_frame(self):
        _,report=self.lift('movq (%rsp),%rax', expected=False, prologue='',tail='retq\n')
        self.assertIn('execution-context',report['failure'])

    def test_native_frame_addresses_do_not_escape(self):
        _,report=self.lift('leaq 16(%rsp),%rax', expected=False)
        self.assertIn('escapes',report['failure'])

    def test_aligned_frame_requires_restoration_without_guessing_padding(self):
        _,report=self.lift('movq %rdi,(%rsp)\nmovq (%rsp),%rax', expected=False,tail='addq $32,%rsp\npopq %rbp\nretq\n')
        self.assertTrue('restore' in report['failure'] or 'overlaps' in report['failure'])

    def test_alignment_does_not_change_a_preexisting_frame_alias(self):
        _,report=self.lift('movq (%rbp),%rax',expected=False,
            prologue='pushq %rbp\nsubq $32,%rsp\nmovq %rsp,%rbp\nandq $-16,%rsp\n')
        self.assertIn('alignment requires an unused allocation',report['failure'])

    def test_alignment_on_one_exit_path_does_not_cover_the_other(self):
        body='testq %rdi,%rdi\njz .Lplain\nandq $-16,%rsp\nmovdqu (%rsi),%xmm0\nmovdqa %xmm0,(%rsp)\n'+RETURN+\
            '.Lplain:\nmovdqu (%rsi),%xmm0\nmovdqa %xmm0,(%rsp)'
        _,report=self.lift(body,'void (i64, ptr)',expected=False,
            prologue='pushq %rbp\nmovq %rsp,%rbp\nsubq $32,%rsp\n')
        self.assertIn('aligned vector store requires a typed alignment fact',report['failure'])


if __name__ == '__main__':
    unittest.main()
