#!/usr/bin/env python3
"""Host diagnostics for MC constraint binding; execution evidence is in KVM."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[3]
PLUGIN=Path(os.environ.get('ASM_INLINE_PLUGIN','.build/p-inline-batch/assembly-final.so')).resolve()

class InlineConstraints(unittest.TestCase):
    def lower(self,body):
        with tempfile.TemporaryDirectory() as temporary:
            out=Path(temporary);source=out/'input.ll';result=out/'output.ll'
            source.write_text('target triple = "x86_64-pc-linux-gnu"\n'+body)
            table=out/'table.tsv';table.write_text('')
            subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),'-passes=p-x86-lower,default<O2>,verify',
                '-S',source,'-o',result],env=dict(os.environ,P_X86_TABLE=str(table)),check=True,capture_output=True)
            return result.read_text(),out
    def test_widths_fixed_registers_multiple_outputs_and_all_conditions(self):
        bodies=[]
        for bits,suffix in [(8,'b'),(16,'w'),(32,'l'),(64,'q')]:
            for opcode in ['add','sub','and','or','xor','cmp','test']:
                for condition in ['o','no','b','ae','e','ne','be','a','s','ns','p','np','l','ge','le','g']:
                    compare=opcode in ('cmp','test')
                    result='i8' if compare else '{i8,i'+str(bits)+'}'
                    constraints=f'={{@cc{condition}}},{{ax}},{{cx}}' if compare else f'={{@cc{condition}}},={{ax}},{{cx}},1'
                    args=f'i{bits} %left,i{bits} %right' if compare else f'i{bits} %right,i{bits} %left'
                    extract='' if compare else f'%out = extractvalue {result} %v,0\n'
                    value='%v' if compare else '%out'
                    bodies.append(f'define i8 @{opcode}{bits}_{condition}(i{bits} %left,i{bits} %right) {{\n'
                        f'%v = call {result} asm "{opcode}{suffix} $2,$1", "{constraints}"({args})\n'
                        f'{extract}ret i8 {value}\n}}')
        lifted,_=self.lower('\n'.join(bodies))
        self.assertNotIn(' asm ',lifted)
        with tempfile.TemporaryDirectory() as temporary:
            out=Path(temporary);(out/'lifted.ll').write_text(lifted)
            subprocess.run(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',out/'lifted.ll','-o',out/'code.o'],check=True,capture_output=True)
    def test_unbound_flags_partial_registers_effects_and_indirect_registers_remain(self):
        cases=[
            ('i8','"movq $1,%rax", "={@cce},{cx}"(i64 %x)'),
            ('i64','"movq %rax,$0", "=r,{ax}"(i32 %x)'),
            ('i64','"movq %gs:($1),$0", "=r,r,~{memory}"(ptr %x)'),
            ('void','"", "=*{ax}"(ptr elementtype(i64) %x)'),
            ('i64','"addq $1,$0", "={ax},{ax},{ax}"(i64 %x,i64 1)'),
        ]
        for result,assembly in cases:
            with self.subTest(assembly=assembly):
                argument='ptr' if 'ptr' in assembly else 'i32' if 'i32' in assembly else 'i64'
                ret='ret void' if result=='void' else f'ret {result} %v'
                assign='' if result=='void' else '%v = '
                lifted,_=self.lower(f'define {result} @control({argument} %x) {{\n'
                    f'{assign}call {result} asm sideeffect {assembly}\n{ret}\n}}')
                self.assertIn(' asm ',lifted)
    def test_lock_annotations_do_not_discard_exception_or_alternative_semantics(self):
        annotations={
            'smp':'.pushsection .smp_locks,"a"\n.balign 4\n.long 671f-.\n.popsection\n',
            'exception':'.pushsection __ex_table,"a"\n.long 671f-.,671f-.,3\n.popsection\n',
            'alternative':'.pushsection .altinstructions,"a"\n.long 671f-.,671f-.\n.long 1\n.byte 4,4\n.popsection\n',
            'wrong_record_size':'.pushsection .smp_locks,"a"\n.quad 671f-.\n.popsection\n',
            'executable_data':'.byte 0x90\n',
        }
        for name,annotation in annotations.items():
            with self.subTest(annotation=name):
                text=(annotation+'671: lock cmpxchgq $2,$1').replace('"','\\22').replace('\n','\\0A')
                body=f'''define i64 @locked(ptr align 8 %p,i64 %expected,i64 %desired) {{
%v = call i64 asm sideeffect "{text}", "={{ax}},=*m,r,0,*m,~{{memory}},~{{dirflag}},~{{fpsr}},~{{flags}}"(ptr elementtype(i64) %p,i64 %desired,i64 %expected,ptr elementtype(i64) %p)
ret i64 %v
}}
'''
                lifted,_=self.lower(body)
                if name=='smp':
                    self.assertIn('cmpxchg ',lifted)
                    self.assertNotIn('asm sideeffect',lifted)
                else:self.assertIn('asm sideeffect',lifted)

if __name__=='__main__':unittest.main()
