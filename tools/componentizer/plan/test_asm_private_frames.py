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

    def test_memory_comparison_forms_match_native_flags_without_stores(self):
        rng=random.Random(0x434d5054)
        for bits,suffix,register in ((8,'b','%sil'),(16,'w','%si'),(32,'l','%esi'),(64,'q','%rsi')):
            for operation in ('cmp','test'):
                for right in (register,'$-128','$1',*(['$-2147483648'] if bits>=32 else ['$-32768'] if bits==16 else [])):
                    body=f'{operation}{suffix} {right},(%rdi)\nmovq $0,%rax\n'
                    for bit,branch in enumerate(('jnc','jnz','jns','jno','jnp','jge')):
                        body+=f'{branch} .Lflag{bit}\nleaq {1<<bit}(%rax),%rax\n.Lflag{bit}:\n'
                    work,_=self.lift(body,'i64 (ptr,i64)',prologue='',tail='retq\n')
                    libraries=self.libraries(work)
                    for library in libraries:
                        library.probe.argtypes=[ctypes.c_void_p,ctypes.c_uint64];library.probe.restype=ctypes.c_uint64
                    mask=(1<<bits)-1;sign=1<<(bits-1)
                    for case in range(64):
                        a=rng.getrandbits(bits);b=rng.getrandbits(64)
                        if case<8:a=(0,1,127,128,sign-1,sign,mask-1,mask)[case]
                        rhs=(b if right==register else int(right[1:]))&mask
                        result=(a-rhs if operation=='cmp' else a&rhs)&mask
                        carry=operation=='cmp' and a<rhs
                        overflow=operation=='cmp' and bool((a^rhs)&(a^result)&sign)
                        negative=bool(result&sign);parity=(result&255).bit_count()%2==0
                        expected=int(carry)|(int(result==0)<<1)|(int(negative)<<2)|(int(overflow)<<3)|(int(parity)<<4)|(int(negative!=overflow)<<5)
                        buffers=[(ctypes.c_ubyte*16)(*range(16)) for _ in libraries]
                        offset=1+(case&7)
                        for buffer in buffers:
                            for j,byte in enumerate(a.to_bytes(bits//8,'little')):buffer[offset+j]=byte
                        before=bytes(buffers[0])
                        self.assertEqual([library.probe(ctypes.byref(buffer,offset),b) for library,buffer in zip(libraries,buffers)],[expected]*2)
                        self.assertTrue(all(bytes(buffer)==before for buffer in buffers))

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

    def test_memory_words_do_not_bind_missing_addresses_or_undefined_flags(self):
        for body,reason in (
            ('movq (%rbx),%rax\nretq','incoming state'),
            ('movq (%rdi),%rax\nimulq $2,%rax\njp .Lparity\nretq\n.Lparity: retq','undefined flags')):
            with self.subTest(body=body):
                _,report=self.lift(body,'i64 (ptr)',expected=False,prologue='',tail='')
                self.assertIn(reason,report['failure'])

    def test_bounded_index_preserves_overlapping_byte_accesses(self):
        body='movq %rdi,0(%rsp)\nmovq %rdi,8(%rsp)\nmovq %rdi,16(%rsp)\nmovq %rdi,24(%rsp)\n'
        body+='andq $15,%rsi\nmovq %rdi,4(%rsp,%rsi)\nmovq (%rsp,%rsi),%rax'
        work,_=self.lift(body)
        libraries=self.libraries(work);rng=random.Random(190243)
        for library in libraries:
            library.probe.argtypes=[ctypes.c_uint64]*2;library.probe.restype=ctypes.c_uint64
        for index in range(64):
            value=rng.getrandbits(64);frame=bytearray(value.to_bytes(8,'little')*4)
            offset=index&15;frame[offset+4:offset+12]=value.to_bytes(8,'little')
            expected=int.from_bytes(frame[offset:offset+8],'little')
            self.assertEqual([library.probe(value,index) for library in libraries],[expected]*2)

    def test_index_bounds_include_scale_displacement_and_access_width(self):
        for body in ('movq (%rsp,%rsi),%rax',
                     'andq $31,%rsi\nmovq (%rsp,%rsi),%rax',
                     'andq $7,%rsi\nmovq 1(%rsp,%rsi,4),%rax',
                     'andq $15,%rsi\nmovq -1(%rsp,%rsi),%rax'):
            with self.subTest(body=body):
                _,report=self.lift(body,expected=False)
                self.assertIn('proved frame bound',report['failure'])

    def test_source_signed_guards_prove_an_index_without_clamping(self):
        body='movq %rdi,0(%rsp)\nmovq %rdi,8(%rsp)\nmovq %rdi,16(%rsp)\nmovq %rdi,24(%rsp)\n'
        body+='cmpq $0,%rsi\njl .Loutside\ncmpq $24,%rsi\njge .Loutside\nmovq (%rsp,%rsi),%rax\njmp .Ldone\n.Loutside:\nmovq $0,%rax\n.Ldone:\n'
        work,_=self.lift(body)
        for library in self.libraries(work):
            library.probe.argtypes=[ctypes.c_uint64]*2;library.probe.restype=ctypes.c_uint64
            value=0x0807060504030201;frame=value.to_bytes(8,'little')*4
            for index in (0,1,7,8,15,23,24,31,(1<<63)-1,1<<63,(1<<64)-1):
                expected=int.from_bytes(frame[index:index+8],'little') if index<24 else 0
                self.assertEqual(library.probe(value,index),expected)

    def test_guarded_narrow_subtraction_is_extended_after_wrapping(self):
        initialize=''.join(f'movq %rdi,{offset}(%rsp)\n' for offset in range(0,32,8))
        index='movl %esi,%r10d\nandl $63,%r10d\nmovl $63,%eax\nsubl %r10d,%eax\n'
        access='cmpl $60,%r10d\njl .Loutside\nmovq (%rsp,%rax,8),%rax\njmp .Ldone\n.Loutside: xorl %eax,%eax\n.Ldone:\n'
        work,_=self.lift(initialize+index+access)
        for library in self.libraries(work):
            library.probe.argtypes=[ctypes.c_uint64]*2;library.probe.restype=ctypes.c_uint64
            for value in (0,1,0x123456789abcdef0,(1<<64)-1):
                for argument in range(128):
                    self.assertEqual(library.probe(value,argument),value if argument&63>=60 else 0)
        for control in (access.replace('$60','$59'), access.replace('jl .Loutside','jge .Loutside')):
            _,report=self.lift(initialize+index+control,expected=False)
            self.assertIn('proved frame bound',report['failure'])
        # Without masking, signed comparison also admits negative operands:
        # 32-bit subtraction must wrap before the 64-bit address extension.
        _,report=self.lift(initialize+index.replace('andl $63,%r10d\n','')+access,expected=False)
        self.assertIn('proved frame bound',report['failure'])

    def test_byte_swap_zero_extension_and_preserved_signed_flags(self):
        for width in (32,64):
            suffix='l' if width==32 else 'q';destination='%eax' if width==32 else '%rax'
            left='%edi' if width==32 else '%rdi';right='%esi' if width==32 else '%rsi'
            work,_=self.lift(f'movq %rdi,%rax\ncmp{suffix} {right},{left}\nbswap{suffix} {destination}\njge .Lge\nmovq %rax,(%rdx)\nmovq $1,%rax\nretq\n.Lge:\nmovq %rax,(%rdx)\nmovq $0,%rax',
                'i64 (i64, i64, ptr)',prologue='',tail='retq\n')
            mask=(1<<width)-1;rng=random.Random(3829)
            for library in self.libraries(work):
                library.probe.argtypes=[ctypes.c_uint64]*2+[ctypes.c_void_p];library.probe.restype=ctypes.c_uint64
                for _ in range(64):
                    a,b=rng.getrandbits(64),rng.getrandbits(64);output=ctypes.c_uint64()
                    signed=lambda v:((v&mask)^(1<<(width-1)))-(1<<(width-1))
                    self.assertEqual(library.probe(a,b,ctypes.byref(output)),int(signed(a)<signed(b)))
                    self.assertEqual(output.value,int.from_bytes((a&mask).to_bytes(width//8,'little'),'big'))

    def test_simd_byte_shifts_and_scalar_qword_transfer(self):
        for opcode in ('pslldq','psrldq'):
            for count in (0,1,7,8,15,16,255):
                with self.subTest(opcode=opcode,count=count):
                    work,_=self.lift(f'movq %rdi,%xmm0\n{opcode} ${count},%xmm0\nmovdqu %xmm0,(%rsi)',
                        'void (i64, ptr)',prologue='',tail='retq\n')
                    for library in self.libraries(work):
                        library.probe.argtypes=[ctypes.c_uint64,ctypes.c_void_p];library.probe.restype=None
                        value=0x123456789abcdef0;output=(ctypes.c_ubyte*16)()
                        library.probe(value,output)
                        expected=0 if count>=16 else (value<<(8*count))&((1<<128)-1) if opcode=='pslldq' else value>>(8*count)
                        self.assertEqual(bytes(output),expected.to_bytes(16,'little'))

    def test_possible_store_locations_do_not_prove_initialization(self):
        _,report=self.lift('andq $7,%rsi\nmovq %rdi,(%rsp,%rsi)\nmovq (%rsp),%rax',expected=False)
        self.assertIn('not definitely initialized',report['failure'])

    def test_counted_loop_initializes_its_actual_written_spans(self):
        for reverse in (False,True):
            body=('movq $24,%rcx' if reverse else 'movq $0,%rcx')+'\n.Lfill:\nmovq %rdi,(%rsp,%rcx)\n'
            body+=('subq $8,%rcx\ncmpq $-8,%rcx' if reverse else 'addq $8,%rcx\ncmpq $32,%rcx')+'\njne .Lfill\nandq $15,%rsi\nmovq (%rsp,%rsi),%rax'
            work,_=self.lift(body)
            for library in self.libraries(work):
                library.probe.argtypes=[ctypes.c_uint64]*2;library.probe.restype=ctypes.c_uint64
                value=0x123456789abcdef0;frame=value.to_bytes(8,'little')*4
                for index in range(32):self.assertEqual(library.probe(value,index),int.from_bytes(frame[index&15:(index&15)+8],'little'))

    def test_counted_fill_does_not_cover_holes_bypasses_or_skipped_stores(self):
        cases=(
            'movq $0,%rcx\n.Lfill:\nmovq %rdi,(%rsp,%rcx)\naddq $16,%rcx\ncmpq $32,%rcx\njne .Lfill\nmovq 8(%rsp),%rax',
            'testq %rdi,%rdi\njz .Lread\nmovq $0,%rcx\n.Lfill:\nmovq %rdi,(%rsp,%rcx)\naddq $8,%rcx\ncmpq $32,%rcx\njne .Lfill\n.Lread:\nmovq (%rsp),%rax',
            'movq $0,%rcx\n.Lfill:\ntestq %rdi,%rdi\njz .Lskip\nmovq %rdi,(%rsp,%rcx)\n.Lskip:\naddq $8,%rcx\ncmpq $32,%rcx\njne .Lfill\nmovq (%rsp),%rax',
            'movq $0,%rcx\n.Lfill:\nmovq %rdi,(%rsp,%rcx)\ntestq %rdi,%rdi\njz .Lread\naddq $8,%rcx\ncmpq $32,%rcx\njne .Lfill\n.Lread:\nmovq 16(%rsp),%rax')
        for body in cases:
            with self.subTest(body=body):
                _,report=self.lift(body,expected=False)
                self.assertIn('not definitely initialized',report['failure'])

    def test_second_fill_starts_at_the_proved_exit_value_of_the_first(self):
        body='movq $0,%rcx\n.Lfirst:\nmovq %rdi,(%rsp,%rcx)\naddq $8,%rcx\ncmpq $16,%rcx\njb .Lfirst\n'
        body+='.Lsecond:\nmovq %rdi,(%rsp,%rcx)\naddq $8,%rcx\ncmpq $32,%rcx\njb .Lsecond\nandq $15,%rsi\nmovq 8(%rsp,%rsi),%rax'
        work,_=self.lift(body)
        for library in self.libraries(work):
            library.probe.argtypes=[ctypes.c_uint64]*2;library.probe.restype=ctypes.c_uint64
            value=0x0123456789abcdef;frame=value.to_bytes(8,'little')*4
            for index in range(16):self.assertEqual(library.probe(value,index),int.from_bytes(frame[index+8:index+16],'little'))

    def test_dominating_store_proves_reload_at_the_same_dynamic_index(self):
        work,_=self.lift('andq $7,%rsi\nmovq %rdi,(%rsp,%rsi)\nmovq (%rsp,%rsi),%rax')
        for library in self.libraries(work):
            library.probe.argtypes=[ctypes.c_uint64]*2;library.probe.restype=ctypes.c_uint64
            for index in range(16):self.assertEqual(library.probe(0x123456789abcdef0,index),0x123456789abcdef0)

    def test_indexed_initialization_intersects_cfg_predecessors(self):
        _,report=self.lift('movb $0,31(%rsp)\nandq $7,%rsi\ntestq %rdi,%rdi\njz .Lread\nmovq %rdi,(%rsp,%rsi)\n.Lread:\nmovq (%rsp,%rsi),%rax',expected=False)
        self.assertIn('not definitely initialized',report['failure'])

    def test_store_in_a_skippable_loop_does_not_initialize_the_exit(self):
        _,report=self.lift('movb $0,31(%rsp)\nandq $7,%rsi\nmovq %rdi,%rcx\ntestq %rcx,%rcx\njz .Lread\n.Lloop:\nmovq %rdi,(%rsp,%rsi)\nsubq $1,%rcx\njnz .Lloop\n.Lread:\nmovq (%rsp,%rsi),%rax',expected=False)
        self.assertIn('not definitely initialized',report['failure'])

    def test_indexed_store_does_not_bind_an_unknown_register(self):
        _,report=self.lift('andq $7,%rsi\nmovq %r10,(%rsp,%rsi)\nmovq (%rsp,%rsi),%rax',expected=False)
        self.assertIn('incoming state',report['failure'])

    def test_alignment_after_a_touch_on_either_predecessor_is_rejected(self):
        _,report=self.lift('testq %rdi,%rdi\njz .Ljoin\nmovq %rdi,(%rsp)\n.Ljoin:\nandq $-16,%rsp\nmovq $0,%rax',
            expected=False,prologue='pushq %rbp\nmovq %rsp,%rbp\nsubq $32,%rsp\n')
        self.assertIn('alignment requires an unused allocation',report['failure'])

    def test_borrow_updates_the_signed_conditions_from_actual_flags(self):
        for width in (8,16,32,64):
            suffix={8:'b',16:'w',32:'l',64:'q'}[width]
            left={8:'%dil',16:'%di',32:'%edi',64:'%rdi'}[width]
            right={8:'%sil',16:'%si',32:'%esi',64:'%rsi'}[width]
            work,_=self.lift(f'stc\nsbb{suffix} {right},{left}\njge .Lge\nmovq $1,%rax\nretq\n.Lge:\nmovq $0,%rax',
                prologue='',tail='retq\n')
            mask=(1<<width)-1;rng=random.Random(739);
            cases=[0,1,mask,1<<(width-1),(1<<(width-1))-1]
            pairs=[(a,b) for a in cases for b in cases]+[(rng.getrandbits(width),rng.getrandbits(width)) for _ in range(64)]
            for library in self.libraries(work):
                library.probe.argtypes=[ctypes.c_uint64]*2;library.probe.restype=ctypes.c_uint64
                signed=lambda v:(v^(1<<(width-1)))-(1<<(width-1))
                for a,b in pairs:self.assertEqual(library.probe(a,b),int(signed(a)<signed(b)+1))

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
