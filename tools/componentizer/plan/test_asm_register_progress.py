#!/usr/bin/env python3
"""Source result transport controls, not execution or admission claims."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

HERE=Path(__file__).resolve().parent
PLUGIN=Path(os.environ['ASM_PROGRESS_PLUGIN']).resolve()

class RegisterProgress(unittest.TestCase):
    def test_all_exits_and_counter_steps(self):
        source='''target triple = "x86_64-pc-linux-gnu"
define {i64,ptr} @caller(i64 %count,ptr %pointer,i64 %limit,i32 %value) {
 %r=call {i64,ptr} asm sideeffect "call progress_transfer", "={cx},={di},0,1,{dx},{ax},~{memory},~{flags}"(i64 %count,ptr %pointer,i64 %limit,i32 %value)
 ret {i64,ptr} %r
}
'''
        base=(HERE/'fixtures/asm_register_progress.S').read_text()
        tail=(HERE/'fixtures/asm_register_progress_tail.S').read_text()
        split='''.text
.globl progress_transfer
.type progress_transfer,@function
progress_transfer:
 leaq 8(%rdi),%rax
 andq $-8,%rax
 subq %rdi,%rax
 addq %rax,%rdi
 subq %rax,%rcx
 movq %rcx,%r8
 andq $7,%r8
 shrq $3,%rcx
 movq %rcx,%r9
 subq %rdx,%rcx
 subq %rcx,%r9
 shlq $3,%r9
 addq %r9,%rdi
 shlq $3,%rcx
 addq %r8,%rcx
 retq
.size progress_transfer,.-progress_transfer
'''
        cases={
            'balanced':(base,True),
            'bounded-tail':(tail,True),
            'tail-underflow':(tail.replace('subl $1,%ecx','subl $2,%ecx'),False),
            'wrap-step':(base.replace('addq $1,%rdi','addq $-1,%rdi').replace('subq $1,%rcx','subq $-1,%rcx'),True),
            'wrong-step':(base.replace('addq $1,%rdi','addq $2,%rdi'),False),
            'wrong-entry':(base.replace('testq %rcx,%rcx','addq $1,%rdi\n testq %rcx,%rcx',1),False),
            'wrong-exit':(base.replace('.Ldone:\n retq','.Ldone:\n addq $1,%rdi\n retq'),False),
            'narrow-count':(base.replace('subq $1,%rcx','subl $1,%ecx'),False),
            'wrong-counter':(base.replace('subq $1,%rcx','subq $1,%r8'),False),
            'aligned-word-split':(split,True),
            'wrong-remainder':(split.replace('andq $7,%r8','andq $6,%r8'),False),
            'wrong-word-size':(split.replace('shlq $3,%r9','shlq $4,%r9'),False),
            'wrong-quotient':(split.replace('shrq $3,%rcx','shrq $2,%rcx'),False),
            'truncated-pointer':(split.replace(' leaq 8(%rdi),%rax',' movl %edi,%edi\n leaq 8(%rdi),%rax'),False),
        }
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory);(work/'input.ll').write_text(source);(work/'features').write_text('7 0\n')
            (work/'catalog').write_text(json.dumps(dict(functions=[dict(function='progress_transfer',size=1,
                source_candidates=[dict(object=str(work/'body.o'),nonrelocated_bytes_match=True)])])))
            for name,(assembly,projected) in cases.items():
                with self.subTest(name=name):
                    (work/'body.S').write_text(assembly)
                    subprocess.run(['llvm-mc-18','-triple=x86_64-pc-linux-gnu','-filetype=obj',work/'body.S','-o',work/'body.o'],check=True,capture_output=True)
                    subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),'-passes=ebpfos-asm-file-batch,verify',
                        work/'input.ll','-S','-o',work/'out.ll'],check=True,capture_output=True,env=dict(os.environ,
                        EBPFOS_ASM_FILES_CATALOG=str(work/'catalog'),EBPFOS_ASM_FILES_FEATURES=str(work/'features'),
                        EBPFOS_ASM_FILES_IMAGE='none',EBPFOS_ASM_FILES_REPORT=str(work/'report')))
                    ir=(work/'out.ll').read_text()
                    report=json.loads((work/'report').read_text())
                    self.assertTrue(report['functions'][0]['lifted'],report)
                    self.assertEqual('define i64 @progress_transfer' in ir,projected,ir)
                    if projected:self.assertIn('getelementptr i8, ptr %pointer',ir)

if __name__=='__main__':unittest.main()
