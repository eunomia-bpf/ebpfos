#!/usr/bin/env python3
"""Host diagnostics for MC constraint binding; execution evidence is in KVM."""
import os
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[3]
PLUGIN=Path(os.environ.get('ASM_INLINE_PLUGIN','.build/p-inline-batch/assembly-final.so')).resolve()

class InlineConstraints(unittest.TestCase):
    def lower(self,body,features=None):
        with tempfile.TemporaryDirectory() as temporary:
            out=Path(temporary);source=out/'input.ll';result=out/'output.ll'
            source.write_text('target triple = "x86_64-pc-linux-gnu"\n'+body)
            table=out/'table.tsv';table.write_text('')
            env=dict(os.environ,P_X86_TABLE=str(table))
            if features is not None:
                feature_file=out/'features.tsv'
                feature_file.write_text(''.join(f'{bit}\t{value}\n' for bit,value in features.items()))
                env['EBPFOS_ASM_FILES_FEATURES']=str(feature_file)
            subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),'-passes=p-x86-lower,default<O2>,verify',
                '-S',source,'-o',result],env=env,check=True,capture_output=True)
            return result.read_text(),out
    def test_locked_bit_updates_use_the_atomic_old_word(self):
        for bits,suffix in ((32,'l'),(64,'q')):
            for opcode,operation in (('bts','or'),('btr','and'),('btc','xor')):
                for condition in ('c','nc'):
                    body=f'''define i8 @bit(ptr align {bits//8} %memory,i{bits} %index) {{
%v = call i8 asm sideeffect "lock; {opcode}{suffix} $2,$0", "=*m,={{@cc{condition}}},r,*m,~{{memory}},~{{flags}}"(ptr elementtype(i{bits}) %memory,i{bits} %index,ptr elementtype(i{bits}) %memory)
ret i8 %v
}}'''
                    lifted,_=self.lower(body)
                    self.assertNotIn(' asm sideeffect "lock',lifted)
                    self.assertIn(f'atomicrmw volatile {operation}',lifted)
                    self.assertIn(f'ashr i{bits}',lifted)
                    self.assertIn('seq_cst',lifted)
                    self.assertNotIn('load volatile',lifted)
                    for control in (body.replace('lock; ',''),body.replace('~{memory},',''),
                                    body.replace(f'align {bits//8}','align 1'),
                                    body.replace(f'{{@cc{condition}}}','{@ccz}'),
                                    body.replace('$2,$0',' $2,%gs:$0')):
                        retained,_=self.lower(control)
                        self.assertIn(' asm ',retained)
        lifted,_=self.lower('''define i8 @immediate(ptr align 8 %memory) {
%v = call i8 asm sideeffect "lock; btsq $$255,$0", "=*m,={@ccc},*m,~{memory}"(ptr elementtype(i64) %memory,ptr elementtype(i64) %memory)
ret i8 %v
}''')
        self.assertNotIn(' asm sideeffect "lock',lifted)
        self.assertIn('-9223372036854775808',lifted)
        self.assertNotIn('getelementptr',lifted)
    def test_configured_alternative_selects_population_count(self):
        text='''771: call __sw_hweight64
772:
.skip -(((775f-774f)-(772b-771b)) > 0) * ((775f-774f)-(772b-771b)),0x90
773:
.pushsection .altinstructions,"aM",@progbits,14
.long 771b-.
.long 774f-.
.4byte 151
.byte 773b-771b
.byte 775f-774f
.popsection
.pushsection .altinstr_replacement,"ax"
774: popcntq $1,$0
775:
.popsection'''.replace('"','\\22').replace('\n','\\0A')
        body=f'define i64 @population(i64 %x) {{\n%v = call i64 asm "{text}", "={{ax}},{{di}},~{{flags}}"(i64 %x)\nret i64 %v\n}}'
        lifted,_=self.lower(body,{151:1})
        self.assertNotIn(' asm ',lifted)
        self.assertIn('llvm.ctpop.i64',lifted)
        for features in (None,{151:0},{}):
            with self.subTest(features=features):
                control,_=self.lower(body,features)
                self.assertIn(' asm ',control)
    def test_carry_arithmetic_and_ordinary_memory_reads(self):
        bodies=[]
        for bits,suffix in ((8,'b'),(16,'w'),(32,'l'),(64,'q')):
            for opcode in ('adc','sbb'):
                for condition in ('c','nc','e','o','s','p'):
                    bodies.append(f'''define {{i{bits},i8}} @{opcode}{bits}_{condition}(i{bits} %x,ptr %memory) {{
%v = call {{i{bits},i8}} asm sideeffect "stc; {opcode}{suffix} ($2),$0", "=r,={{@cc{condition}}},r,0,~{{memory}},~{{flags}}"(ptr %memory,i{bits} %x)
ret {{i{bits},i8}} %v
}}''')
        lifted,_=self.lower('\n'.join(bodies))
        self.assertNotIn(' asm sideeffect "stc',lifted)
        self.assertIn('load volatile',lifted)
        for source in (
            '"adcq $2,$0", "=r,={@ccc},r,0"(i64 %y,i64 %x)',
            '"stc; adcq %gs:($2),$0", "=r,={@ccc},r,0"(ptr %memory,i64 %x)',
            '"stc; adcq ($2),$0; movq $0,($2)", "=r,={@ccc},r,0,~{memory}"(ptr %memory,i64 %x)',
        ):
            control,_=self.lower('define {i64,i8} @control(i64 %x,i64 %y,ptr %memory) {\n%v = call {i64,i8} asm sideeffect '+source+'\nret {i64,i8} %v\n}')
            self.assertIn(' asm ',control)
    def test_distinct_inline_objects_keep_their_own_readonly_constants(self):
        bodies=[]
        for value in (17,29):
            text=f'.pushsection .rodata,"a"\n1: .quad {value}\n.popsection\nmovq 1b(%rip),$0'
            text=text.replace('"','\\22').replace('\n','\\0A')
            bodies.append(f'define i64 @literal{value}() {{\n%v = call i64 asm sideeffect "{text}", "=r"()\nret i64 %v\n}}')
        lifted,_=self.lower('\n'.join(bodies))
        self.assertNotIn(' asm sideeffect',lifted)
        self.assertEqual(lifted.count('private constant [8 x i8]'),2)
        self.assertIn('c"\\11\\00',lifted)
        self.assertIn('c"\\1D\\00',lifted)
    def test_memory_reads_preserve_volatile_and_clobber_semantics(self):
        for effect in ('','sideeffect '):
            lifted,_=self.lower('define i64 @read(ptr %memory) {\n%v = call i64 asm '+effect+'"movq ($1),$0", "=r,r,~{memory}"(ptr %memory)\nret i64 %v\n}')
            self.assertNotIn('movq',lifted)
            self.assertIn('load '+('volatile ' if effect else '')+'i64',lifted)
            self.assertEqual(lifted.count('asm sideeffect "", "~{memory}"'),2)
    def test_bit_test_defined_and_undefined_flag_outputs(self):
        for bits,suffix in ((16,'w'),(32,'l'),(64,'q')):
            for condition in ('c','nc','e','o','p','s'):
                body=f'''define i8 @bit(i{bits} %x,i{bits} %index) {{
%v = call i8 asm "test{suffix} $1,$1; bt{suffix} $2,$1", "={{@cc{condition}}},r,r"(i{bits} %x,i{bits} %index)
ret i8 %v
}}'''
                lifted,_=self.lower(body)
                if condition in ('c','nc','e'):self.assertNotIn(' asm ',lifted)
                else:self.assertIn(' asm ',lifted)
        # I accepts 0..31. Constant 63 must use the alternative register class.
        lifted,_=self.lower('''define i8 @constant(i64 %x) {
%v = call i8 asm "btq $2,$1", "={@ccc},r,Ir"(i64 %x,i64 63)
ret i8 %v
}''')
        self.assertNotIn(' asm ',lifted)
        self.assertIn('63',lifted)
    def test_port_immediate_ranges_match_native_mc_operand_selection(self):
        body=''.join(f'''define void @port{width}_{name}() {{
call void asm sideeffect "outb $0,${{1:w}}", "{{ax}},N{{dx}}"(i8 1,i{width} {value})
ret void
}}
''' for width,name,value in [(8,'minus1',-1),(8,'max',127),(16,'max',255),(16,'large',65535)])
        with tempfile.TemporaryDirectory() as temporary:
            out=Path(temporary);source=out/'ports.ll';report=out/'inventory.json'
            source.write_text('target triple = "x86_64-pc-linux-gnu"\n'+body)
            subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),'-passes=p-x86-inline-mc-inventory',
                '-disable-output',source],env=dict(os.environ,P_X86_INLINE_MC_REPORT=str(report)),
                check=True,capture_output=True)
            inventory=json.loads(report.read_text())
            self.assertEqual(inventory['decoded_sites'],4)
            self.assertEqual(inventory['failures'],{})
            self.assertEqual({row['opcode']:row['sites'] for row in inventory['opcodes']},
                {'OUT8ir':3,'OUT8rr':1})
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
