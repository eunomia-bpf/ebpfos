#!/usr/bin/env python3
"""Instruction-level native diagnostics; whole-body eBPF evidence uses KVM."""
import ctypes
import json
import os
import random
import subprocess
import tempfile
import unittest
from pathlib import Path

LIFTER = Path(os.environ.get('ASM_FILE_LIFTER', '.build/p-asm-files/lift')).resolve()


class SHA256Instructions(unittest.TestCase):
    def test_alignment_facts_and_implicit_message_obligation(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            (work/'fixture.S').write_text('''.text
.globl memory_add
.type memory_add,@function
memory_add:
  movdqu (%rdi), %xmm1
  paddd (%rsi), %xmm1
  movdqu %xmm1, (%rdx)
  ret
.size memory_add,.-memory_add
.globl unknown_message
.type unknown_message,@function
unknown_message:
  movdqu (%rdi), %xmm1
  movdqu (%rsi), %xmm2
  sha256rnds2 %xmm2, %xmm1
  movdqu %xmm1, (%rdx)
  ret
.size unknown_message,.-unknown_message
''')
            subprocess.run(['llvm-mc-18', '-triple=x86_64-pc-linux-gnu', '-filetype=obj',
                            work/'fixture.S', '-o', work/'fixture.o'], check=True)
            for aligned in (False, True):
                (work/'input.ll').write_text('target triple = "x86_64-pc-linux-gnu"\n'+
                    'declare void @memory_add(ptr,ptr'+(' align 16' if aligned else '')+',ptr)\n'+
                    'declare void @unknown_message(ptr,ptr,ptr)\n')
                (work/'names.txt').write_text('memory_add\nunknown_message\n')
                result = subprocess.run([LIFTER, work/'input.ll', work/'fixture.o', work/'names.txt',
                    work/'lifted.bc', work/'report.json'], capture_output=True, text=True)
                self.assertEqual(result.returncode, 3, result.stderr)
                records = json.loads((work/'report.json').read_text())['functions']
                self.assertEqual(records[0]['lifted'], aligned, records[0])
                if not aligned: self.assertIn('alignment fact', records[0]['failure'])
                self.assertIn('incoming state', records[1]['failure'])

    def test_native_instructions_aliases_upper_lanes_and_flags(self):
        if 'sha_ni' not in Path('/proc/cpuinfo').read_text():
            self.skipTest('native diagnostic CPU lacks SHA-NI')
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            cases = {}
            for operation in ('sha256msg1', 'sha256msg2', 'sha256rnds2', 'punpckhqdq'):
                cases[operation] = f'{operation} %xmm2, %xmm1'
                cases[operation+'_alias'] = f'{operation} %xmm1, %xmm1'
            cases['rounds_source0'] = 'sha256rnds2 %xmm0, %xmm1'
            cases['rounds_dest0'] = 'sha256rnds2 %xmm1, %xmm0\nvmovdqa %xmm0, %xmm1'
            cases['memory_add'] = 'paddd vector_constant(%rip), %xmm1'
            for shift in range(256): cases['align_'+str(shift)] = f'palignr ${shift}, %xmm2, %xmm1'
            assembly = ['.text']
            for name, body in cases.items():
                assembly.append(f'''.globl {name}
.type {name},@function
{name}:
  vmovdqu (%rdi), %ymm1
  movdqu (%rsi), %xmm2
  movdqu (%rdx), %xmm0
  cmpl $17, %r8d
  {body}
  vmovdqu %ymm1, (%rcx)
  movl $1, %eax
  jb .Ldone_{name}
  movl $2, %eax
  je .Ldone_{name}
  movl $0, %eax
.Ldone_{name}:
  ret
.size {name},.-{name}''')
            assembly.append('.section .rodata\n.p2align 4\n.local vector_constant\nvector_constant: .long 0, 0xffffffff, 0x80000000, 1\n.section .note.GNU-stack,"",@progbits')
            (work/'fixture.S').write_text('\n'.join(assembly)+'\n')
            subprocess.run(['llvm-mc-18', '-triple=x86_64-pc-linux-gnu', '-filetype=obj',
                            work/'fixture.S', '-o', work/'fixture.o'], check=True)
            (work/'input.ll').write_text('target triple = "x86_64-pc-linux-gnu"\n'+''.join(
                f'declare i32 @{name}(ptr,ptr align 16,ptr,ptr,i32)\n' for name in cases))
            (work/'names.txt').write_text('\n'.join(cases)+'\n')
            result = subprocess.run([LIFTER, work/'input.ll', work/'fixture.o', work/'names.txt',
                            work/'lifted.bc', work/'report.json'], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr+(work/'report.json').read_text())
            self.assertTrue(all(r['lifted'] for r in json.loads((work/'report.json').read_text())['functions']))
            libraries = []
            for name, source in [('native', work/'fixture.o'), ('lifted', work/'lifted.bc')]:
                subprocess.run(['clang-18', '-shared', '-fPIC', '-O2', source, '-o', work/(name+'.so')], check=True)
                library = ctypes.CDLL(str(work/(name+'.so')))
                for symbol in cases:
                    function = getattr(library, symbol)
                    function.argtypes = [ctypes.c_void_p]*4+[ctypes.c_uint32]
                    function.restype = ctypes.c_uint32
                libraries.append(library)
            rng = random.Random(0x534841323536)
            for name in cases:
                for case in range(32 if not name.startswith('align_') else 4):
                    arrays = [(ctypes.c_uint32*8)(*[rng.getrandbits(32) for _ in range(8)]) for _ in range(3)]
                    if case < 4:
                        for array in arrays:
                            for i in range(8): array[i] = (0, 0xffffffff, 0x80000000, 1)[case]
                    # malloc-backed ctypes arrays are aligned for the one
                    # aligned-memory form; no alignment is asserted at random.
                    self.assertEqual(ctypes.addressof(arrays[1])%16, 0)
                    outputs = [(ctypes.c_ubyte*48)(*([0xa5]*48)) for _ in libraries]
                    flag = (0, 16, 17, 18, 0xffffffff)[case%5]
                    returns = [getattr(library, name)(*arrays, output, flag)
                               for library, output in zip(libraries, outputs)]
                    self.assertEqual(returns, [int(flag<17)|(int(flag==17)<<1)]*2, name)
                    self.assertEqual(*map(bytes, outputs), name)
                    self.assertEqual(bytes(outputs[0])[32:], bytes([0xa5]*16))
            # The old raw upper lanes are preserved by every legacy operation
            # except the explicitly VEX-cleared move in rounds_dest0.
            input_arrays = [(ctypes.c_uint32*8)(*range(8)) for _ in range(3)]
            for name in cases:
                output = (ctypes.c_uint32*12)()
                getattr(libraries[1], name)(*input_arrays, output, 17)
                self.assertEqual(list(output)[4:8], [0]*4 if name=='rounds_dest0' else list(range(4, 8)))


if __name__ == '__main__':
    unittest.main()
