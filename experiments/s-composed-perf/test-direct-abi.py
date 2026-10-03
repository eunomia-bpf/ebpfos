#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
import sys,tempfile,subprocess
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'tools/componentizer/function_route'))
from direct import trampoline
# The fixture exercises the ABI, including ten arguments and caller-stack
# preservation. It contains no handwritten Linux replacement function.
with tempfile.TemporaryDirectory(prefix='s-direct-test-') as d:
 p=Path(d)/'test.c'
 params=', '.join(f'unsigned long a{i}' for i in range(10))
 args=', '.join(f'a{i}' for i in range(10))
 expr=' + '.join(f'a{i}*{i+1}' for i in range(10))
 s='#include <stdio.h>\n#include <stdint.h>\n#define ASM_ENDBR "endbr64\\n"\n#define ASM_RET "ret\\n"\n#define UNWIND_HINT_FUNC ""\n'
 s += '\n'.join(trampoline(0))+'\n'
 s+=f'extern unsigned long native({params});\n__attribute__((noinline)) unsigned long native_body({params}){{return {expr};}}\n'
 s+=f'__attribute__((noinline)) unsigned long stub_0({params}){{unsigned long r=native({args});asm volatile("":::"memory");return r+0x100000000UL;}}\n'
 s+='asm(".text\\n.p2align 4\\n.globl native\\n.type native,@function\\nnative: call direct_0\\n jmp native_body\\n.size native,.-native\\n");\n'
 s+='int main(void){fallback_begin_0=(uintptr_t)stub_0;fallback_end_0=fallback_begin_0+512;unsigned long r=native(1,2,3,4,5,6,7,8,9,10);if(r!=0x100000000UL+385)return 1;printf("DIRECT_TRAMPOLINE_ABI_PASS result=%lu\\n",r);}\n'
 p.write_text(s)
 subprocess.run(['cc','-O2','-fno-optimize-sibling-calls','-fno-omit-frame-pointer',str(p),'-o',d+'/test'],check=True)
 subprocess.run([d+'/test'],check=True)
