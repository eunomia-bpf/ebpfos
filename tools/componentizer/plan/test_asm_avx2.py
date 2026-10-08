#!/usr/bin/env python3
"""MC SIMD diagnostics; native/eBPF execution evidence comes from KVM."""
import ctypes
import random
import subprocess
import unittest
from test_asm_private_frames import PrivateFrames


class AVX2(unittest.TestCase):
    lift=PrivateFrames.lift
    libraries=PrivateFrames.libraries

    def vector(self, instruction, left, right):
        work,_=self.lift('vmovdqu (%rdi),%ymm0\nvmovdqu (%rsi),%ymm1\n'+instruction+'\nvmovdqu %ymm2,(%rdx)',
                         'void (ptr, ptr, ptr)',prologue='',tail='vzeroupper\nretq\n')
        actual=[]
        for library in self.libraries(work):
            library.probe.argtypes=[ctypes.c_void_p]*3;library.probe.restype=None
            a=(ctypes.c_ubyte*32)(*left);b=(ctypes.c_ubyte*32)(*right);out=(ctypes.c_ubyte*32)()
            library.probe(a,b,out);actual.append(bytes(out))
        return actual

    def test_byte_shuffle_stays_within_128_bit_lanes(self):
        left=bytes(range(32));right=bytes((i*23)&255 for i in range(32))
        expected=bytes(0 if right[i]&128 else left[(i//16)*16+(right[i]&15)] for i in range(32))
        self.assertEqual(self.vector('vpshufb %ymm1,%ymm0,%ymm2',left,right),[expected]*2)

    def test_dynamic_shuffle_codegen_stays_within_the_bpf_stack_limit(self):
        # Kernel transforms contain many static shuffle sites. Their scratch
        # must be reused even when each result feeds the next instruction.
        work,_=self.lift('vmovdqu (%rdi),%ymm0\nvmovdqu (%rsi),%ymm1\n'+
                         'vpshufb %ymm1,%ymm0,%ymm0\n'*12+'vmovdqu %ymm0,(%rdx)',
                         'void (ptr, ptr, ptr)',prologue='',tail='vzeroupper\nretq\n')
        subprocess.run(['opt-18','-passes=default<O2>',work/'lifted.bc','-o',work/'optimized.bc'],check=True,capture_output=True)
        emitted=subprocess.run(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',work/'optimized.bc','-o',work/'bpf.o'],capture_output=True)
        self.assertEqual(emitted.returncode,0,emitted.stderr.decode())

    def test_counted_frame_fill_with_nested_shuffle_loop(self):
        body='vmovdqu (%rdi),%ymm0\nvmovdqu (%rdi),%ymm1\nmovq $0,%rcx\n.Lfill:\n'
        body+='movq %rsi,(%rsp,%rcx)\nvpshufb %ymm1,%ymm0,%ymm2\naddq $8,%rcx\ncmpq $32,%rcx\njb .Lfill\n'
        body+='andq $15,%rdx\nmovq (%rsp,%rdx),%rax'
        work,_=self.lift(body,'i64 (ptr, i64, i64)')
        source=(ctypes.c_ubyte*32)(*range(32));value=0x0123456789abcdef
        frame=value.to_bytes(8,'little')*4
        for library in self.libraries(work):
            library.probe.argtypes=[ctypes.c_void_p,ctypes.c_uint64,ctypes.c_uint64]
            library.probe.restype=ctypes.c_uint64
            for index in range(16):
                self.assertEqual(library.probe(source,value,index),int.from_bytes(frame[index:index+8],'little'))

    def test_half_selection_and_zeroing(self):
        left=bytes(range(32));right=bytes(range(64,96));halves=(left[:16],left[16:],right[:16],right[16:])
        for control in (0x00,0x11,0x22,0x33,0x20,0x31,0x08,0x80,0x88,0x44,0xff):
            with self.subTest(control=control):
                expected=b''.join(bytes(16) if control&(8<<(4*half)) else halves[(control>>(4*half))&3] for half in range(2))
                self.assertEqual(self.vector(f'vperm2i128 ${control},%ymm1,%ymm0,%ymm2',left,right),[expected]*2)

    def test_align_each_half_and_saturate_the_byte_count(self):
        left=bytes(range(32));right=bytes(range(64,96))
        for shift in (0,1,15,16,17,31,32,255):
            with self.subTest(shift=shift):
                expected=b''.join((right[start:start+16]+left[start:start+16]+bytes(32))[shift:shift+16].ljust(16,b'\0') for start in (0,16))
                self.assertEqual(self.vector(f'vpalignr ${shift},%ymm1,%ymm0,%ymm2',left,right),[expected]*2)

    def test_dword_shuffle_each_half(self):
        left=bytes(range(32));right=bytes(32)
        for control in (0,0x1b,0xb1,0x4e,0xff):
            expected=b''.join(left[(i//4)*16+((control>>((i%4)*2))&3)*4:((i//4)*16+((control>>((i%4)*2))&3)*4)+4] for i in range(8))
            self.assertEqual(self.vector(f'vpshufd ${control},%ymm0,%ymm2',left,right),[expected]*2)

    def test_integer_arithmetic_and_saturated_shifts(self):
        rng=random.Random(94810);a=[rng.getrandbits(32) for _ in range(8)];b=[rng.getrandbits(32) for _ in range(8)]
        left=b''.join(v.to_bytes(4,'little') for v in a);right=b''.join(v.to_bytes(4,'little') for v in b)
        for opcode,values in (('vpaddd',[(x+y)&0xffffffff for x,y in zip(a,b)]),
                              ('vpor',[x|y for x,y in zip(a,b)]),('vpxor',[x^y for x,y in zip(a,b)])):
            expected=b''.join(v.to_bytes(4,'little') for v in values)
            self.assertEqual(self.vector(f'{opcode} %ymm1,%ymm0,%ymm2',left,right),[expected]*2)
        expected=b''.join(((x+y)&0xffffffff).to_bytes(4,'little') for x,y in zip(a,b))
        self.assertEqual(self.vector('vpaddd (%rsi),%ymm0,%ymm2',left,right),[expected]*2)
        for width in (32,64):
            words=[int.from_bytes(left[i:i+width//8],'little') for i in range(0,32,width//8)]
            for direction in ('l','r'):
                for count in (0,1,width-1,width,255):
                    with self.subTest(width=width,direction=direction,count=count):
                        values=[0 if count>=width else ((v<<count)&((1<<width)-1)) if direction=='l' else v>>count for v in words]
                        expected=b''.join(v.to_bytes(width//8,'little') for v in values)
                        opcode=('vpsll' if direction=='l' else 'vpsrl')+('d' if width==32 else 'q')
                        self.assertEqual(self.vector(f'{opcode} ${count},%ymm0,%ymm2',left,right),[expected]*2)

    def test_rotate_preserves_flags_and_zero_extends_32_bit_writes(self):
        rng=random.Random(64102)
        for width in (32,64):
            src='%edi' if width==32 else '%rdi';dst='%eax' if width==32 else '%rax';suffix='l' if width==32 else 'q'
            for count in (0,1,width-1,width,255):
                body=f'testq %rdi,%rdi\nstc\nrorx{suffix} ${count},{src},{dst}\nmovq %rax,(%rsi)\nmovq $0,%rax\njnc .Ldone\nmovq $1,%rax\njne .Ldone\nmovq $5,%rax\n.Ldone:'
                work,_=self.lift(body,'i64 (i64, ptr)',prologue='',tail='retq\n')
                for library in self.libraries(work):
                    library.probe.argtypes=[ctypes.c_uint64,ctypes.c_void_p];library.probe.restype=ctypes.c_uint64
                    for value in [0,(1<<64)-1,1<<63]+[rng.getrandbits(64) for _ in range(16)]:
                        output=ctypes.c_uint64();self.assertEqual(library.probe(value,ctypes.byref(output)),5 if value==0 else 1)
                        shift=count&(width-1);word=value&((1<<width)-1)
                        expected=((word>>shift)|(word<<((width-shift)&(width-1))))&((1<<width)-1)
                        self.assertEqual(output.value,expected)


if __name__=='__main__':unittest.main()
