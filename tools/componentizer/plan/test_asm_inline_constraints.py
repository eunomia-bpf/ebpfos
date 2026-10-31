#!/usr/bin/env python3
"""Host diagnostics for MC constraint binding; execution evidence is in KVM."""
import os
import base64
import ctypes
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[3]
PLUGIN=Path(os.environ.get('ASM_INLINE_PLUGIN','.build/p-inline-batch/assembly-final.so')).resolve()

class InlineConstraints(unittest.TestCase):
    def test_string_port_io_binds_indices_count_and_fixed_memory_width(self):
        for opcode,index in (('ins','di'),('outs','si')):
            for bits,suffix in ((8,'b'),(16,'w'),(32,'l')):
                for repeat in ('','rep '):
                    source=f'''define {{ptr,i64,i8,i64}} @ports(ptr %memory,i64 %count,i64 %dx) {{
%r=call {{ptr,i64,i8,i64}} asm sideeffect "cmpq $$0,%rcx; {repeat}{opcode}{suffix}", "={{ {index} }},={{cx}},={{@ccz}},={{dx}},0,1,3,~{{memory}},~{{flags}}"(ptr %memory,i64 %count,i64 %dx)
ret {{ptr,i64,i8,i64}} %r
}}
!ebpfos.koperation.bindings=!{{!0}}
!0=!{{!"{opcode}{bits}",i32 101}}
'''.replace('{ '+index+' }','{'+index+'}')
                    lifted,_=self.lower(source)
                    self.assertNotIn('"cmpq',lifted)
                    self.assertEqual(lifted.count('!ebpfos.koperation.func !'),1)
                    self.assertIn(f'!{{i32 1, i32 {bits//8}, i1 '+('true' if opcode=='ins' else 'false')+'}',lifted)
                    # A port effect preserves the native DF fact even when
                    # its own descriptor is absent. It remains unresolved.
                    preceding=source.replace('%r=call',
                        'call void asm sideeffect "outl %eax,%dx", "{ax},{dx}"(i32 7,i64 %dx)\n%r=call')
                    preserved,_=self.lower(preceding)
                    self.assertNotIn('"cmpq',preserved)
                    self.assertIn('"outl %eax,%dx"',preserved)
                    reverse,_=self.lower(source.replace('%r=call',
                        'call void asm sideeffect "std", "~{dirflag}"()\n%r=call'))
                    self.assertIn('"cmpq',reverse)
                    for control in (source.replace('i32 101','i32 0'),
                                    source.replace('asm sideeffect','asm'),
                                    source.replace(repeat+opcode+suffix,'lock; '+opcode+suffix),
                                    source.replace(repeat+opcode+suffix,'addr32 '+opcode+suffix),
                                    source.replace(repeat+opcode+suffix,'repne '+opcode+suffix)):
                        kept,_=self.lower(control)
                        self.assertIn('"cmpq',kept)
                        self.assertNotIn('!ebpfos.koperation.func !',kept)

    def test_register_port_io_preserves_flags_and_partial_accumulators(self):
        for bits,suffix,register in ((8,'b','al'),(16,'w','ax'),(32,'l','eax')):
            source=f'''define {{i64,i8,i8,i8}} @ports(i16 %port,i64 %initial,i64 %compare) {{
%r=call {{i64,i8,i8,i8}} asm sideeffect "cmpq $6,$0; out{suffix} %{register},%dx; in{suffix} %dx,%{register}", "={{ax}},={{@ccc}},={{@ccz}},={{@ccs}},{{dx}},0,r,~{{memory}},~{{flags}}"(i16 %port,i64 %initial,i64 %compare)
ret {{i64,i8,i8,i8}} %r
}}
!ebpfos.koperation.bindings=!{{!0,!1}}
!0=!{{!"in{bits}",i32 101}}
!1=!{{!"out{bits}",i32 102}}
'''
            lifted,_=self.lower(source)
            self.assertNotIn('out'+suffix+' %',lifted)
            self.assertEqual(lifted.count('!ebpfos.koperation.func !'),2)
            self.assertIn('icmp ult i64',lifted)
            for control in (source.replace('i32 101','i32 0'),
                            source.replace('i16 %port','i8 %port'),
                            source.replace('asm sideeffect','asm')):
                kept,_=self.lower(control)
                self.assertIn(' asm ',kept)
                self.assertNotIn('!ebpfos.koperation.func !',kept)

    def test_immediate_port_io_does_not_read_or_change_dx(self):
        for bits,suffix,register in ((8,'b','al'),(16,'w','ax'),(32,'l','eax')):
            for port in (0,127,128,255,-1):
                source=f'''define {{i64,i64,i8,i8,i8}} @ports(i64 %dx,i64 %initial,i64 %compare) {{
%r=call {{i64,i64,i8,i8,i8}} asm sideeffect "cmpq $7,$0; out{suffix} %{register},$${port}; in{suffix} $${port},%{register}", "={{ax}},={{dx}},={{@ccc}},={{@ccz}},={{@ccs}},0,1,r,~{{memory}},~{{flags}}"(i64 %initial,i64 %dx,i64 %compare)
ret {{i64,i64,i8,i8,i8}} %r
}}
!ebpfos.koperation.bindings=!{{!0,!1}}
!0=!{{!"in{bits}",i32 101}}
!1=!{{!"out{bits}",i32 102}}
'''
                lifted,_=self.lower(source)
                self.assertNotIn(f'out{suffix} %{register}',lifted)
                self.assertEqual(lifted.count('!ebpfos.koperation.func !'),2)
                self.assertIn(f'i64 {port&255}',lifted)
                self.assertIn('i64 %dx, 1',lifted)
                # Output-only RDX is not an initialized source register;
                # reading it after immediate IN must retain an open body.
                for probe in (source.replace('i32 101','i32 0'),
                              source.replace('asm sideeffect','asm'),
                              source.replace(f'$${port}','$$256'),
                              source.replace(',0,1,r,',',0,r,').replace('$7','$6').replace('i64 %initial,i64 %dx,i64 %compare)', 'i64 %initial,i64 %compare)')):
                    kept,_=self.lower(probe)
                    self.assertIn(' asm ',kept)
                    self.assertNotIn('!ebpfos.koperation.func !',kept)

    def test_random64_binds_value_explicit_setcc_and_all_defined_flags(self):
        for opcode in ('rdseed','rdrand'):
            for volatile in (' sideeffect',''):
                body=f'''define {{i64,i8,i8,i8,i8,i8,i8,i8}} @random() {{
%r=call {{i64,i8,i8,i8,i8,i8,i8,i8}} asm{volatile} "{opcode} $0; setc $1", "=r,=q,={{@ccc}},={{@ccnc}},={{@ccz}},={{@ccs}},={{@cco}},={{@ccp}},~{{memory}},~{{flags}}"()
ret {{i64,i8,i8,i8,i8,i8,i8,i8}} %r
}}
!ebpfos.koperation.bindings=!{{!0}}
!0=!{{!"{opcode}64",i32 101}}
'''
                lifted,_=self.lower(body)
                self.assertNotIn('"'+opcode+' $0',lifted)
                self.assertEqual(lifted.count('!ebpfos.koperation.func !'),1)
                self.assertIn('!{i32 0, i32 1, i1 true}',lifted)
                self.assertIn('i8 0',lifted)
                memory=body.replace('@random()', '@random(ptr %out)').replace(
                    '"=r,=q,','"=r,=*m,').replace('"()', '"(ptr elementtype(i8) %out)').replace(
                    '{i64,i8,i8,i8,i8,i8,i8,i8}', '{i64,i8,i8,i8,i8,i8,i8}')
                memory_lifted,_=self.lower(memory)
                self.assertNotIn('"'+opcode+' $0',memory_lifted)
                self.assertIn('store '+('volatile ' if volatile else '')+'i8',memory_lifted)
                self.assertIn('ptr %out, align 1',memory_lifted)
                for control in (body.replace('i32 101','i32 0'),
                                body.replace(opcode+' $0',opcode+' %ax'),
                                body.replace(opcode+'64','other_random64')):
                    kept,_=self.lower(control)
                    self.assertIn(opcode,kept)
                    self.assertNotIn('!ebpfos.koperation.func !',kept)

    def test_memory_requirements_distinguish_missing_bindings_and_pointer_contracts(self):
        cases = [
            ('void', 'incq $0', '=*m,*m', 'ptr elementtype(i64) %p,ptr elementtype(i64) %p', 'local_add64'),
            ('void', 'addq $1,$0', '=*m,ir,*m', 'ptr elementtype(i64) %p,i64 %value,ptr elementtype(i64) %p', 'local_add64'),
            ('i64', 'xaddq $0,$1', '=r,=*m,0,*m', 'ptr elementtype(i64) %p,i64 %value,ptr elementtype(i64) %p', 'local_add64'),
            ('i64', 'cmpxchgq $2,$1', '={ax},=*m,r,0,*m', 'ptr elementtype(i64) %p,i64 %value,i64 0,ptr elementtype(i64) %p', 'local_cmpxchg64'),
            ('i64', 'lock; cmpxchgq $2,$1', '={ax},=*m,r,0,*m', 'ptr elementtype(i64) %p,i64 %value,i64 0,ptr elementtype(i64) %p', 'atomic64'),
            ('i64', 'xchgq $0,$1', '=r,=*m,0,*m', 'ptr elementtype(i64) %p,i64 %value,ptr elementtype(i64) %p', 'atomic64'),
        ]
        with tempfile.TemporaryDirectory() as temporary:
            source = Path(temporary)/'source.ll'
            for result, instruction, constraints, arguments, descriptor in cases:
                body = (f'define {result} @body(ptr %p,i64 %value) {{\n' +
                    ('' if result=='void' else '%r=') +
                    f'call {result} asm sideeffect "{instruction}", "{constraints},~{{memory}},~{{flags}}"({arguments})\n' +
                    ('ret void' if result=='void' else 'ret i64 %r')+'\n}\n')
                source.write_text(body)
                diagnostic = subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),
                    '-passes=p-x86-require-lowered','-disable-output',source],capture_output=True,text=True)
                self.assertEqual(diagnostic.returncode,0,diagnostic.stderr)
                self.assertIn('KOperation binding missing: '+descriptor,diagnostic.stderr)
                bound = body + f'!ebpfos.koperation.bindings=!{{!0}}\n!0=!{{!"{descriptor}",i32 101}}\n'
                lifted,_=self.lower(bound)
                self.assertIn('!ebpfos.koperation.func',lifted)
                # A different duplicate memory operand is not a binding gap.
                source.write_text(body.replace('ptr %p,i64 %value','ptr %p,ptr %other,i64 %value').replace(
                    'ptr elementtype(i64) %p)', 'ptr elementtype(i64) %other)'))
                control = subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),
                    '-passes=p-x86-require-lowered','-disable-output',source],capture_output=True,text=True)
                self.assertNotIn('KOperation binding missing:',control.stderr)
            source.write_text('''define ptr @body(ptr %p,ptr %value) {
%r=call ptr asm sideeffect "lock; cmpxchgq $2,$1", "={ax},=*m,r,0,*m,~{memory},~{flags}"(ptr elementtype(i64) %p,ptr %value,ptr null,ptr elementtype(i64) %p)
ret ptr %r
}
''')
            pointer = subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),
                '-passes=p-x86-require-lowered','-disable-output',source],capture_output=True,text=True)
            self.assertIn('pointer exchange requires source alignment and typed pointer storage',pointer.stderr)
            self.assertNotIn('KOperation binding missing:',pointer.stderr)

    def test_shared_bit64_carry_requires_its_own_descriptor(self):
        for opcode,recipe in (('bts',7),('btr',6)):
            for index in ('$3','$$255'):
                for volatile in (' sideeffect',''):
                    source=f'''define {{i8,i8}} @update(ptr %memory,i64 %index) {{
%r=call {{i8,i8}} asm{volatile} "{opcode}q {index},$2", "={{@ccc}},={{@ccnc}},*m,{'Ir,' if index=='$3' else ''}~{{memory}},~{{flags}}"(ptr elementtype(i64) %memory{',i64 %index' if index=='$3' else ''})
ret {{i8,i8}} %r
}}
!ebpfos.koperation.bindings = !{{!0}}
!0 = !{{!"local_bit64_carry",i32 101}}
'''
                    lifted,_=self.lower(source)
                    self.assertNotIn('"'+opcode+'q',lifted)
                    self.assertIn(f'.byte 0xb7,0x3{recipe},',lifted)
                    self.assertEqual(lifted.count('!ebpfos.koperation.func !'),1)
                    self.assertIn('xor i8',lifted)
                    self.assertIn('!{i32 0, i32 8, i1 true}',lifted)
                    for control in (source.replace('local_bit64_carry','bit64'),
                                    source.replace('i32 101','i32 0'),
                                    source.replace('elementtype(i64)','elementtype(ptr)'),
                                    source.replace('{@ccnc}','{@ccz}'),
                                    source.replace(opcode+'q','btcq'),
                                    source.replace(opcode+'q','lock '+opcode+'q'),
                                    source.replace('asm'+volatile,'asm'+volatile+' unwind')):
                        kept,_=self.lower(control)
                        self.assertNotIn('!ebpfos.koperation.func !',kept)
                        self.assertIn('asm',kept)

    def test_shared_bit64_toggle_requires_its_own_descriptor(self):
        for index in ('$3','$$255'):
            for volatile in (' sideeffect',''):
                source=f'''define {{i8,i8}} @update(ptr %memory,i64 %index) {{
%r=call {{i8,i8}} asm{volatile} "btcq {index},$2", "={{@ccc}},={{@ccnc}},*m,{'Ir,' if index=='$3' else ''}~{{memory}},~{{flags}}"(ptr elementtype(i64) %memory{',i64 %index' if index=='$3' else ''})
ret {{i8,i8}} %r
}}
!ebpfos.koperation.bindings = !{{!0}}
!0 = !{{!"local_btc64",i32 101}}
'''
                lifted,_=self.lower(source)
                self.assertNotIn('"btcq',lifted)
                self.assertIn('.byte 0xb7,0x38,',lifted)
                self.assertIn('xor i8',lifted)
                self.assertIn('!{i32 0, i32 8, i1 true}',lifted)
                for control in (source.replace('local_btc64','bit64'),
                                source.replace('local_btc64','local_bit64_carry'),
                                source.replace('i32 101','i32 0'),
                                source.replace('elementtype(i64)','elementtype(ptr)'),
                                source.replace('{@ccnc}','{@ccz}'),
                                source.replace('btcq','lock btcq')):
                    kept,_=self.lower(control)
                    self.assertNotIn('!ebpfos.koperation.func !',kept)
                    self.assertIn('asm',kept)
        void='''define void @toggle(ptr %memory,i64 %index) {
call void asm sideeffect "btcq $1,$0", "*m,Ir,~{memory},~{flags}"(ptr elementtype(i64) %memory,i64 %index)
ret void
}
!ebpfos.koperation.bindings = !{!0}
!0 = !{!"local_btc64",i32 101}
'''
        lifted,_=self.lower(void)
        self.assertNotIn('"btcq',lifted)
        self.assertIn('.byte 0xb7,0x38,',lifted)

    def test_protected_prefetch_keeps_cmp_carry_and_checks_section_recovery(self):
        body=r'''define i64 @hint(ptr %address,i64 %a,i64 %b) {
%v=call i64 asm sideeffect "cmpq $2,$0;1:prefetcht0 ($1);2:adcq $2,$0\0A.pushsection __ex_table, \22a\22\0A.balign 4\0A.long 1b-.\0A.long 2b-.\0A.long 1\0A.popsection", "=r,r,r,0,~{flags},~{memory}"(ptr %address,i64 %b,i64 %a)
ret i64 %v
}
!ebpfos.koperation.bindings=!{!0}
!0=!{!"prefetcht0",i32 101}
'''
        lifted,_=self.lower(body)
        self.assertNotIn('__ex_table',lifted)
        self.assertIn('!ebpfos.koperation.func',lifted)
        self.assertNotIn('!ebpfos.koperation.memory',lifted)
        for control in (body.replace('i32 101','i32 0'),
                body.replace('.long 1\\0A','.long 3\\0A'),
                body.replace('.long 2b-.','.long 1b-.')):
            kept,_=self.lower(control)
            self.assertIn('__ex_table',kept)

    def test_fault_movzx_binds_exact_opcode_and_recovery_register(self):
        for dest,memory in ((16,8),(32,8),(32,16),(64,8),(64,16)):
            opcode='movz'+('b' if memory==8 else 'w')+{16:'w',32:'l',64:'q'}[dest]
            text=f'1: {opcode} $1,$0\\0A.pushsection __ex_table, \\22a\\22\\0A.balign 4\\0A.long 1b-.\\0A.long ${{2:l}}-.\\0A.long 3\\0A.popsection'
            body=f'''define i{dest} @load(ptr %p,i{dest} %old) {{
%v=callbr i{dest} asm sideeffect "{text}", "=r,*m,!i,0,~{{flags}}"(ptr elementtype(i{memory}) %p,i{dest} %old) to label %ok [label %bad]
ok: ret i{dest} %v
bad: ret i{dest} %v
}}
!ebpfos.koperation.bindings=!{{!0}}
!0=!{{!"fault_movzx{dest}rm{memory}",i32 101}}
'''
            lifted,_=self.lower(body)
            self.assertNotIn('callbr',lifted)
            self.assertIn(f'!{{i32 1, i32 {memory//8}, i1 false}}',lifted)
            self.assertIn('%old',lifted)
            for control in (body.replace('i32 101','i32 0'),
                    body.replace(f'fault_movzx{dest}rm{memory}',f'fault_mov{memory}'),
                    body.replace('.long 3\\0A','.long 20\\0A'),
                    body.replace('"=r,','"=&r,').replace(',0,~{flags}',',r,~{flags}')):
                retained,_=self.lower(control)
                self.assertIn('callbr',retained)

    def test_fault_mov_binds_linux_records_value_and_recovery_edge(self):
        for bits,suffix in ((8,'b'),(16,'w'),(32,'l'),(64,'q')):
            text=f'1: mov{suffix} $1,$0\\0A.pushsection __ex_table, \\22aM\\22, @progbits, 12\\0A.balign 4\\0A.long 1b-.\\0A.long ${{2:l}}-.\\0A.long 3\\0A.popsection'
            body=f'''define i{bits} @load(ptr %p) {{
%v=callbr i{bits} asm sideeffect "{text}", "=r,*m,!i,~{{flags}}"(ptr elementtype([100 x i8]) %p) to label %ok [label %bad]
ok: ret i{bits} %v
bad: ret i{bits} -42
}}
!ebpfos.koperation.bindings=!{{!0}}
!0=!{{!"fault_mov{bits}",i32 101}}
'''
            lifted,_=self.lower(body)
            self.assertNotIn('callbr',lifted)
            self.assertNotIn('__ex_table',lifted)
            self.assertEqual(lifted.count('!ebpfos.koperation.func !'),1)
            self.assertIn('asm.fault',lifted)
            for control in (body.replace('i32 101','i32 0'),
                            body.replace('fault_mov'+str(bits),'load32'),
                            body.replace('.long 3\\0A','.long 20\\0A'),
                            body.replace('"=r,','"=&r,').replace(
                                'bad: ret i'+str(bits)+' -42','bad: ret i'+str(bits)+' %v')):
                retained,_=self.lower(control)
                self.assertIn('callbr',retained)
                self.assertNotIn('!ebpfos.koperation.func !',retained)
            # A second ordinary load bypasses the single-instruction fast
            # path. The shared MC emitter still preserves the first load's
            # fault edge without inventing a result on its unused successor.
            sequence=body.replace('1: mov'+suffix+' $1,$0',
                '1: mov'+suffix+' $1,$0; mov'+suffix+' $1,$0').replace('"=r,','"=&r,')
            lifted,_=self.lower(sequence)
            self.assertNotIn('callbr',lifted)
            self.assertIn('!ebpfos.koperation.func !',lifted)
            direct=body.replace('"=r,','"=&r,').replace('ok: ret i'+str(bits)+' %v\nbad: ret i'+str(bits)+' -42',
                'ok: ret i'+str(bits)+' %v\nbad: %edge=phi i'+str(bits)+' [ %v, %0 ]\nret i'+str(bits)+' %edge')
            retained,_=self.lower(direct)
            self.assertIn('callbr',retained)
            # A tied destination supplies the state Linux leaves unchanged on
            # the fault edge; never synthesize that state from the loaded word.
            observed=body.replace('ptr %p)','ptr %p,i'+str(bits)+' %old)').replace(
                '!i,~{flags}','!i,0,~{flags}').replace('elementtype([100 x i8]) %p)',
                'elementtype([100 x i8]) %p,i'+str(bits)+' %old)').replace(
                'bad: ret i'+str(bits)+' -42','bad: ret i'+str(bits)+' %v')
            kept,_=self.lower(observed)
            self.assertNotIn('callbr',kept)
            self.assertIn('%old',kept)
        word='''define i64 @word(ptr %p) {
%v=call i64 asm sideeffect "1: movq $1,$0\\0A2:\\0A.pushsection __ex_table, \\22aM\\22, @progbits, 12\\0A.balign 4\\0A.long 1b-.\\0A.long 2b-.\\0A.long 20\\0A.popsection", "=r,*m,~{flags}"(ptr elementtype(i64) %p)
ret i64 %v
}
!ebpfos.koperation.bindings=!{!0}
!0=!{!"fault_mov64",i32 101}
'''
        lifted,_=self.lower(word)
        self.assertNotIn('__ex_table',lifted)
        self.assertIn('i64 0, ptr %p',lifted)
        self.assertNotIn('ptrtoint',lifted)
        self.assertEqual(lifted.count('!ebpfos.koperation.func !'),1)

    def test_late_memory_output_binds_recovery_state_without_an_extra_input(self):
        for bits,suffix in ((8,'b'),(16,'w'),(32,'l'),(64,'q')):
            text=f'1: mov{suffix} $1,$0\\0A.pushsection __ex_table, \\22aM\\22, @progbits, 12\\0A.balign 4\\0A.long 1b-.\\0A.long ${{2:l}}-.\\0A.long 3\\0A.popsection'
            body=f'''define i{bits} @load(ptr %p) {{
%v=callbr i{bits} asm sideeffect "{text}", "=r,*m,!i,~{{flags}}"(ptr elementtype(i{bits}) %p) to label %ok [label %bad]
ok: ret i{bits} %v
bad: ret i{bits} %v
}}
!ebpfos.koperation.bindings=!{{!0}}
!0=!{{!"fault_mov{bits}",i32 101}}
'''
            lifted,_=self.lower(body)
            self.assertNotIn('callbr',lifted)
            self.assertIn('ptrtoint ptr %p to i64',lifted)
            self.assertIn('!ebpfos.koperation.func !',lifted)
            self.assertNotIn('unbound.register',lifted)
            # An early write forbids address/output overlap. Its unknown
            # incoming result still cannot be observed on recovery.
            retained,_=self.lower(body.replace('"=r,','"=&r,'))
            self.assertIn('callbr',retained)
            self.assertNotIn('!ebpfos.koperation.func !',retained)

    def test_late_output_reuses_only_one_distinct_memory_address(self):
        body='''define i64 @load(ptr %p,ptr %q) {
%v=call i64 asm sideeffect "movq $1,$0; addq $2,$0", "=r,*m,*m,~{flags}"(ptr elementtype(i64) %p,ptr elementtype(i64) %q)
ret i64 %v
}'''
        lifted,_=self.lower(body)
        self.assertNotIn('movq $1',lifted)
        self.assertIn('load volatile i64, ptr %p',lifted)
        self.assertIn('load volatile i64, ptr %q',lifted)

    def test_late_output_does_not_reuse_an_indirect_output_address(self):
        body='''define i64 @load(ptr %p,ptr %out) {
%v=call i64 asm sideeffect "movq $2,$0; movq $0,$1", "=r,=*m,*m,~{memory}"(ptr elementtype(i64) %out,ptr elementtype(i64) %p)
ret i64 %v
}'''
        lifted,_=self.lower(body)
        self.assertNotIn('movq $2',lifted)
        self.assertIn('load volatile i64, ptr %p',lifted)
        self.assertIn('ptr %out, align 1',lifted)

    def test_required_lowering_reports_linux_faults_before_bpf_codegen(self):
        prefix='1: mov $1,$0\\0A2: .pushsection __ex_table, "aM", @progbits, 12\\0A.balign 4\\0A.long 1b-.\\0A.long 2b-.\\0A.long 20\\0A.popsection'
        source='define i64 @word(ptr %p) {\n%v=call i64 asm sideeffect "'+prefix.replace('"','\\22')+'", "=r,*m,~{flags}"(ptr elementtype(i64) %p)\nret i64 %v\n}\n'
        probes=[(source,'exception opcode=MOV64rm type=20')]
        probes.append((source.replace('\nret i64 %v', ', !unrelated !0\nret i64 %v')+
                       '!0=!{i32 7}\n', 'exception opcode=MOV64rm type=20'))
        probes.append((source.replace('\nret i64 %v', ', !ebpfos.asm.mc-refusal !0\nret i64 %v')+
                       '!0=!{!"recorded-opcode",!"retained refusal",i32 0}\n',
                       'opcode=recorded-opcode; retained refusal'))
        for bits,suffix in ((8,'b'),(16,'w'),(32,'l'),(64,'q')):
            assembly=f'1: mov{suffix} $1,$0\\0A.pushsection __ex_table, \\22aM\\22, @progbits, 12\\0A.balign 4\\0A.long 1b-.\\0A.long ${{2:l}}-.\\0A.long 3\\0A.popsection'
            body=f'''define i{bits} @read(ptr %p) {{
%v=callbr i{bits} asm sideeffect "{assembly}", "={'q' if bits==8 else 'r'},*m,!i,~{{flags}}"(ptr elementtype(i{bits}) %p) to label %ok [label %fault]
ok:
ret i{bits} %v
fault:
ret i{bits} 0
}}'''
            probes.append((body,f'exception opcode=MOV{bits}rm type=3'))
        probes.append(('define i32 @cpu(ptr %p) {\n%v=call i32 asm sideeffect "movl %gs:$1,$0", "=r,*m,~{flags}"(ptr elementtype(i32) %p)\nret i32 %v\n}',
                       'segmented opcode=MOV32rm'))
        with tempfile.TemporaryDirectory() as temporary:
            folder=Path(temporary);input=folder/'input.ll';output=folder/'output.bc'
            for body,reason in probes:
                input.write_text(body)
                baseline=folder/'baseline.bc'
                subprocess.run(['opt-18','-passes=verify',input,'-o',baseline],check=True)
                completed=subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),
                    '-passes=p-x86-require-lowered,verify',baseline,'-o',output],capture_output=True,text=True)
                self.assertEqual(completed.returncode,0,completed.stderr)
                self.assertIn(reason,completed.stderr)
                self.assertNotIn('PLEASE submit a bug report',completed.stderr)
                self.assertEqual(output.read_bytes(),baseline.read_bytes())
            input.write_text(probes[-1][0]+'\n'+probes[0][0])
            completed=subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),
                '-passes=p-x86-require-lowered,verify',input,'-o',output],capture_output=True,text=True)
            self.assertEqual(completed.returncode,0,completed.stderr)
            self.assertIn('segmented opcode=MOV32rm',completed.stderr)
            self.assertIn('exception opcode=MOV64rm type=20',completed.stderr)
            # Empty compiler barriers and typed KOperation proof bytes are
            # valid final BPF assembly; the diagnostic must leave them alone.
            input.write_text('''define i64 @ready(i64 %x) {
call void asm sideeffect "", "~{memory}"()
%v=call i64 asm sideeffect "MOV64rr", "=r,r"(i64 %x), !ebpfos.koperation.func !0
ret i64 %v
}
!0=!{i32 101}
''')
            completed=subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),
                '-passes=p-x86-require-lowered,verify',input,'-o',output],capture_output=True,text=True)
            self.assertEqual(completed.returncode,0,completed.stderr)

    def test_shared_void_bit64_uses_unlocked_recipes_only(self):
        for opcode,recipe in (('bts',5),('btr',4)):
            for index in ('$1','$$255'):
                source=f'''define void @update(ptr %memory,i64 %index) {{
call void asm sideeffect "{opcode}q {index},$0", "=*m,{'r,' if index=='$1' else ''}*m,~{{memory}},~{{flags}}"(ptr elementtype(i64) %memory,{'i64 %index,' if index=='$1' else ''}ptr elementtype(i64) %memory)
ret void
}}
!ebpfos.koperation.bindings = !{{!0}}
!0 = !{{!"bit64",i32 101}}
'''
                lifted,_=self.lower(source)
                self.assertNotIn('asm sideeffect "'+opcode+'q',lifted)
                self.assertIn(f'.byte 0xb7,0x3{recipe},',lifted)
                self.assertEqual(lifted.count('!ebpfos.koperation.func !'),1)
                self.assertEqual(lifted.count('asm sideeffect "", "~{memory}"'),2)
                self.assertNotIn('atomicrmw',lifted)
                self.assertNotIn('load volatile',lifted)
                self.assertNotIn('store volatile',lifted)
                precise,_=self.lower(source.replace('~{memory},',''))
                self.assertIn(f'.byte 0xb7,0x3{recipe},',precise)
                self.assertNotIn('asm sideeffect "", "~{memory}"',precise)
                for control in (source.replace('!"bit64"','!"atomic64"'),
                                source.replace('i32 101','i32 0'),
                                source.replace(opcode+'q','btcq'),
                                source.replace('elementtype(i64)','elementtype(ptr)'),
                                source.replace('elementtype(i64)','elementtype(i32)'),
                                source.replace('asm sideeffect','asm sideeffect unwind'),
                                source.replace('asm sideeffect','asm sideeffect inteldialect'),
                                source.replace('ptr %memory','ptr addrspace(1) %memory').replace('ptr elementtype','ptr addrspace(1) elementtype')):
                    retained,_=self.lower(control)
                    self.assertIn('asm sideeffect',retained)
                    self.assertNotIn('!ebpfos.koperation.func !',retained)
                flag=source.replace('define void','define i8').replace('call void','%r=call i8').replace('=*m,','=*m,={@ccc},').replace('$1,','$2,').replace('ret void','ret i8 %r')
                retained,_=self.lower(flag)
                self.assertIn('asm sideeffect "'+opcode+'q',retained)
                self.assertNotIn('!ebpfos.koperation.func !',retained)

    def test_unproved_locked_bit64_uses_existing_carry_recipes(self):
        for opcode in ('bts','btr'):
            for output,conditions in (('i8','={@ccc}'),('i8','={@ccnc}'),('{i8,i8}','={@ccc},={@ccnc}'),('void','')):
                operands=2 if output=='{i8,i8}' else 1 if output=='i8' else 0
                for index in (f'${operands+1}','$$255'):
                    source=f'''define {output} @update(ptr %memory,i64 %index) {{
{'%r=' if output!='void' else ''}call {output} asm sideeffect "lock; {opcode}q {index},$0", "=*m,{conditions+',' if conditions else ''}{'r,' if index!='$$255' else ''}*m,~{{memory}},~{{flags}}"(ptr elementtype(i64) %memory,{'i64 %index,' if index!='$$255' else ''}ptr elementtype(i64) %memory)
{'ret void' if output=='void' else 'ret '+output+' %r'}
}}
!ebpfos.koperation.bindings = !{{!0}}
!0 = !{{!"bit64",i32 101}}
'''
                    lifted,_=self.lower(source)
                    self.assertNotIn('lock;',lifted)
                    self.assertNotIn('atomicrmw',lifted)
                    self.assertIn('!ebpfos.koperation.memory !',lifted)
                    if index=='$$255':
                        self.assertNotIn('getelementptr',lifted)
                    else:
                        self.assertIn('ashr i64 %index, 6',lifted)
                        self.assertIn('getelementptr i64',lifted)
                        self.assertNotIn('getelementptr inbounds',lifted)
                    self.assertEqual(lifted.count('!ebpfos.koperation.func !'),1)
                    self.assertEqual(lifted.count('asm sideeffect "", "~{memory}"'),2)
                    precise,_=self.lower(source.replace('~{memory},',''))
                    self.assertNotIn('asm sideeffect "", "~{memory}"',precise)
                    self.assertEqual(precise.count('!ebpfos.koperation.func !'),1)
                    aligned,_=self.lower(source.replace('ptr %memory','ptr align 8 %memory'))
                    self.assertIn('atomicrmw volatile '+('or' if opcode=='bts' else 'and'),aligned)
                    self.assertNotIn('!ebpfos.koperation.func !',aligned)
                    for control in (source.replace('!"bit64"','!"atomic64"'),
                                    source.replace('i32 101','i32 0'),
                                    source.replace(opcode+'q','btcq'),
                                    source.replace('elementtype(i64)','elementtype(ptr)'),
                                    source.replace('elementtype(i64)','elementtype(i32)'),
                                    source.replace('asm sideeffect','asm sideeffect unwind'),
                                    source.replace('asm sideeffect','asm sideeffect inteldialect'),
                                    source.replace('ptr %memory','ptr addrspace(1) %memory').replace('ptr elementtype','ptr addrspace(1) elementtype')):
                        retained,_=self.lower(control)
                        self.assertIn('lock;',retained)
                        self.assertNotIn('!ebpfos.koperation.func !',retained)

    def test_lock_addsub_descriptor_keeps_wrapped_flags_and_operands(self):
        for bits,suffix in ((32,'l'),(64,'q')):
            for opcode in ('add','sub'):
                for flag in ('s','z'):
                    for operand,code,value in (('$2','r',f'i{bits} %delta'),('$$-128','',None),('$$2147483647','',None)):
                        source=f'''define i8 @update(ptr %p,i{bits} %delta) {{
%r=call i8 asm sideeffect "lock; {opcode}{suffix} {operand},$0", "=*m,={{@cc{flag}}},{code+',' if code else ''}*m,~{{memory}},~{{flags}}"(ptr elementtype(i{bits}) %p,{value+',' if value else ''}ptr elementtype(i{bits}) %p)
ret i8 %r
}}
!ebpfos.koperation.bindings = !{{!0}}
!0 = !{{!"atomic{bits}",i32 101}}
'''
                        lifted,_=self.lower(source)
                        self.assertNotIn('lock;',lifted)
                        self.assertNotIn('atomicrmw',lifted)
                        self.assertEqual(lifted.count('!ebpfos.koperation.func !'),1)
                        self.assertEqual(lifted.count('asm sideeffect "", "~{memory}"'),2)
                        precise,_=self.lower(source.replace('~{memory},',''))
                        self.assertEqual(precise.count('!ebpfos.koperation.func !'),1)
                        self.assertNotIn('asm sideeffect "", "~{memory}"',precise)
                        aligned,_=self.lower(source.replace('ptr %p',f'ptr align {bits//8} %p'))
                        self.assertIn('atomicrmw volatile '+opcode,aligned)
                        self.assertNotIn('!ebpfos.koperation.func !',aligned)
                        for control in (source.replace(f'atomic{bits}',f'atomic{96-bits}'),
                                        source.replace('i32 101','i32 0'),
                                        source.replace('asm sideeffect','asm sideeffect unwind'),
                                        source.replace('asm sideeffect','asm sideeffect inteldialect'),
                                        source.replace(f'elementtype(i{bits})','elementtype(ptr)'),
                                        source.replace(f'{{@cc{flag}}}','{@cco}'),
                                        source.replace(f'{{@cc{flag}}}','{@ccc}'),
                                        source.replace('ptr %p','ptr addrspace(1) %p').replace('ptr elementtype','ptr addrspace(1) elementtype')):
                            retained,_=self.lower(control)
                            self.assertIn('lock;',retained)
                            self.assertNotIn('!ebpfos.koperation.func !',retained)
                        for attribute in ('unwind','inteldialect'):
                            control=source.replace('~{memory},','').replace('ptr %p',f'ptr align {bits//8} %p').replace('asm sideeffect','asm sideeffect '+attribute)
                            retained,_=self.lower(control)
                            self.assertIn('lock;',retained)
                            self.assertNotIn('atomicrmw',retained)

    def test_lock_incdec_descriptor_keeps_scalar_flags_and_clobbers(self):
        for bits,suffix in ((32,'l'),(64,'q')):
            for opcode in ('inc','dec'):
                for flag in ('s','z'):
                    source=f'''define i8 @update(ptr %p) {{
%r=call i8 asm sideeffect "lock; {opcode}{suffix} $0", "=*m,={{@cc{flag}}},*m,~{{memory}},~{{flags}}"(ptr elementtype(i{bits}) %p,ptr elementtype(i{bits}) %p)
ret i8 %r
}}
!ebpfos.koperation.bindings = !{{!0}}
!0 = !{{!"atomic{bits}",i32 101}}
'''
                    lifted,_=self.lower(source)
                    self.assertNotIn('lock;',lifted)
                    self.assertNotIn('atomicrmw',lifted)
                    self.assertEqual(lifted.count('!ebpfos.koperation.func !'),1)
                    self.assertEqual(lifted.count('asm sideeffect "", "~{memory}"'),2)
                    precise,_=self.lower(source.replace('~{memory},',''))
                    self.assertNotIn('asm sideeffect "", "~{memory}"',precise)
                    self.assertEqual(precise.count('!ebpfos.koperation.func !'),1)
                    aligned,_=self.lower(source.replace('ptr %p',f'ptr align {bits//8} %p'))
                    self.assertIn('atomicrmw volatile '+('add' if opcode=='inc' else 'sub'),aligned)
                    self.assertNotIn('!ebpfos.koperation.func !',aligned)
                    for control in (source.replace(f'atomic{bits}',f'atomic{96-bits}'),
                                    source.replace('i32 101','i32 0'),
                                    source.replace('ptr %p','ptr addrspace(1) %p').replace('ptr elementtype','ptr addrspace(1) elementtype'),
                                    source.replace('asm sideeffect','asm sideeffect unwind'),
                                    source.replace('asm sideeffect','asm sideeffect inteldialect'),
                                    source.replace(f'elementtype(i{bits})','elementtype(ptr)'),
                                    source.replace(f'{{@cc{flag}}}','{@cco}')):
                        retained,_=self.lower(control)
                        self.assertIn('lock;',retained)
                        self.assertNotIn('!ebpfos.koperation.func !',retained)
                void=source.replace('define i8','define void').replace('%r=call i8','call void').replace(',={@ccz}','').replace('ret i8 %r','ret void')
                lifted,_=self.lower(void)
                self.assertNotIn('lock;',lifted)
                self.assertEqual(lifted.count('!ebpfos.koperation.func !'),1)

    def test_unproved_scalar_xchg_uses_the_implicit_lock_descriptor(self):
        for bits,suffix,modifier in ((32,'l','k'),(64,'q','q')):
            for prefix in ('','lock; '):
                source=f'''define i{bits} @exchange(ptr %p,i{bits} %replacement) {{
%r=call i{bits} asm sideeffect "{prefix}xchg{suffix} ${{0:{modifier}}},$1", "=r,=*m,0,*m,~{{memory}},~{{flags}}"(ptr elementtype(i{bits}) %p,i{bits} %replacement,ptr elementtype(i{bits}) %p)
ret i{bits} %r
}}
!ebpfos.koperation.bindings = !{{!0}}
!0 = !{{!"atomic{bits}",i32 101}}
'''
                lifted,_=self.lower(source)
                self.assertNotIn('xchg'+suffix,lifted)
                self.assertNotIn('atomicrmw',lifted)
                self.assertEqual(lifted.count('!ebpfos.koperation.func !'),1)
                self.assertEqual(lifted.count('asm sideeffect "", "~{memory}"'),2)
                precise,_=self.lower(source.replace('~{memory},',''))
                self.assertEqual(precise.count('!ebpfos.koperation.func !'),1)
                self.assertNotIn('asm sideeffect "", "~{memory}"',precise)
                aligned,_=self.lower(source.replace('ptr %p',f'ptr align {bits//8} %p'))
                self.assertIn('atomicrmw volatile xchg',aligned)
                self.assertNotIn('!ebpfos.koperation.func !',aligned)
                for control in (source.replace(f'atomic{bits}',f'atomic{96-bits}'),
                                source.replace('i32 101','i32 0'),
                                source.replace('ptr %p','ptr addrspace(1) %p').replace('ptr elementtype','ptr addrspace(1) elementtype'),
                                source.replace('asm sideeffect','asm sideeffect unwind'),
                                source.replace('asm sideeffect','asm sideeffect inteldialect'),
                                source.replace('elementtype(i'+str(bits)+')','elementtype(i8)')):
                    retained,_=self.lower(control)
                    self.assertIn('xchg'+suffix,retained)
                    self.assertNotIn('!ebpfos.koperation.func !',retained)
            if bits==64:
                pointer=source.replace('i64 @exchange','ptr @exchange').replace('i64 %replacement','ptr %replacement').replace('call i64','call ptr').replace('elementtype(i64)','elementtype(ptr)').replace('ret i64','ret ptr')
                retained,_=self.lower(pointer)
                self.assertIn('xchgq',retained)
                self.assertNotIn('!ebpfos.koperation.func !',retained)
                aligned,_=self.lower(pointer.replace('ptr %p','ptr align 8 %p'))
                self.assertIn('atomicrmw volatile xchg ptr %p, ptr %replacement',aligned)
                self.assertNotIn('ptrtoint',aligned)

    def test_unproved_lock_cmpxchg_binds_scalar_descriptor_and_zero_flag(self):
        for bits,suffix,modifier in ((32,'l','k'),(64,'q','q')):
            for result,constraints,instruction in (
                (f'i{bits}','={ax},=*m,r,0,*m',f'lock; cmpxchg{suffix} ${{2:{modifier}}},$1'),
                (f'{{i{bits},i8}}','={ax},=*m,={@ccz},r,0,*m',f'lock; cmpxchg{suffix} ${{3:{modifier}}},$1'),
                (f'{{i8,i{bits}}}','={@ccz},=*m,={ax},r,2,*m',f'lock; cmpxchg{suffix} ${{3:{modifier}}},$1')):
                source=f'''define {result} @compare(ptr %p,i{bits} %expected,i{bits} %desired) {{
%r=call {result} asm sideeffect "{instruction}", "{constraints},~{{memory}},~{{flags}}"(ptr elementtype(i{bits}) %p,i{bits} %desired,i{bits} %expected,ptr elementtype(i{bits}) %p)
ret {result} %r
}}
!ebpfos.koperation.bindings = !{{!0}}
!0 = !{{!"atomic{bits}",i32 101}}
'''
                lifted,_=self.lower(source)
                self.assertNotIn('cmpxchg'+suffix,lifted)
                self.assertNotIn('cmpxchg ptr',lifted)
                self.assertEqual(lifted.count('!ebpfos.koperation.func !'),1)
                self.assertEqual(lifted.count('asm sideeffect "", "~{memory}"'),2)
                if 'i8' in result:self.assertIn(f'icmp eq i{bits}',lifted)
                precise,_=self.lower(source.replace('~{memory},',''))
                self.assertNotIn('asm sideeffect "", "~{memory}"',precise)
                self.assertEqual(precise.count('!ebpfos.koperation.func !'),1)
                aligned,_=self.lower(source.replace('ptr %p',f'ptr align {bits//8} %p'))
                self.assertIn('cmpxchg volatile ptr',aligned)
                self.assertNotIn('!ebpfos.koperation.func !',aligned)
                for control in (source.replace(f'atomic{bits}',f'atomic{96-bits}'),
                                source.replace('i32 101','i32 0'),
                                source.replace('ptr %p','ptr addrspace(1) %p').replace('ptr elementtype','ptr addrspace(1) elementtype'),
                                source.replace('asm sideeffect','asm sideeffect unwind'),
                                source.replace('asm sideeffect','asm sideeffect inteldialect')):
                    retained,_=self.lower(control)
                    self.assertIn('cmpxchg'+suffix,retained)
                    self.assertNotIn('!ebpfos.koperation.func !',retained)
            pointer=source.replace('i64 %expected','ptr %expected').replace('i64 %desired','ptr %desired').replace('{i8,i64}','{i8,ptr}').replace('elementtype(i64)','elementtype(ptr)') if bits==64 else None
            if pointer:
                retained,_=self.lower(pointer)
                self.assertIn('cmpxchgq',retained)
                self.assertNotIn('!ebpfos.koperation.func !',retained)
                self.assertNotIn('ptrtoint',retained)

    def test_unproved_lock_xadd32_uses_the_fetch_add_descriptor_variant(self):
        source='''define i32 @exchange(ptr %p,i32 %delta) {
%old=call i32 asm sideeffect "lock; xaddl ${0:k},$1", "=r,=*m,0,*m,~{memory},~{flags}"(ptr elementtype(i32) %p,i32 %delta,ptr elementtype(i32) %p)
ret i32 %old
}
!ebpfos.koperation.bindings = !{!0}
!0 = !{!"atomic32",i32 101}
'''
        lifted,_=self.lower(source)
        self.assertNotIn('xaddl',lifted)
        self.assertNotIn('atomicrmw',lifted)
        self.assertNotIn('ptr align 4 %p',lifted)
        self.assertEqual(lifted.count('!ebpfos.koperation.func !'),1)
        self.assertEqual(lifted.count('asm sideeffect "", "~{memory}"'),2)
        precise,_=self.lower(source.replace('~{memory},',''))
        self.assertEqual(precise.count('!ebpfos.koperation.func !'),1)
        self.assertNotIn('asm sideeffect "", "~{memory}"',precise)
        aligned,_=self.lower(source.replace('ptr %p','ptr align 4 %p'))
        self.assertIn('atomicrmw volatile add',aligned)
        self.assertNotIn('!ebpfos.koperation.func !',aligned)
        for control in (source.replace('atomic32','atomic64'),
                        source.replace('atomic32','local_add32'),
                        source.replace('i32 101','i32 0'),
                        source.replace('ptr %p','ptr addrspace(1) %p').replace('ptr elementtype','ptr addrspace(1) elementtype')):
            retained,_=self.lower(control)
            self.assertIn('xaddl',retained)
            self.assertNotIn('!ebpfos.koperation.func !',retained)
            self.assertNotIn('atomicrmw',retained)

    def test_xadd_width_modifiers_preserve_the_constraint_register(self):
        for bits,suffix,modifier in ((32,'l','k'),(64,'q','q')):
            source=f'''define i{bits} @exchange(ptr align {bits//8} %p,i{bits} %delta) {{
%old=call i{bits} asm sideeffect "lock; xadd{suffix} ${{0:{modifier}}},$1", "=r,=*m,0,*m,~{{memory}},~{{flags}}"(ptr elementtype(i{bits}) %p,i{bits} %delta,ptr elementtype(i{bits}) %p)
ret i{bits} %old
}}'''
            lifted,_=self.lower(source)
            self.assertNotIn('xadd'+suffix,lifted)
            self.assertIn('atomicrmw volatile add',lifted)
            wrong=source.replace('0:'+modifier,'0:'+('q' if modifier=='k' else 'k'))
            retained,_=self.lower(wrong)
            self.assertIn('xadd'+suffix,retained)
            self.assertNotIn('atomicrmw',retained)
            tied=source.replace('${0:'+modifier+'}', '${2:'+modifier+'}')
            lifted,_=self.lower(tied)
            self.assertNotIn('xadd'+suffix,lifted)
            self.assertIn('atomicrmw volatile add',lifted)
        # The kernel combines the width modifier with its real lock section.
        source=source.replace('lock;', '.pushsection .smp_locks,\\22a\\22\\0A.balign 4\\0A.long 671f-.\\0A.popsection\\0A671:\\0Alock')
        lifted,_=self.lower(source)
        self.assertNotIn('xaddq',lifted)
        self.assertIn('atomicrmw volatile add',lifted)

    def test_unproved_lock_xadd64_uses_only_its_exact_descriptor(self):
        source='''define i64 @exchange(ptr %p,i64 %delta) {
%old=call i64 asm sideeffect "lock; xaddq $0,$1", "=r,=*m,0,*m,~{memory},~{flags}"(ptr elementtype(i64) %p,i64 %delta,ptr elementtype(i64) %p)
ret i64 %old
}
!ebpfos.koperation.bindings = !{!0}
!0 = !{!"xadd64",i32 101}
'''
        lifted,_=self.lower(source)
        self.assertNotIn('xaddq',lifted)
        self.assertNotIn('atomicrmw',lifted)
        self.assertNotIn('ptr align 8 %p',lifted)
        self.assertEqual(lifted.count('!ebpfos.koperation.func !'),1)
        self.assertEqual(lifted.count('asm sideeffect "", "~{memory}"'),2)
        precise,_=self.lower(source.replace('~{memory},',''))
        self.assertEqual(precise.count('!ebpfos.koperation.func !'),1)
        self.assertNotIn('asm sideeffect "", "~{memory}"',precise)
        aligned,_=self.lower(source.replace('ptr %p','ptr align 8 %p'))
        self.assertIn('atomicrmw volatile add',aligned)
        self.assertNotIn('!ebpfos.koperation.func !',aligned)
        for control in (source.replace('!"xadd64"','!"local_add64"'),
                        source.replace('!"xadd64"','!"atomic64"'),
                        source.replace('!0 = !{!"xadd64",i32 101}','!0 = !{!"xadd64",i32 0}'),
                        source.replace('ptr %p','ptr addrspace(1) %p').replace('ptr elementtype','ptr addrspace(1) elementtype'),
                        source.replace('asm sideeffect','asm sideeffect unwind'),
                        source.replace('i64','i32').replace('xaddq','xaddl').replace('xadd64','xadd32')):
            retained,_=self.lower(control)
            self.assertIn('xadd',retained)
            self.assertNotIn('!ebpfos.koperation.func !',retained)
            self.assertNotIn('atomicrmw',retained)

    def test_gs_loads_require_a_typed_machine_context(self):
        for bits,suffix in ((8,'b'),(16,'w'),(32,'l'),(64,'q')):
            source=f'''@word = global i{bits} 0, section ".data..percpu", align 8, !ebpfos.percpu.gs-only !0
@__per_cpu_offset = constant [2 x i64] zeroinitializer
!0 = !{{}}
define i{bits} @read() {{
%value=call i{bits} asm sideeffect "mov{suffix} %gs:$1,$0", "=r,*m,~{{memory}},~{{flags}}"(ptr elementtype(i{bits}) @word)
ret i{bits} %value
}}'''
            lifted,_=self.lower(source,passes="p-x86-lower,verify")
            self.assertIn('mov'+suffix+' %gs:',lifted)
            self.assertIn('segmented memory needs a typed machine context',lifted)
            self.assertNotIn('load volatile',lifted)
            self.assertNotIn('asm sideeffect "", "~{memory}"',lifted)
            precise,_=self.lower(source.replace('~{memory},',''),passes="p-x86-lower,verify")
            self.assertIn('mov'+suffix+' %gs:',precise)
            self.assertNotIn('asm sideeffect "", "~{memory}"',precise)
            for control in (source.replace('asm sideeffect','asm sideeffect unwind'),
                            source.replace('ret i'+str(bits)+' %value', 'ret i'+str(bits)+' %value').replace('(ptr elementtype(i'+str(bits)+') @word)','(ptr elementtype(i'+str(bits)+') @word) ["deopt"(i32 1)]')):
                retained,_=self.lower(control,passes="p-x86-lower,verify")
                self.assertIn('mov'+suffix+' %gs:',retained)
                self.assertNotIn('load volatile',retained)

    def test_xadd_preserves_source_alignment_volatility_and_clobbers(self):
        for bits,suffix in ((32,'l'),(64,'q')):
            assembly=f'%old=call i{bits} asm sideeffect "lock; xadd{suffix} $0,$1", "=r,=*m,0,*m,~{{memory}},~{{flags}}"(ptr elementtype(i{bits}) %p,i{bits} %delta,ptr elementtype(i{bits}) %p)'
            body=f'define i{bits} @exchange(ptr align {bits//8} %p,i{bits} %delta) {{\n{assembly}\nret i{bits} %old\n}}'
            lifted,_=self.lower(body)
            self.assertNotIn('xadd'+suffix,lifted)
            self.assertIn('atomicrmw volatile add',lifted)
            self.assertIn(f'seq_cst, align {bits//8}',lifted)
            self.assertEqual(lifted.count('asm sideeffect "", "~{memory}"'),2)
            precise,_=self.lower(body.replace('~{memory},',''))
            self.assertIn('atomicrmw volatile add',precise)
            self.assertNotIn('asm sideeffect "", "~{memory}"',precise)
            ordinary,_=self.lower(body.replace('asm sideeffect','asm'))
            self.assertIn('atomicrmw add',ordinary)
            self.assertNotIn('atomicrmw volatile',ordinary)
            proved=body.replace(f'ptr align {bits//8} %p','ptr %p').replace('%old=call',f'%before=load volatile i{bits},ptr %p,align {bits//8}\n%old=call')
            lifted,_=self.lower(proved)
            self.assertNotIn('xadd'+suffix,lifted)
            self.assertNotIn(f'ptr align {bits//8} %p',lifted)
            for control in (body.replace(f'align {bits//8}','align 1'),
                            proved.replace(f'align {bits//8}','align 1'),
                            proved.replace(f'%before=load volatile i{bits},ptr %p,align {bits//8}\n',''),
                            body.replace('ptr align','ptr addrspace(1) align').replace('ptr elementtype','ptr addrspace(1) elementtype'),
                            body.replace('asm sideeffect','asm sideeffect unwind')):
                retained,_=self.lower(control)
                self.assertIn('xadd'+suffix,retained)
                self.assertNotIn('atomicrmw',retained)
            bindings=f'!ebpfos.koperation.bindings = !{{!0}}\n!0 = !{{!"local_add{bits}",i32 101}}\n'
            local=body.replace('lock; ','').replace(f'align {bits//8}','align 1')+bindings
            lifted,_=self.lower(local)
            self.assertEqual(lifted.count('!ebpfos.koperation.func !'),1)
            self.assertEqual(lifted.count('asm sideeffect "", "~{memory}"'),2)
            self.assertNotIn('atomicrmw',lifted)
            self.assertNotIn(f'ptr align {bits//8} %p',lifted)

    def test_alignment_requires_a_finite_following_access_on_every_path(self):
        assembly='%old=call i64 asm sideeffect "xchgq $0,$1", "=r,=*m,0,*m,~{memory},~{flags}"(ptr elementtype(i64) %p,i64 %value,ptr elementtype(i64) %p)'
        body='define i64 @exchange(ptr %p,ptr %other,i64 %value,i1 %condition) {\nentry: '+assembly+"""
br i1 %condition,label %left,label %right
left: %a=load volatile i64,ptr %p,align 8
ret i64 %old
right: %field=getelementptr inbounds i8,ptr %p,i64 16
%b=load volatile i64,ptr %field,align 8
ret i64 %old
}
"""
        for branch in ('br i1 %condition,label %left,label %right',
                       'switch i64 %value,label %left [i64 0,label %right]'):
            source=body.replace('br i1 %condition,label %left,label %right',branch)
            lifted,_=self.lower(source)
            self.assertNotIn('xchgq',lifted)
            self.assertIn('atomicrmw volatile xchg',lifted)
        for control in (body.replace('%b=load volatile i64,ptr %field,align 8',''),
                        body.replace('ptr %field,align 8','ptr %other,align 8'),
                        body.replace('i64 16','i64 4'),
                        body.replace('right: %field','right: call void @unknown()\n%field')+'declare void @unknown() nounwind\n',
                        body.replace('right: %field','right: store volatile i8 1,ptr %other,align 1\n%field'),
                        body.replace('right: %field','right: br i1 %condition,label %right,label %event\nevent: %field'),
                        body.replace('right: %field','right: unreachable\ndead: %field')):
            retained,_=self.lower(control)
            self.assertIn('xchgq',retained)
            self.assertNotIn('atomicrmw',retained)
        guaranteed=body.replace('right: %field','right: call void @known()\n%field')+'declare void @known() nounwind willreturn\n'
        lifted,_=self.lower(guaranteed)
        self.assertNotIn('xchgq',lifted)
        # An access before a backedge is finite; an unchecked cycle is not.
        access_first=body.replace('ret i64 %old\nright:', 'br i1 %condition,label %left,label %exit\nexit: ret i64 %old\nright:')
        lifted,_=self.lower(access_first)
        self.assertNotIn('xchgq',lifted)

    def test_pointer_compare_exchange_retains_types_and_source_effects(self):
        for result,constraints,instruction in (
            ('ptr','={ax},=*m,r,0,*m,~{memory},~{flags}','lock; cmpxchgq $2,$1'),
            ('{ptr,i8}','={ax},=*m,={@ccz},r,0,*m,~{memory},~{flags}','lock; cmpxchgq $3,$1'),
            ('{i8,ptr}','={@ccz},=*m,={ax},r,2,*m,~{memory},~{flags}','lock; cmpxchgq $3,$1')):
            body=f"""define {result} @compare(ptr align 8 %p,ptr %expected,ptr %desired) {{
%r=call {result} asm sideeffect "{instruction}", "{constraints}"(ptr elementtype(ptr) %p,ptr %desired,ptr %expected,ptr elementtype(ptr) %p)
ret {result} %r
}}"""
            lifted,_=self.lower(body)
            self.assertNotIn('lock;',lifted)
            self.assertIn('cmpxchg volatile ptr %p, ptr %expected, ptr %desired',lifted)
            self.assertNotIn('ptrtoint',lifted)
            self.assertNotIn('inttoptr',lifted)
            self.assertEqual(lifted.count('asm sideeffect "", "~{memory}"'),2)
            for control in (body.replace('align 8','align 1'),
                            body.replace('lock; ',''),
                            body.replace('cmpxchgq','cmpxchgl'),
                            body.replace('$1','%gs:$1')):
                retained,_=self.lower(control)
                self.assertIn('asm sideeffect "',retained)
                self.assertNotIn('cmpxchg volatile',retained)
            nonvolatile,_=self.lower(body.replace('asm sideeffect','asm'))
            self.assertIn('cmpxchg ptr',nonvolatile)
            self.assertNotIn('cmpxchg volatile',nonvolatile)
        control=body.replace('ptr %expected','ptr addrspace(1) %expected').replace('ptr %desired','ptr addrspace(1) %desired').replace('{i8,ptr}','{i8,ptr addrspace(1)}')
        retained,_=self.lower(control)
        self.assertNotIn('cmpxchg volatile',retained)

    def test_conditional_moves_share_flags_and_register_aliases(self):
        conditions=('o','no','b','ae','e','ne','be','a','s','ns','p','np','l','ge','le','g')
        for bits,modifier in ((16,'w'),(32,'k'),(64,'q')):
            for code in conditions:
                for memory in (False,True):
                    operand='$3' if memory else '${3:'+modifier+'}'
                    source=f"""define {{i64,i8}} @choose(i64 %old,i64 %left,i64 %right,i64 %value,ptr %p) {{
%pair=call {{i64,i8}} asm sideeffect "cmp{dict(w='w',k='l',q='q')[modifier]} ${{4:{modifier}}},${{2:{modifier}}}; cmov{code}{dict(w='w',k='l',q='q')[modifier]} {operand},${{0:{modifier}}}", "=r,={{@cc{code}}},r,{('*m' if memory else 'r')},r,0,~{{memory}},~{{flags}}"(i64 %left,{('ptr elementtype(i'+str(bits)+') %p' if memory else 'i64 %value')},i64 %right,i64 %old)
ret {{i64,i8}} %pair
}}"""
                    lifted,_=self.lower(source)
                    self.assertNotIn('cmov',lifted)
                    self.assertIn('select i1',lifted)
                    if memory:
                        self.assertIn('load volatile i'+str(bits),lifted)
                        self.assertNotIn('br i1',lifted)
                    if bits==16:
                        self.assertIn('-65536',lifted)
                    elif bits==32:
                        self.assertTrue('zext i32' in lifted or '4294967295' in lifted)
        # Unbound incoming flags and segmented memory remain explicit.
        for text,arguments,constraints in (
            ('cmovbq $2,$0','i64 %old,i64 %value','=r,0,r'),
            ('cmpq $2,$1; cmovbq %gs:($3),$0','i64 %left,i64 %right,ptr %p,i64 %old','=r,r,r,r,0')):
            retained,_=self.lower('define i64 @control(i64 %old,i64 %left,i64 %right,i64 %value,ptr %p) {\n%r=call i64 asm sideeffect "'+text+'", "'+constraints+'"('+arguments+')\nret i64 %r\n}')
            self.assertIn('cmovbq',retained)

    def test_locked_logical_memory_instructions(self):
        for bits,suffix in ((32,'l'),(64,'q')):
            for operation in ('and','or','xor'):
                for operand,code in (('$2','r'),('$2','i'),('$2','e'),('$$-1',None)):
                    for flag in ('s','z'):
                        source='i'+str(bits)+' '+('%value' if code=='r' else '-1')
                        constraints='=*m,={@cc'+flag+'},'+(code+',' if code else '')+'*m,~{memory},~{flags}'
                        arguments=f'ptr elementtype(i{bits}) %p,'+(source+',' if code else '')+f'ptr elementtype(i{bits}) %p'
                        body=f'''define i8 @logical(ptr align {bits//8} %p,i{bits} %value) {{
%flag=call i8 asm sideeffect "lock; {operation}{suffix} {operand},$0", "{constraints}"({arguments})
ret i8 %flag
}}'''
                        lifted,_=self.lower(body)
                        self.assertNotIn('lock;',lifted)
                        self.assertIn('atomicrmw volatile '+operation,lifted)
                        self.assertNotIn('load volatile',lifted)
                        for control in (body.replace(f'align {bits//8}','align 1'),
                                        body.replace('lock; ',''),
                                        body.replace('~{memory},','')):
                            retained,_=self.lower(control)
                            self.assertIn('asm sideeffect',retained)
                            self.assertNotIn('atomicrmw',retained)
        # A qword memory instruction only encodes a sign-extended imm32.
        retained,_=self.lower('''define void @out_of_range(ptr align 8 %p) {
call void asm sideeffect "lock; andq $1,$0", "=*m,i,*m,~{memory},~{flags}"(ptr elementtype(i64) %p,i64 2147483648,ptr elementtype(i64) %p)
ret void
}''')
        self.assertIn('lock;',retained)
        self.assertNotIn('atomicrmw',retained)

    def test_locked_memory_alignment_from_dominating_source_access(self):
        assembly='call void asm sideeffect "lock; incq $0", "=*m,*m,~{memory},~{flags}"(ptr elementtype(i64) %p,ptr elementtype(i64) %p)'
        for prefix in ('%old=load volatile i64,ptr %p,align 8',
                       '%field=getelementptr inbounds i8,ptr %p,i64 16\n%old=load volatile i64,ptr %field,align 8',
                       'store volatile i64 0,ptr %p,align 8\n%old=add i64 0,0',
                       '%old=atomicrmw add ptr %p,i64 0 seq_cst,align 8',
                       '%pair=cmpxchg ptr %p,i64 0,i64 0 seq_cst seq_cst,align 8\n%old=extractvalue {i64,i1} %pair,0'):
            body=f'define i64 @update(ptr %p) {{\n{prefix}\n{assembly}\nret i64 %old\n}}'
            lifted,_=self.lower(body)
            self.assertNotIn('lock;',lifted)
            self.assertIn('atomicrmw volatile add',lifted)
            self.assertNotIn('ptr align 8 %p',lifted)
        for body in (
                f'define i64 @control(ptr %p) {{\n{assembly}\n%old=load volatile i64,ptr %p,align 1\nret i64 %old\n}}',
                f'define i64 @control(ptr %p,ptr %other) {{\n%old=load volatile i64,ptr %other,align 8\n{assembly}\nret i64 %old\n}}',
                f'define i64 @control(ptr %p) {{\n%old=load volatile i64,ptr %p,align 1\n{assembly}\nret i64 %old\n}}',
                f'define i64 @control(ptr %p) {{\n%old=atomicrmw add ptr %p,i64 0 seq_cst,align 1\n{assembly}\nret i64 %old\n}}',
                f'define i64 @control(ptr %p,ptr %other) {{\n%old=atomicrmw add ptr %other,i64 0 seq_cst,align 8\n{assembly}\nret i64 %old\n}}',
                f'define i64 @control(ptr %p) {{\n{assembly}\n%old=atomicrmw add ptr %p,i64 0 seq_cst,align 1\nret i64 %old\n}}',
                f'define i64 @control(ptr %p) {{\n%field=getelementptr inbounds i8,ptr %p,i64 4\n%old=load volatile i64,ptr %field,align 8\n{assembly}\nret i64 %old\n}}',
                f'define i64 @control(ptr %p,i64 %index) {{\n%field=getelementptr inbounds i8,ptr %p,i64 %index\n%old=load volatile i64,ptr %field,align 8\n{assembly}\nret i64 %old\n}}',
                f'''define void @control(ptr %p,i1 %condition) {{
entry: br i1 %condition,label %access,label %merge
access: %old=load volatile i64,ptr %p,align 8
br label %merge
merge: {assembly}
ret void
}}'''):
            retained,_=self.lower(body)
            self.assertIn('lock;',retained)
            self.assertNotIn('atomicrmw volatile',retained)

    def test_word_atomic_alignment_through_plain_constant_geps(self):
        for bits,offset in ((32,4),(64,8),(64,-8),(64,24)):
            suffix='l' if bits==32 else 'q'
            exchange=f'%old=call i{bits} asm sideeffect "xchg{suffix} $0,$1", "=r,=*m,0,*m,~{{memory}},~{{flags}}"(ptr elementtype(i{bits}) %word,i{bits} %value,ptr elementtype(i{bits}) %word)'
            compare=f'%old=call i{bits} asm sideeffect "lock; cmpxchg{suffix} $2,$1", "={{ax}},=*m,r,0,*m,~{{memory}},~{{flags}}"(ptr elementtype(i{bits}) %word,i{bits} %value,i{bits} 0,ptr elementtype(i{bits}) %word)'
            for assembly in (exchange,compare):
                for following in (False,True):
                    witness=f'%seen=load volatile i{bits},ptr %p,align {bits//8}'
                    body=f'''define i{bits} @update(ptr %p,ptr %other,i{bits} %value) {{
%word=getelementptr i8,ptr %p,i64 {offset}
{witness if not following else ''}
{assembly}
{witness if following else ''}
ret i{bits} %old
}}'''
                    lifted,_=self.lower(body)
                    text='"xchg'+suffix if assembly==exchange else '"lock; cmpxchg'+suffix
                    self.assertNotIn(text,lifted)
                    self.assertNotIn('ptr align',lifted)
                    for control in (body.replace(f'i64 {offset}',f'i64 {offset+1}'),
                                    body.replace('ptr %p,align','ptr %other,align'),
                                    body.replace(f'align {bits//8}','align 1')):
                        retained,_=self.lower(control)
                        self.assertIn(text,retained)

    def test_locked_alignment_from_divisible_source_indices(self):
        assembly='%old=call i64 asm sideeffect "xchgq $0,$1", "=r,=*m,0,*m,~{memory},~{flags}"(ptr elementtype(i64) %p,i64 %value,ptr elementtype(i64) %p)'
        for expression,element in (('%index=and i64 %input,-8','i8'),
                                   ('%index=shl i64 %input,3','i8'),
                                   ('%index=select i1 %condition,i64 0,i64 16','i8'),
                                   ('%index=add i64 %input,0','i64')):
            body=f'''define i64 @exchange(ptr %p,ptr %other,i64 %input,i64 %value,i1 %condition) {{
{expression}
%field=getelementptr inbounds {element},ptr %p,i64 %index
%before=load volatile i64,ptr %field,align 8
{assembly}
ret i64 %old
}}'''
            lifted,_=self.lower(body)
            self.assertNotIn('xchgq',lifted)
            self.assertIn('atomicrmw volatile xchg',lifted)
            for control in (body.replace('ptr %p,i64 %index','ptr %other,i64 %index'),
                            body.replace('align 8','align 4'),
                            body.replace(expression,'%index=add i64 %input,0').replace(element+',ptr','i8,ptr')):
                retained,_=self.lower(control)
                self.assertIn('xchgq',retained)
                self.assertNotIn('atomicrmw',retained)
        selected='''define i64 @exchange(ptr %p,ptr %other,i64 %value,i1 %condition) {
%field=getelementptr inbounds i8,ptr %p,i64 16
%choice=select i1 %condition,ptr %p,ptr %field
%before=load volatile i64,ptr %choice,align 8
'''+assembly+'''
ret i64 %old
}'''
        lifted,_=self.lower(selected)
        self.assertNotIn('xchgq',lifted)
        for control in (selected.replace('i64 16','i64 4'),
                        selected.replace('ptr %field\n','ptr %other\n')):
            retained,_=self.lower(control)
            self.assertIn('xchgq',retained)
        # Identical selected SSA pointers retain their access fact even when
        # their alternatives name different objects.
        same=selected.replace('ptr %field\n','ptr %other\n').replace(
            assembly,assembly.replace('elementtype(i64) %p','elementtype(i64) %choice'))
        lifted,_=self.lower(same)
        self.assertNotIn('xchgq',lifted)
        displaced='''define i64 @exchange(ptr %p,i64 %input,i64 %value) {
%aligned=and i64 %input,-8
%index=or i64 %aligned,4
%field=getelementptr inbounds i8,ptr %p,i64 %index
%before=load volatile i64,ptr %field,align 8
'''+assembly+'''
ret i64 %old
}'''
        retained,_=self.lower(displaced)
        self.assertIn('xchgq',retained)

    def test_locked_alignment_requires_every_incoming_path(self):
        for bits,suffix in ((32,'l'),(64,'q')):
            assembly=f'%old=call i{bits} asm sideeffect "xchg{suffix} $0,$1", "=r,=*m,0,*m,~{{memory}},~{{flags}}"(ptr elementtype(i{bits}) %p,i{bits} %value,ptr elementtype(i{bits}) %p)'
            body=f'''define i{bits} @merge(ptr %p,ptr %other,i{bits} %value,i1 %condition) {{
entry: br i1 %condition,label %left,label %right
left: %a=load volatile i{bits},ptr %p,align {bits//8}
br label %join
right: %field=getelementptr inbounds i8,ptr %p,i64 16
%b=load volatile i{bits},ptr %field,align {bits//8}
br label %join
join: {assembly}
ret i{bits} %old
}}'''
            for source in (body,body.replace('br label %join\nright:',
                         'br i1 %condition,label %join,label %join\nright:')):
                lifted,_=self.lower(source)
                self.assertNotIn('xchg'+suffix,lifted)
                self.assertIn('atomicrmw volatile xchg',lifted)
            for control in (body.replace(f'%b=load volatile i{bits},ptr %field,align {bits//8}',''),
                            body.replace(f'ptr %field,align {bits//8}','ptr %field,align 1'),
                            body.replace('getelementptr inbounds i8,ptr %p','getelementptr inbounds i8,ptr %other'),
                            body.replace('i64 16','i64 1')):
                retained,_=self.lower(control)
                self.assertIn('xchg'+suffix,retained)
                self.assertNotIn('atomicrmw',retained)
            # A cycle that can bypass the access cannot prove the first iteration.
            loop=f'''define i{bits} @loop(ptr %p,i{bits} %value,i1 %repeat) {{
entry: br label %header
header: {assembly}
br i1 %repeat,label %header,label %access
access: %a=load volatile i{bits},ptr %p,align {bits//8}
br i1 %repeat,label %header,label %exit
exit: ret i{bits} %old
}}'''
            retained,_=self.lower(loop)
            self.assertIn('xchg'+suffix,retained)
            # The merge fact can flow through a loop once all entry paths
            # establish it, without requiring one individual dominating load.
            loop=body.replace('join: '+assembly+'\nret i'+str(bits)+' %old',
                'join: br label %header\nheader: '+assembly+'\nbr i1 %condition,label %header,label %exit\nexit: ret i'+str(bits)+' %old')
            lifted,_=self.lower(loop)
            self.assertNotIn('xchg'+suffix,lifted)
            self.assertIn('atomicrmw volatile xchg',lifted)

    def test_locked_alignment_from_guaranteed_following_access(self):
        assembly='call void asm sideeffect "lock; incq $0", "=*m,*m,~{memory},~{flags}"(ptr elementtype(i64) %p,ptr elementtype(i64) %p)'
        for access in ('%old=load volatile i64,ptr %p,align 8',
                       'store volatile i64 0,ptr %p,align 8',
                       '%old=atomicrmw add ptr %p,i64 0 seq_cst,align 8',
                       '%old=cmpxchg ptr %p,i64 0,i64 0 seq_cst seq_cst,align 8',
                       'call void @llvm.memset.p0.i64(ptr align 8 %p,i8 0,i64 8,i1 false)',
                       '%field=getelementptr inbounds i8,ptr %p,i64 16\n%old=load volatile i64,ptr %field,align 8'):
            body=f'''declare void @llvm.memset.p0.i64(ptr,i8,i64,i1 immarg)
define void @update(ptr %p) {{
{assembly}
{access}
ret void
}}'''
            lifted,_=self.lower(body)
            self.assertNotIn('lock;',lifted)
            self.assertIn('atomicrmw volatile add',lifted)
            # Returning and unwinding are separate obligations. A call must
            # meet both before a subsequent access can constrain this site.
            for attributes in ('', 'nounwind', 'willreturn'):
                stopped=body.replace('define void @update',
                    f'declare void @may_leave() {attributes}\ndefine void @update')
                stopped=stopped.replace(assembly,assembly+'\ncall void @may_leave()')
                retained,_=self.lower(stopped)
                self.assertIn('lock;',retained)
            continuing=body.replace('define void @update',
                'declare void @returns() nounwind willreturn\ndefine void @update')
            continuing=continuing.replace(assembly,assembly+'\ncall void @returns()')
            lifted,_=self.lower(continuing)
            self.assertNotIn('lock;',lifted)
            for control in (body.replace('align 8','align 1'),
                            body.replace('i64 16','i64 4'),
                            body.replace('i64 8,i1 false','i64 0,i1 false')):
                if control==body:continue
                retained,_=self.lower(control)
                self.assertIn('lock;',retained)
        conditional=f'''define void @control(ptr %p,i1 %condition) {{
entry: {assembly}
br i1 %condition,label %access,label %exit
access: %old=load volatile i64,ptr %p,align 8
br label %exit
exit: ret void
}}'''
        retained,_=self.lower(conditional)
        self.assertIn('lock;',retained)
        # A volatile store supplies its own alignment, but LLVM does not
        # guarantee that execution reaches an access after that store.
        stopped=f'''define void @control(ptr %p) {{
{assembly}
store volatile i8 0,ptr %p,align 1
%old=load volatile i64,ptr %p,align 8
ret void
}}'''
        retained,_=self.lower(stopped)
        self.assertIn('lock;',retained)

    def test_locked_alignment_from_nonempty_source_memory_intrinsics(self):
        assembly='call void asm sideeffect "lock; incq $0", "=*m,*m,~{memory},~{flags}"(ptr elementtype(i64) %p,ptr elementtype(i64) %p)'
        for operation in ('memcpy','memmove','memset'):
            declaration=(f'declare void @llvm.{operation}.p0.p0.i64(ptr,ptr,i64,i1 immarg)' if operation!='memset' else
                         'declare void @llvm.memset.p0.i64(ptr,i8,i64,i1 immarg)')
            for role in ('destination','source') if operation!='memset' else ('destination',):
                copy=(f'call void @llvm.{operation}.p0.p0.i64(ptr align 8 '+('%p,ptr %other' if role=='destination' else '%other,ptr align 8 %p')+',i64 64,i1 false)' if operation!='memset' else
                      'call void @llvm.memset.p0.i64(ptr align 8 %p,i8 0,i64 64,i1 false)')
                body=f'''{declaration}
define void @update(ptr %p,ptr %other,i64 %length) {{
{copy}
{assembly}
ret void
}}'''
                lifted,_=self.lower(body)
                self.assertNotIn('lock;',lifted)
                self.assertIn('atomicrmw volatile add',lifted)
                following=body.replace(copy+'\n','').replace(assembly,assembly+'\n'+copy)
                lifted,_=self.lower(following)
                self.assertNotIn('lock;',lifted)
                self.assertIn('atomicrmw volatile add',lifted)
                for control in (body.replace('i64 64','i64 0'),
                                body.replace('i64 64','i64 %length'),
                                body.replace('align 8','align 1')):
                    retained,_=self.lower(control)
                    self.assertIn('lock;',retained)
                    self.assertNotIn('atomicrmw volatile',retained)

    def test_locked_compare_exchange_requires_proved_alignment(self):
        for bits,suffix in ((32,'l'),(64,'q')):
            body=f'''define {{i8,i{bits}}} @compare(ptr %p,i{bits} %expected,i{bits} %value) {{
%before=load volatile i{bits},ptr %p,align {bits//8}
%old=call {{i8,i{bits}}} asm sideeffect "lock; cmpxchg{suffix} $3,$1", "={{@ccz}},=*m,={{ax}},r,*m,2,~{{memory}},~{{flags}}"(ptr elementtype(i{bits}) %p,i{bits} %value,ptr elementtype(i{bits}) %p,i{bits} %expected)
ret {{i8,i{bits}}} %old
}}'''
            lifted,_=self.lower(body)
            self.assertNotIn('lock;',lifted)
            self.assertIn('cmpxchg volatile ptr',lifted)
            for control in (body.replace(f'%before=load volatile i{bits},ptr %p,align {bits//8}', ''),
                            body.replace(f'align {bits//8}', 'align 1')):
                retained,_=self.lower(control)
                self.assertIn('lock;',retained)
                self.assertNotIn('cmpxchg volatile ptr',retained)

    def test_memory_exchange_requires_alignment_and_preserves_source_clobber(self):
        for bits,suffix in ((32,'l'),(64,'q')):
            for prefix in ('','lock; '):
                body=f'''define i{bits} @exchange(ptr %p,i{bits} %replacement) {{
%before=load volatile i{bits},ptr %p,align {bits//8}
%old=call i{bits} asm sideeffect "{prefix}xchg{suffix} $0,$1", "=r,=*m,0,*m,~{{memory}},~{{flags}}"(ptr elementtype(i{bits}) %p,i{bits} %replacement,ptr elementtype(i{bits}) %p)
ret i{bits} %old
}}'''
                lifted,_=self.lower(body)
                self.assertNotIn('xchg'+suffix,lifted)
                self.assertIn('atomicrmw volatile xchg',lifted)
                self.assertEqual(lifted.count('asm sideeffect "", "~{memory}"'),2)
                for control in (body.replace(f'%before=load volatile i{bits},ptr %p,align {bits//8}', ''),
                                body.replace(f'align {bits//8}','align 1'),
                                body.replace('ptr %p','ptr addrspace(1) %p').replace('ptr elementtype','ptr addrspace(1) elementtype')):
                    retained,_=self.lower(control)
                    self.assertIn('xchg'+suffix,retained)
                    self.assertNotIn('atomicrmw',retained)
                precise,_=self.lower(body.replace('~{memory},',''))
                self.assertIn('atomicrmw volatile xchg',precise)
                self.assertNotIn('asm sideeffect "", "~{memory}"',precise)
                # A register calculation exposes an aligned field only after
                # ordinary optimization; the late rule repeats the same proof.
                delayed=body.replace('define i'+str(bits)+' @exchange(ptr %p,',
                    '@words=global [2 x i'+str(bits)+'] zeroinitializer,align '+str(bits//8)+'\ndefine i'+str(bits)+' @exchange(i64 %input,')
                delayed=delayed.replace(f'%before=load volatile i{bits},ptr %p,align {bits//8}',
                    f'%index=and i64 %input,1\n%p=call ptr asm "leaq ($1,$2,{bits//8}),$0", "=r,r,r,~{{flags}}"(ptr @words,i64 %index)')
                early,_=self.lower(delayed)
                self.assertIn('xchg'+suffix,early)
                late,_=self.lower(delayed,passes='p-x86-lower,default<O2>,p-x86-memory-lower,verify')
                self.assertNotIn('xchg'+suffix,late)
                self.assertIn('atomicrmw volatile xchg',late)
        # The compiler clobber must retain unrelated source observations.
        observed='''@observed=global i64 0
@cell=global i64 0,align 8
define i64 @observe(i64 %replacement) {
%before=load i64,ptr @observed
%old=call i64 asm sideeffect "xchgq $0,$1", "=r,=*m,0,*m,~{memory},~{flags}"(ptr elementtype(i64) @cell,i64 %replacement,ptr elementtype(i64) @cell)
%after=load i64,ptr @observed
%difference=sub i64 %after,%before
%result=xor i64 %difference,%old
ret i64 %result
}'''
        lifted,_=self.lower(observed)
        self.assertEqual(lifted.count('load i64, ptr @observed'),2)
        self.assertEqual(lifted.count('asm sideeffect "", "~{memory}"'),2)

    def test_separate_lock_prefix_binds_to_one_memory_instruction(self):
        for bits,suffix in ((32,'l'),(64,'q')):
            for opcode,operation in (('inc','add'),('dec','sub'),('add','add'),('sub','sub'),('or','or')):
                binary=opcode in ('add','sub','or')
                operands=f'ptr elementtype(i{bits}) %p'+(f',i{bits} %value' if binary else '')+f',ptr elementtype(i{bits}) %p'
                constraints='=*m,'+('r,' if binary else '')+'*m,~{memory},~{flags}'
                instruction=f'{opcode}{suffix} '+('$1,$0' if binary else '$0')
                body=f'''define void @update(ptr align {bits//8} %p,i{bits} %value) {{
call void asm sideeffect "lock; {instruction}", "{constraints}"({operands})
ret void
}}'''
                lifted,_=self.lower(body)
                self.assertNotIn('lock;',lifted)
                self.assertIn('atomicrmw volatile '+operation,lifted)
                for control in (body.replace(f'ptr align {bits//8} %p','ptr align 1 %p'),
                                body.replace('lock; ','lock; lock '),
                                body.replace(instruction,instruction+'; '+instruction)):
                    retained,_=self.lower(control)
                    self.assertIn('lock;',retained)
                    self.assertNotIn('atomicrmw',retained)
        # The same normalization serves old-value and flag-output bindings.
        for source in ('''define i64 @exchange(ptr align 8 %p,i64 %value) {
%old=call i64 asm sideeffect "lock; xaddq $0,$1", "=r,=*m,0,*m,~{memory},~{flags}"(ptr elementtype(i64) %p,i64 %value,ptr elementtype(i64) %p)
ret i64 %old
}''', '''define {i8,i64} @compare(ptr align 8 %p,i64 %expected,i64 %value) {
%old=call {i8,i64} asm sideeffect "lock; cmpxchgq $3,$1", "={@ccz},=*m,={ax},r,*m,2,~{memory},~{flags}"(ptr elementtype(i64) %p,i64 %value,ptr elementtype(i64) %p,i64 %expected)
ret {i8,i64} %old
}'''):
            lifted,_=self.lower(source)
            self.assertNotIn('lock;',lifted)
            self.assertTrue('atomicrmw' in lifted or 'cmpxchg' in lifted)

    def test_legacy_table_cannot_bypass_mc_memory_checks(self):
        # These are real rejected families: unknown/insufficient alignment
        # for LOCK and shared storage for an unlocked bit update. The old
        # template path guessed alignment or split the single instruction.
        for instruction,constraints,signature,rule,arguments in (
                ('lock; incl $0','=*m,*m,~{memory},~{flags}',
                 'void (ptr, ptr)','atomic_incdec',
                 'ptr elementtype(i32) %p,ptr elementtype(i32) %p'),
                ('btsq $1,$0','*m,r,~{memory},~{flags}',
                 'void (ptr, i64)','kop_bit64_set_nolock',
                 'ptr elementtype(i64) %p,i64 %index')):
            fields=['1','asm','legacy',*[base64.b64encode(value.encode()).decode()
                    for value in (instruction,constraints,signature)],
                    '1','call','1','1','1',rule]
            table='\t'.join(fields)+'\n'
            body=f'''define void @control(ptr align 1 %p,i64 %index) {{
call void asm sideeffect "{instruction}", "{constraints}"({arguments})
ret void
}}'''
            with self.subTest(instruction=instruction):
                lifted,_=self.lower(body,legacy_table=table)
                self.assertIn('asm sideeffect "'+instruction,lifted)
                self.assertNotIn('atomicrmw',lifted)
                self.assertNotIn('load volatile',lifted)
                self.assertNotIn('store volatile',lifted)

    def test_locked_byte_masks_require_an_initialized_aligned_integer_cell(self):
        for operation in ('or','and','xor'):
            for bits in (32,64):
                for offset in range(bits//8):
                    with self.subTest(operation=operation,bits=bits,offset=offset):
                        body=f'''@word = global i{bits} 0, align 8
 define void @update(i8 %mask) {{
 call void asm sideeffect "lock {operation}b $1,$0", "=*m,iq,*m,~{{memory}},~{{flags}}"(ptr elementtype(i8) getelementptr(i8,ptr @word,i64 {offset}),i8 %mask,ptr elementtype(i8) getelementptr(i8,ptr @word,i64 {offset}))
 ret void
 }}'''
                        lifted,_=self.lower(body)
                        self.assertNotIn('lock '+operation+'b',lifted)
                        self.assertIn('atomicrmw volatile '+operation,lifted)
                        self.assertIn('i32',lifted)
                        self.assertIn('seq_cst, align 4',lifted)
                        self.assertNotIn('atomicrmw volatile '+operation+' ptr @word, i8',lifted)
        promoted='''@word = global i32 0, align 4
 define void @promoted(i64 %mask) {
 call void asm sideeffect "lock; orb ${1:b},$0", "=*m,iq,*m,~{memory},~{flags}"(ptr elementtype(i8) @word,i64 %mask,ptr elementtype(i8) @word)
 ret void
 }'''
        lifted,_=self.lower(promoted)
        self.assertNotIn('lock;',lifted)
        self.assertIn('trunc i64 %mask to i32',lifted)
        self.assertRegex(lifted,r'and i32 %\w+, 255')
        self.assertIn('atomicrmw volatile or',lifted)
        baseline='''@word = global i32 0, align 4
 define void @control(i8 %mask) {
 call void asm sideeffect "lock orb $1,$0", "=*m,iq,*m,~{memory},~{flags}"(ptr elementtype(i8) @word,i8 %mask,ptr elementtype(i8) @word)
 ret void
 }'''
        array,_=self.lower(baseline.replace(baseline.splitlines()[0],
            '@word = global [4 x i8] zeroinitializer, align 4'))
        self.assertNotIn('lock orb',array)
        self.assertIn('atomicrmw volatile or',array)
        for replacement in ('@word = external global i32, align 4',
                            '@word = global i32 undef, align 4',
                            '@word = global i32 0, align 1',
                            '@word = global ptr null, align 8',
                            '@word = global i32 0, section ".data..percpu", align 4'):
            retained,_=self.lower(baseline.replace(baseline.splitlines()[0],replacement))
            self.assertIn('lock orb',retained)
        for replacement in (baseline.replace('lock orb','orb'),
                            baseline.replace('lock orb $1,$0','lock orb $1,$0; incb $0')):
            retained,_=self.lower(replacement)
            self.assertIn('asm sideeffect',retained)

    def test_locked_byte_masks_reuse_a_dominating_scalar_region(self):
        for bits in (32,64):
            for offset in range(bits//8):
                for operation in ('or','and','xor'):
                    access=f'%before=load volatile i{bits},ptr %p,align {bits//8}'
                    assembly=f'call void asm sideeffect "lock; {operation}b $1,$0", "=*m,i,*m,~{{memory}},~{{flags}}"(ptr elementtype(i8) %byte,i32 128,ptr elementtype(i8) %byte)'
                    body=f'''define i{bits} @update(ptr %p,ptr %other) {{
{access}
%byte=getelementptr inbounds i8,ptr %p,i64 {offset}
{assembly}
ret i{bits} %before
}}'''
                    lifted,_=self.lower(body)
                    self.assertNotIn('lock;',lifted)
                    self.assertIn('atomicrmw volatile '+operation,lifted)
                    self.assertNotIn(f'ptr align {bits//8} %p',lifted)
                    for control in (body.replace(access,''),
                                    body.replace(access,access.replace('ptr %p','ptr %other')),
                                    body.replace(access,access.replace(f'align {bits//8}','align 1')),
                                    body.replace(f'i64 {offset}',f'i64 {bits//8}'),
                                    body.replace(f'i64 {offset}','i64 -1')):
                        retained,_=self.lower(control.replace(f'ret i{bits} %before',f'ret i{bits} 0'))
                        self.assertIn('lock;',retained)
                        self.assertNotIn('atomicrmw',retained)
                    following=body.replace(access+'\n','').replace(assembly,assembly+'\n'+access)
                    lifted,_=self.lower(following)
                    self.assertNotIn('lock;',lifted)
                    self.assertIn('atomicrmw volatile',lifted)
        # The aligned scalar store supplies the same complete source region.
        stored=body.replace(access,f'store volatile i{bits} 0,ptr %p,align {bits//8}').replace(f'ret i{bits} %before',f'ret i{bits} 0')
        lifted,_=self.lower(stored)
        self.assertNotIn('lock;',lifted)
        conditional=f'''define void @conditional(ptr %p,i1 %condition) {{
entry: br i1 %condition,label %read,label %merge
read: %before=load volatile i64,ptr %p,align 8
br label %merge
merge: %byte=getelementptr inbounds i8,ptr %p,i64 1
{assembly}
ret void
}}'''
        retained,_=self.lower(conditional)
        self.assertIn('lock;',retained)
        self.assertNotIn('atomicrmw',retained)
        # A dynamic GEP cannot bypass the known global pointer-slot type.
        pointer_slots='''@slots=global [2 x ptr] zeroinitializer,align 8
define void @pointer_slots(i64 %input) {
%index=and i64 %input,1
%p=getelementptr inbounds [2 x ptr],ptr @slots,i64 0,i64 %index
%before=load volatile i64,ptr %p,align 8
%byte=getelementptr inbounds i8,ptr %p,i64 1
call void asm sideeffect "lock; orb $1,$0", "=*m,i,*m,~{memory},~{flags}"(ptr elementtype(i8) %byte,i32 128,ptr elementtype(i8) %byte)
ret void
}'''
        retained,_=self.lower(pointer_slots)
        self.assertIn('lock;',retained)
        self.assertNotIn('atomicrmw',retained)

    def test_late_memory_lowering_reuses_optimized_register_addresses(self):
        for bits,suffix in ((32,'l'),(64,'q')):
            for operation in ('inc','dec','add','sub'):
                for flag in ('s','z'):
                    operand='$2,$0' if operation in ('add','sub') else '$0'
                    constraints='=*m,={@cc'+flag+'},'+('r,' if operation in ('add','sub') else '')+'*m,~{memory},~{flags}'
                    arguments=f'ptr elementtype(i{bits}) %p,'+(f'i{bits} %delta,' if operation in ('add','sub') else '')+f'ptr elementtype(i{bits}) %p'
                    body=f'''@words=global [2 x i{bits}] zeroinitializer,align {bits//8}
define i8 @late(i64 %input,i{bits} %delta) {{
%index=and i64 %input,1
%p=call ptr asm "leaq ($1,$2,{bits//8}),$0", "=r,r,r,~{{flags}}"(ptr @words,i64 %index)
%flag=call i8 asm sideeffect "lock; {operation}{suffix} {operand}", "{constraints}"({arguments})
ret i8 %flag
}}'''
                    early,_=self.lower(body)
                    self.assertIn('lock;',early)
                    late,_=self.lower(body,passes='p-x86-lower,default<O2>,p-x86-memory-lower,verify')
                    self.assertNotIn('lock;',late)
                    self.assertIn('atomicrmw volatile',late)
                    self.assertNotIn('load volatile',late)
                    controls=[body.replace(f'align {bits//8}','align 1'),
                              body.replace(f'{operation}{suffix} {operand}',f'{operation}{suffix} {operand}; .byte 0x90')]
                    precise,_=self.lower(body.replace('~{memory},',''),passes='p-x86-lower,default<O2>,p-x86-memory-lower,verify')
                    self.assertNotIn('lock;',precise)
                    self.assertNotIn('asm sideeffect "", "~{memory}"',precise)
                    for control in controls:
                        retained,_=self.lower(control,passes='p-x86-lower,default<O2>,p-x86-memory-lower,verify')
                        self.assertIn('lock;',retained)
                        self.assertNotIn('atomicrmw',retained)
        # Each visit applies the same private-word bounds, not the old split.
        body='''define i64 @private(i64 %input,i64 %initial) {
%p=alloca i64,align 8
store i64 %initial,ptr %p,align 8
%source=or i64 %input,128
%index=call i64 asm "bsfq $1,$0", "=r,r,~{flags}"(i64 %source)
call void asm sideeffect "btsq $1,$0", "*m,r,~{memory},~{flags}"(ptr elementtype(i64) %p,i64 %index)
%out=load i64,ptr %p,align 8
ret i64 %out
}'''
        early,_=self.lower(body)
        self.assertIn('btsq',early)
        late,_=self.lower(body,passes='p-x86-lower,default<O2>,p-x86-memory-lower,verify')
        self.assertNotIn('btsq',late)
        self.assertIn('load volatile',late)
        retained,_=self.lower(body.replace('i64 %index)','i64 %input)'),
                              passes='p-x86-lower,default<O2>,p-x86-memory-lower,verify')
        self.assertIn('btsq',retained)
        self.assertNotIn('load volatile',retained)
        repeated,_=self.lower(body,passes='p-x86-lower,default<O2>,p-x86-memory-lower,p-x86-memory-lower,verify')
        stable=lambda text:[line for line in text.splitlines() if not
                            (line.startswith('; ModuleID') or line.startswith('source_filename'))]
        self.assertEqual(stable(late),stable(repeated))

    def test_private_bit_updates_return_carry_within_the_same_allocation(self):
        declarations='@published=global ptr null\ndeclare void @escape(ptr)\n'
        cases=[]
        for bits,suffix in ((32,'l'),(64,'q')):
            for opcode in ('bts','btr','btc'):
                for first in (False,True):
                    for extent in (-1,0,1):
                        constraints=('={@ccc},=*m' if first else '=*m,={@ccc}')+',r,*m,~{memory},~{flags}'
                        memory_operand=1 if first else 0
                        name='private_'+str(len(cases))
                        body=f'''define i8 @{name}(i{bits} %input) {{
%words=alloca [3 x i{bits}],align {bits//8}
store [3 x i{bits}] zeroinitializer,ptr %words,align {bits//8}
%p=getelementptr inbounds [3 x i{bits}],ptr %words,i64 0,i64 1
%bit=and i{bits} %input,{bits-1}
%index=add i{bits} %bit,{extent*bits}
%flag=call i8 asm sideeffect "{opcode}{suffix} $2,${memory_operand}", "{constraints}"(ptr elementtype(i{bits}) %p,i{bits} %index,ptr elementtype(i{bits}) %p)
ret i8 %flag
}}'''
                        cases.append(body)
                        lifted,_=self.lower(body)
                        self.assertNotIn(' asm sideeffect "'+opcode,lifted)
                        self.assertNotIn('atomicrmw',lifted)
                        for control in (body.replace(f'and i{bits} %input,{bits-1}',f'add i{bits} %input,0'),
                                        body.replace(f',{extent*bits}\n',f',{3*bits}\n'),
                                        body.replace('%flag=call','store ptr %p,ptr @published\n%flag=call'),
                                        body.replace('%flag=call','call void @escape(ptr %p)\n%flag=call'),
                                        body.replace('~{memory},',''),
                                        body.replace('{@ccc}','{@ccz}')):
                            retained,_=self.lower(declarations+control)
                            self.assertIn(' asm sideeffect "'+opcode,retained)
        # Data directives cannot silently add bytes outside the MC instruction.
        for extra in ('; .byte 0x90', '; .long 0', '; .pushsection .discard; .byte 0; .popsection'):
            retained,_=self.lower(cases[0].replace('btsl $2,$0', 'btsl $2,$0'+extra))
            self.assertIn('btsl',retained)
        # Immediate bit indices wrap in this word; they never select word 7.
        both='''define {i8,i8} @both(i64 %input) {
%p=alloca i64,align 8
store i64 %input,ptr %p,align 8
%flags=call {i8,i8} asm sideeffect "btcq $$255,$0", "=*m,={@ccc},={@ccnc},*m,~{memory},~{flags}"(ptr elementtype(i64) %p,ptr elementtype(i64) %p)
ret {i8,i8} %flags
}'''
        lifted,_=self.lower(both)
        self.assertNotIn('btcq',lifted)
        self.assertNotIn('atomicrmw',lifted)
        escaped,_=self.lower(declarations+both.replace('%flags=call','store ptr %p,ptr @published\n%flags=call'))
        self.assertIn('btcq',escaped)
        shared,_=self.lower(both.replace('define {i8,i8} @both(i64 %input)',
                                       'define {i8,i8} @both(ptr %p,i64 %input)').replace('%p=alloca i64,align 8',''))
        self.assertIn('btcq',shared)
        # The old void form also needs a proved effective private word.
        legacy='''define void @legacy(i64 %input) {
%p=alloca i64,align 8
%index=and i64 %input,63
call void asm sideeffect "btsq $1,$0", "*m,r,~{memory},~{flags}"(ptr elementtype(i64) %p,i64 %index)
ret void
}'''
        lifted,_=self.lower(legacy)
        self.assertNotIn('btsq',lifted)
        unbounded,_=self.lower(legacy.replace('and i64 %input,63','add i64 %input,0'))
        self.assertIn('btsq',unbounded)
        loop='''define i8 @loop(i64 %input) {
entry:
%p=alloca i64,align 8
store i64 %input,ptr %p,align 8
br label %body
body:
%iteration=phi i32 [0,%entry],[%next,%body]
%set=call i8 asm sideeffect "btsq $2,$1", "={@ccc},*m,r,~{memory},~{flags}"(ptr elementtype(i64) %p,i64 62)
%clear=call i8 asm sideeffect "btrq $2,$1", "={@ccnc},*m,r,~{memory},~{flags}"(ptr elementtype(i64) %p,i64 54)
%next=add i32 %iteration,1
%more=icmp ult i32 %next,4
br i1 %more,label %body,label %exit
exit: ret i8 %clear
}'''
        lifted,_=self.lower(loop)
        self.assertNotIn('btsq',lifted)
        self.assertNotIn('btrq',lifted)
        for escaped in (loop.replace('%set=call','call void @escape(ptr %p)\n%set=call'),
                        loop.replace('%next=add','store ptr %p,ptr @published\n%next=add'),
                        loop.replace('%next=add','call void asm sideeffect "movq $0,(%rax)", "r,~{memory}"(ptr %p)\n%next=add'),
                        loop.replace('btrq $2,$1','btrq $2,$1; .byte 0x90')):
            retained,_=self.lower(declarations+escaped)
            self.assertIn('btsq',retained)
            self.assertIn('btrq',retained)

    def test_locked_byte_flags_use_the_updated_byte(self):
        cases=[]
        for operation in ('or','and','xor'):
            for bits in (32,64):
                for offset in range(bits//8):
                    for flag in ('s','z','e'):
                        for flag_first in (False,True):
                            output='={@cc'+flag+'}'
                            constraints=(output+',=*m' if flag_first else '=*m,'+output)+',iq,*m,~{memory},~{flags}'
                            operand=1 if flag_first else 0
                            body=f'''define i8 @update(ptr %p,i8 %mask) {{
%before=load volatile i{bits},ptr %p,align {bits//8}
%byte=getelementptr inbounds i8,ptr %p,i64 {offset}
%flag=call i8 asm sideeffect "lock; {operation}b $2,${operand}", "{constraints}"(ptr elementtype(i8) %byte,i8 %mask,ptr elementtype(i8) %byte)
ret i8 %flag
}}'''
                            with self.subTest(operation=operation,bits=bits,offset=offset,flag=flag,flag_first=flag_first):
                                lifted,_=self.lower(body)
                                self.assertNotIn('lock;',lifted)
                                self.assertIn('atomicrmw volatile '+operation,lifted)
                                self.assertIn('seq_cst, align 4',lifted)
                                self.assertNotIn(f'ptr align {bits//8} %p',lifted)
                            name='update_'+str(len(cases))
                            cases.append((name,body.replace('@update(',f'@{name}('),operation,bits,offset,flag))
        # Check values rather than the optimized comparison's IR width.
        # Sign extraction may become a shift; zero testing may become an i32
        # comparison. Both must describe the byte, including nonzero neighbors.
        module,_=self.lower('\n'.join(case[1] for case in cases))
        with tempfile.TemporaryDirectory() as temporary:
            out=Path(temporary);source=out/'flags.ll';library=out/'flags.so'
            source.write_text(module)
            subprocess.run(['clang-18','-target','x86_64-linux-gnu','-O2','-shared','-fPIC',
                            source,'-o',library],check=True,capture_output=True)
            loaded=ctypes.CDLL(str(library))
            for name,_,operation,bits,offset,flag in cases:
                update=getattr(loaded,name)
                update.argtypes=[ctypes.c_void_p,ctypes.c_uint8];update.restype=ctypes.c_uint8
                integer=ctypes.c_uint32 if bits==32 else ctypes.c_uint64
                limit=(1<<bits)-1
                for initial in (0,limit,0x8080808080808080&limit,0x7f7f7f7f7f7f7f7f&limit,
                                0x0123456789abcdef&limit):
                    for mask in (0,1,0x7f,0x80,0xff):
                        words=(integer*2)(initial,limit)
                        byte=(initial>>(offset*8))&255
                        changed=byte|mask if operation=='or' else byte&mask if operation=='and' else byte^mask
                        expected=(changed>>7) if flag=='s' else int(changed==0)
                        self.assertEqual(update(words,mask),expected,(name,initial,mask))
                        self.assertEqual(words[0],(initial&~(255<<(offset*8)))|(changed<<(offset*8)))
                        self.assertEqual(words[1],limit)
        for control in (body.replace('align 8','align 1'),
                        body.replace('load volatile i64,ptr %p','load volatile i64,ptr null'),
                        body.replace('lock; ',''),
                        body.replace('{@cce}','{@ccp}')):
            retained,_=self.lower(control)
            self.assertIn('asm sideeffect',retained)
            self.assertNotIn('atomicrmw',retained)
        # The same known scalar-cell proof is used when the flag comes first.
        global_body=body.replace('define i8 @update(ptr %p,i8 %mask)',
                                '@word=global i64 0,align 8\ndefine i8 @update(i8 %mask)').replace('ptr %p','ptr @word')
        lifted,_=self.lower(global_body)
        self.assertNotIn('lock;',lifted)
        self.assertIn('atomicrmw volatile xor',lifted)

    def test_locked_bytes_bind_precise_memory_operands_without_a_clobber(self):
        for operation in ('and','or','xor'):
            for flag in ('', ',={@ccs}', ',={@ccz}'):
                result='i8' if flag else 'void'
                output='%flag=' if flag else ''
                operand=2 if flag else 1
                body=f'''define {result} @update(ptr %p,i8 %mask) {{
%before=load volatile i64,ptr %p,align 8
%byte=getelementptr inbounds i8,ptr %p,i64 6
{output}call {result} asm sideeffect "lock; {operation}b ${operand},$0", "=*m{flag},iq,*m,~{{flags}}"(ptr elementtype(i8) %byte,i8 %mask,ptr elementtype(i8) %byte)
ret {result}{' %flag' if flag else ''}
}}'''
                lifted,_=self.lower(body)
                self.assertNotIn('lock;',lifted)
                self.assertIn('atomicrmw volatile '+operation,lifted)
                self.assertIn('seq_cst, align 4',lifted)
                self.assertNotIn('asm sideeffect "", "~{memory}"',lifted)
                clobbered,_=self.lower(body.replace('~{flags}','~{memory},~{flags}'))
                self.assertEqual(clobbered.count('asm sideeffect "", "~{memory}"'),2)
                for control in (body.replace('%before=load volatile i64,ptr %p,align 8',''),
                                body.replace('align 8','align 1'),
                                body.replace('i64 6','i64 8'),
                                body.replace('lock; ','')):
                    retained,_=self.lower(control)
                    self.assertIn('asm sideeffect',retained)
                    self.assertNotIn('atomicrmw',retained)

    def test_locked_byte_masks_reuse_guaranteed_following_reads(self):
        for operation in ('or','and','xor'):
            body=f'''define void @update(ptr %p,ptr %other,i8 %mask,i1 %choice) {{
%byte=getelementptr inbounds i8,ptr %p,i64 6
call void asm sideeffect "lock; {operation}b $1,$0", "=*m,q,*m,~{{flags}}"(ptr elementtype(i8) %byte,i8 %mask,ptr elementtype(i8) %byte)
br i1 %choice,label %left,label %right
left:
%a=load volatile i64,ptr %p,align 8
ret void
right:
%address=getelementptr inbounds i8,ptr %p,i64 4
%b=load volatile i32,ptr %address,align 4
ret void
}}'''
            lifted,_=self.lower(body)
            self.assertNotIn('lock;',lifted)
            self.assertIn('atomicrmw volatile '+operation,lifted)
            self.assertIn('seq_cst, align 4',lifted)
            for control in (body.replace('%b=load volatile i32,ptr %address,align 4',''),
                            body.replace('ptr %address,align 4','ptr %other,align 4'),
                            body.replace('i64 6','i64 8'),
                            body.replace('align 4','align 1'),
                            body.replace('right:\n','right:\nstore i64 0,ptr %p,align 8\n'),
                            body.replace('right:\n','right:\ncall void @stop()\n')+'\ndeclare void @stop()',
                            body.replace('right:\n','right:\nbr label %right\ndead:\n'),
                            body.replace('right:\n','right:\nret void\ndead:\n'),
                            body.replace('asm sideeffect','asm sideeffect unwind')):
                retained,_=self.lower(control)
                self.assertIn('lock;',retained)
                self.assertNotIn('atomicrmw',retained)

    def test_indexed_gs_loads_require_a_typed_machine_context(self):
        for bits,suffix in ((32,'l'),(64,'q')):
            source=f'''@table = global [2 x i{bits}] zeroinitializer, section ".data..percpu", align 8, !ebpfos.percpu.gs-only !0
@__per_cpu_offset = global [4 x i64] zeroinitializer
!0 = !{{}}
define i{bits} @read(i64 %input) {{
%index=and i64 %input,1
%memory=getelementptr [2 x i{bits}],ptr @table,i64 0,i64 %index
%value=call i{bits} asm sideeffect "mov{suffix} %gs:$1,$0", "=r,*m,~{{flags}}"(ptr elementtype(i{bits}) %memory)
ret i{bits} %value
}}'''
            lifted,_=self.lower(source)
            self.assertIn(' asm ',lifted)
            self.assertIn('segmented memory needs a typed machine context',lifted)
            self.assertNotIn('@__ebpfos_percpu_table',lifted)
            self.assertNotIn('load volatile',lifted)
            signed=source.replace('%index=and i64 %input,1',
                    '%index=ashr i64 %input,63').replace(
                    f'%memory=getelementptr [2 x i{bits}],ptr @table,i64 0,i64 %index',
                    f'%middle=getelementptr [2 x i{bits}],ptr @table,i64 0,i64 1\n'
                    f'%memory=getelementptr i{bits},ptr %middle,i64 %index')
            signed_lifted,_=self.lower(signed)
            self.assertIn(' asm ',signed_lifted)
            self.assertNotIn('@__ebpfos_percpu_table',signed_lifted)
            # No source bound or storage-identity fact may be manufactured.
            for control in (source.replace('and i64 %input,1','add i64 %input,0'),
                            source.replace('and i64 %input,1','and i64 %input,3'),
                            source.replace(', !ebpfos.percpu.gs-only !0',''),
                            source.replace('i64 0,i64 %index','i64 -1,i64 %index')):
                retained,_=self.lower(control)
                self.assertIn(' asm ',retained)
                self.assertNotIn('@__ebpfos_percpu_table',retained)

    def test_gs_stores_require_a_typed_machine_context(self):
        prefix='''@__per_cpu_offset = constant [4 x i64] zeroinitializer
@word = global i64 0, section ".data..percpu", align 8, !ebpfos.percpu.gs-only !0
!0 = !{}
'''
        for constraint,value in (('re','%x'),('er','%x'),('e','0'),
                ('re','2147483647'),('re','2147483648'),('re','4294967295'),
                ('re','-1'),('re','-2147483648'),('er','-2147483649')):
            with self.subTest(constraint=constraint,value=value):
                body=f'''define void @write(i64 %x) {{
call void asm sideeffect "movq $1,%gs:$0", "=*m,{constraint},~{{memory}},~{{flags}}"(ptr elementtype(i64) @word,i64 {value})
ret void
}}'''
                lifted,_=self.lower(prefix+body)
                self.assertIn('movq $1',lifted)
                self.assertIn('segmented memory needs a typed machine context',lifted)
                self.assertNotIn('store volatile',lifted)
                self.assertNotIn('@__ebpfos_percpu_word',lifted)
        for constraint,value in (('e','%x'),('e','2147483648'),('e','4294967295')):
            body=f'''define void @control(i64 %x) {{
call void asm sideeffect "movq $1,%gs:$0", "=*m,{constraint},~{{flags}}"(ptr elementtype(i64) @word,i64 {value})
ret void
}}'''
            retained,_=self.lower(prefix+body)
            self.assertIn('movq $1',retained)
        # A valid scalar encoding cannot turn a pointer slot or an ordinary
        # global into compiler-owned CPU storage.
        for declaration in ('@word = global ptr null, section ".data..percpu", align 8, !ebpfos.percpu.gs-only !0',
                            '@word = global i64 0, align 8, !ebpfos.percpu.gs-only !0'):
            control=prefix.replace(prefix.splitlines()[1],declaration)
            retained,_=self.lower(control+body.replace('=*m,e,','=*m,re,'))
            self.assertIn('movq $1',retained)

    def test_memory_comparisons_bind_immediates_registers_and_flags(self):
        for bits,suffix in ((8,'b'),(16,'w'),(32,'l'),(64,'q')):
            for operation in ('cmp','test'):
                for right,constraint,argument in (('$$-128','', ''),('$2',',r',f',i{bits} %x')):
                    body=f'''define i8 @probe(ptr %p,i{bits} %x) {{
%v = call i8 asm sideeffect "{operation}{suffix} {right},$1", "={{@ccl}},*m{constraint},~{{memory}},~{{flags}}"(ptr elementtype(i{bits}) %p{argument})
ret i8 %v
}}'''
                    lifted,_=self.lower(body)
                    self.assertNotIn('asm sideeffect "'+operation,lifted)
                    self.assertIn(f'load volatile i{bits}',lifted)
                    self.assertIn('ptr %p, align 1',lifted)
                    self.assertNotRegex(lifted, '(?m)^\\s*(?:%[^\\n=]+\\s*=\\s*)?store\\b')
                    for prefix in ('lock; ','%gs:'):
                        control=body.replace(operation+suffix+' ', 'lock; '+operation+suffix+' ') if prefix=='lock; ' else body.replace(',$1"',',%gs:$1"')
                        retained,_=self.lower(control)
                        self.assertIn('asm sideeffect "',retained)

    def test_indirect_register_outputs_use_element_types_and_original_destinations(self):
        for ty,instruction in (('i8','addb'),('i16','addw'),('i32','addl'),('i64','addq')):
            body=f'''define void @store_result(ptr %out,{ty} %x,{ty} %y) {{
call void asm sideeffect "{instruction} $2,$0", "=*rm,0,r,~{{flags}}"(ptr elementtype({ty}) %out,{ty} %x,{ty} %y)
ret void
}}'''
            lifted,_=self.lower(body)
            self.assertNotIn('=*rm',lifted)
            self.assertIn(f'store volatile {ty}',lifted)
            self.assertIn('ptr %out, align 1',lifted)
            self.assertTrue(f'add {ty} %x, %y' in lifted or f'add {ty} %y, %x' in lifted)
            for control in (body.replace(instruction+' $2,$0','ud2'),):
                retained,_=self.lower(control)
                self.assertIn('=*rm',retained)
                self.assertNotRegex(retained, '(?m)^\\s*(?:%[^\\n=]+\\s*=\\s*)?store\\b')
        # Constraint operand order differs from the original aggregate's
        # direct-result order; preserve both and store the indirect result.
        body='''define {i64,i8} @mixed(ptr %out,i64 %x) {
%v = call {i64,i8} asm sideeffect "movq $3,$0; addq $$1,$1", "=r,=*rm,={@ccc},0,1,~{flags}"(ptr elementtype(i64) %out,i64 %x,i64 %x)
ret {i64,i8} %v
}'''
        lifted,_=self.lower(body)
        self.assertNotIn('=*rm',lifted)
        self.assertIn('store volatile i64',lifted)
        self.assertIn('insertvalue { i64, i8 }',lifted)
        # Empty tied outputs still copy the incoming register into its LLVM
        # destination; untied, uninitialized outputs cannot be invented.
        body='''define void @identity(ptr %out,i64 %x) {
call void asm "", "=*rm,0"(ptr elementtype(i64) %out,i64 %x)
ret void
}'''
        lifted,_=self.lower(body)
        self.assertIn('store i64 %x, ptr %out',lifted)
        pointer,_=self.lower(body.replace('i64','ptr'))
        self.assertIn('store ptr %x, ptr %out, align 1',pointer)
        early,_=self.lower(body.replace('=*rm','=*&rm'))
        self.assertIn('store i64 %x, ptr %out, align 1',early)
        retained,_=self.lower(body.replace(',0"(ptr elementtype(i64) %out,i64 %x)',
                                             '"(ptr elementtype(i64) %out)'))
        self.assertIn('=*rm',retained)
        self.assertNotRegex(retained, '(?m)^\\s*(?:%[^\\n=]+\\s*=\\s*)?store\\b')
        retained,_=self.lower(body.replace('i64','i128'))
        self.assertIn('=*rm',retained)
        self.assertNotRegex(retained, '(?m)^\\s*(?:%[^\\n=]+\\s*=\\s*)?store\\b')

    def test_cache_addresses_bind_descriptors_and_preserve_registers_and_flags(self):
        bindings='''!ebpfos.koperation.bindings = !{!0,!1,!2,!3,!4}
!0 = !{!"clflush",i32 101}
!1 = !{!"clflushopt",i32 102}
!2 = !{!"clwb",i32 103}
!3 = !{!"prefetcht0",i32 104}
!4 = !{!"prefetchw",i32 105}
'''
        for opcode in ('clflush','ds clflush','clflushopt','clwb','prefetcht0','prefetchw'):
            body=f'''define {{ptr,i64,i8}} @maintain(ptr %p,i64 %x) {{
%v = call {{ptr,i64,i8}} asm sideeffect "stc; {opcode} 8($3)", "={{di}},={{si}},={{@ccc}},0,1,~{{memory}},~{{flags}}"(ptr %p,i64 %x)
ret {{ptr,i64,i8}} %v
}}'''
            lifted,_=self.lower(body+bindings)
            self.assertNotIn(opcode+' 8',lifted)
            self.assertIn('getelementptr i8, ptr %p, i64 8',lifted)
            self.assertIn('i8 1',lifted)
            self.assertNotRegex(lifted, '(?m)^\\s*(?:%[^\\n=]+\\s*=\\s*)?load\\b')
            self.assertNotRegex(lifted, '(?m)^\\s*(?:%[^\\n=]+\\s*=\\s*)?store\\b')
            self.assertEqual(lifted.count('!ebpfos.koperation.func !'),1)
            for control in (body,body.replace('asm sideeffect','asm'),
                            body.replace(opcode+' 8',opcode+' %gs:8'),
                            body.replace(opcode+' 8',opcode+' %fs:8'),
                            body.replace(opcode+' 8','lock; '+opcode+' 8')):
                retained,_=self.lower(control+(bindings if control!=body else ''))
                self.assertIn('asm ',retained)

    def test_calls_bind_declared_scalar_c_arguments_and_results(self):
        for result in ('i32','i64','ptr'):
            body=f'''declare {result} @scalar(i32,ptr)
define {result} @invoke(i32 %x,ptr %p) {{
%v = call {result} asm sideeffect "call scalar", "={{ax}},{{di}},{{si}},~{{memory}},~{{flags}}"(i32 %x,ptr %p)
ret {result} %v
}}'''
            lifted,_=self.lower(body)
            self.assertNotIn('asm sideeffect "call scalar"',lifted)
            self.assertIn(f'call {result} @scalar(i32 %x, ptr %p)',lifted)
        source=body.replace('%v =','call void @bound_save()\n%v =')+'''
declare void @bound_save() "ebpfos.asm.register-abi" "ebpfos.asm.requires-clear-df"
'''
        lifted,_=self.lower(source)
        self.assertNotIn('asm sideeffect "call scalar"',lifted)
        for control in (source.replace(' "ebpfos.asm.requires-clear-df"',''),
                        source.replace('call void @bound_save()',
                            'call void asm sideeffect "std", "~{flags}"()\ncall void @bound_save()')):
            retained,_=self.lower(control)
            self.assertIn('asm sideeffect "call scalar"',retained)
        body='''declare i32 @scalar(i32,ptr)
define i64 @invoke(i32 %x,ptr %p) {
%v = call i64 asm sideeffect "call scalar", "={ax},{di},{si},~{memory},~{flags}"(i32 %x,ptr %p)
ret i64 %v
}'''
        retained,_=self.lower(body)
        self.assertIn('asm sideeffect "call scalar"',retained)
        extended,_=self.lower(body.replace('call scalar"','call scalar; movl %eax,%eax"'))
        self.assertNotIn('asm sideeffect "call scalar',extended)
        for source in (
            body.replace('declare i32 @scalar(i32,ptr)','declare void @scalar(i32,ptr)'),
            body.replace('declare i32 @scalar(i32,ptr)','declare i64 @scalar(i32,ptr,...)'),
            body.replace('declare i32 @scalar(i32,ptr)','declare i64 @scalar(i32,ptr,i64,i64,i64,i64,i64)'),
            body.replace('declare i32 @scalar(i32,ptr)','declare i64 @scalar(i32,ptr,i64)'),
            body.replace('declare i32 @scalar(i32,ptr)','declare fastcc i64 @scalar(i32,ptr)'),
            body.replace('declare i32 @scalar(i32,ptr)','declare i64 @scalar(i32,ptr nest)'),
            body.replace('declare i32 @scalar(i32,ptr)',''),
            body.replace('call scalar"','std; call scalar; cld"'),
        ):
            retained,_=self.lower(source)
            self.assertIn('asm sideeffect "',retained)

    def test_c_memory_intrinsics_preserve_but_do_not_establish_clear_df(self):
        cases=[
            ('call void @llvm.prefetch.p0(ptr %p,i32 0,i32 3,i32 1)',
             'declare void @llvm.prefetch.p0(ptr,i32 immarg,i32 immarg,i32 immarg)', ''),
            ('call void @llvm.va_start(ptr %p)', 'declare void @llvm.va_start(ptr)', ',...'),
            ('call void @llvm.va_end(ptr %p)', 'declare void @llvm.va_end(ptr)', ''),
            ('call void @llvm.va_copy(ptr %p,ptr %q)', 'declare void @llvm.va_copy(ptr,ptr)', ''),
            ('call void @llvm.experimental.noalias.scope.decl(metadata !2)',
             'declare void @llvm.experimental.noalias.scope.decl(metadata)\n'
             '!0=distinct !{!0,!1}\n!1=distinct !{!1}\n!2=!{!0}', ''),
        ]
        for operation,declaration,varargs in cases:
            with self.subTest(operation=operation):
                body=f'''declare i64 @scalar(i32)
{declaration}
define i64 @invoke(ptr %p,ptr %q,i32 %x{varargs}) {{
{operation}
%r=call i64 asm sideeffect "call scalar", "={{ax}},{{di}},~{{memory}},~{{flags}}"(i32 %x)
ret i64 %r
}}
'''
                lifted,_=self.lower(body)
                self.assertNotIn('asm sideeffect "call scalar"',lifted)
                self.assertIn('call i64 @scalar(i32 %x)',lifted)
                for prior in ('std','popfq'):
                    control=body.replace(operation,'call void asm sideeffect "'+prior+
                        '", "~{dirflag},~{flags}"()\n'+operation)
                    retained,_=self.lower(control)
                    self.assertIn('asm sideeffect "call scalar"',retained)

    def test_unlocked_memory_arithmetic_uses_one_local_effect_and_its_old_word(self):
        for bits,suffix in ((32,'l'),(64,'q')):
            bindings=f'''!ebpfos.koperation.bindings = !{{!0}}
!0 = !{{!"local_add{bits}",i32 101}}
'''
            for opcode in ('inc','dec','add','sub'):
                operation=opcode+suffix+(' $$3,$0' if opcode in ('add','sub') else ' $0')
                body=f'''define i8 @update(ptr align {bits//8} %p) {{
%flag = call i8 asm sideeffect "{operation}", "=*m,={{@ccz}},*m,~{{memory}},~{{flags}}"(ptr elementtype(i{bits}) %p,ptr elementtype(i{bits}) %p)
ret i8 %flag
}}
'''
                lifted,_=self.lower(body+bindings)
                self.assertEqual(lifted.count('!ebpfos.koperation.func !'),1)
                self.assertNotIn('load volatile',lifted)
                self.assertNotIn('store volatile',lifted)
                self.assertNotIn('atomicrmw',lifted)
                self.assertIn('icmp eq',lifted)
                for control in (body,body.replace('ptr align', 'ptr addrspace(1) align').replace('ptr elementtype','ptr addrspace(1) elementtype')):
                    retained,_=self.lower(control+(bindings if control!=body else ''))
                    self.assertIn('asm sideeffect "'+operation,retained)
                    self.assertNotIn('!ebpfos.koperation.func !',retained)
            unaligned,_=self.lower(body.replace(f'align {bits//8}','align 1')+bindings)
            self.assertEqual(unaligned.count('!ebpfos.koperation.func !'),1)
            self.assertNotIn('load volatile',unaligned)
            # OR does not expose an old word through the local-add effect.
            retained,_=self.lower(body.replace('sub'+suffix+' $$3','or'+suffix+' $$3')+bindings)
            self.assertIn('asm sideeffect "or',retained)

    def test_local_exchange_operands_keep_their_actual_alignment_and_address_space(self):
        for bits,suffix in ((32,'l'),(64,'q')):
            bindings=f'''!ebpfos.koperation.bindings = !{{!0,!1}}
!0 = !{{!"local_add{bits}",i32 101}}
!1 = !{{!"local_cmpxchg{bits}",i32 102}}
'''
            bodies=(f'''define i{bits} @exchange(ptr align 1 %p,i{bits} %delta) {{
%old = call i{bits} asm sideeffect "xadd{suffix} $0,$1", "=r,=*m,0,*m,~{{memory}},~{{flags}}"(ptr elementtype(i{bits}) %p,i{bits} %delta,ptr elementtype(i{bits}) %p)
ret i{bits} %old
}}
''',f'''define {{i8,i{bits}}} @compare(ptr align 1 %p,i{bits} %expected,i{bits} %desired) {{
%old = call {{i8,i{bits}}} asm sideeffect "cmpxchg{suffix} $3,$1", "={{@ccz}},=*m,={{ax}},r,*m,2,~{{memory}},~{{flags}}"(ptr elementtype(i{bits}) %p,i{bits} %desired,ptr elementtype(i{bits}) %p,i{bits} %expected)
ret {{i8,i{bits}}} %old
}}
''')
            for body in bodies:
                lifted,_=self.lower(body+bindings)
                self.assertEqual(lifted.count('!ebpfos.koperation.func !'),1)
                self.assertNotIn('load volatile',lifted)
                self.assertNotIn('store volatile',lifted)
                self.assertNotIn('atomicrmw',lifted)
                self.assertNotIn('cmpxchg ptr',lifted)
                self.assertNotIn('ptr align 4',lifted)
                self.assertNotIn('ptr align 8',lifted)
                for control in (body,body.replace('ptr align','ptr addrspace(1) align').replace('ptr elementtype','ptr addrspace(1) elementtype'),
                                body.replace(f'ptr elementtype(i{bits}) %p', f'ptr elementtype(i{bits}) @other',1)+f'@other = global i{bits} 0\n'):
                    retained,_=self.lower(control+(bindings if control!=body else ''))
                    self.assertIn('asm sideeffect',retained)
                    self.assertNotIn('!ebpfos.koperation.func !',retained)

    def test_source_direction_fact_survives_only_marked_koperations(self):
        proof = 'call i64 asm sideeffect ".byte 0x85,0x40,0,0,101,0,0,0", "={r0},~{r1},~{r2},~{r3},~{r4},~{r5},~{memory}"(), !ebpfos.koperation.func !0, !ebpfos.asm.preserves-df !1'
        body = '''declare i64 @scalar(i64)
define i64 @invoke(i64 %x) {
PROOF
%v = call i64 asm sideeffect "call scalar", "={ax},{di},~{memory},~{flags}"(i64 %x)
ret i64 %v
}
!0 = !{i32 101}
!1 = !{}
'''.replace('PROOF', proof)
        lifted,_ = self.lower(body)
        self.assertIn('call i64 @scalar(i64 %x)', lifted)
        self.assertIn('!ebpfos.asm.preserves-df', lifted)
        # Retaining a fact cannot establish clear DF from set/unknown state.
        for control in (
                body.replace(', !ebpfos.asm.preserves-df !1', ''),
                body.replace(', !ebpfos.koperation.func !0', ''),
                body.replace(proof, 'call void asm sideeffect "std", "~{flags}"()\n' + proof),
                body.replace(proof, 'call void asm sideeffect "popfq", "~{flags}"()\n' + proof)):
            retained,_ = self.lower(control)
            self.assertIn('asm sideeffect "call scalar"', retained)

    def test_direction_fact_survives_bound_asm_goto_and_local_branches(self):
        transfer='''
%copied = call {ptr,ptr,i64} asm sideeffect "rep movsb", "={di},={si},={cx},0,1,2,~{memory}"(ptr %d,ptr %s,i64 %n)
ret {ptr,ptr,i64} %copied
'''
        source='''define {ptr,ptr,i64} @branch_copy(ptr %d,ptr %s,i64 %n,i64 %value) {
entry:
callbr void asm sideeffect "testq $0,$0; jz ${1:l}", "r,!i,~{flags}"(i64 %value) to label %fall [label %taken]
fall: br label %join
taken: br label %join
join:
'''+transfer+'}'
        lifted,_=self.lower(source)
        self.assertNotIn('rep movsb',lifted)
        self.assertIn('load volatile i8',lifted)
        for instruction in ('std; ', 'popfq; '):
            retained,_=self.lower(source.replace('testq $0',instruction+'testq $0'))
            self.assertIn('rep movsb',retained)
        local='''define {ptr,ptr,i64} @local_copy(ptr %d,ptr %s,i64 %n) {
call void asm sideeffect "testq %rax,%rax; jz 1f; nop; 1: nop", "~{flags}"()
'''+transfer+'}'
        lifted,_=self.lower(local)
        self.assertNotIn('rep movsb',lifted)
        for text in ('jmp outside_fragment', 'retq',
                     'jmp 1f; nop; 1: std',
                     '1: movq (%rdi),%rax; .pushsection __ex_table,\\22aM\\22,@progbits,12\\0A.long 1b-.,1b-.,20\\0A.popsection'):
            retained,_=self.lower(local.replace('testq %rax,%rax; jz 1f; nop; 1: nop',text))
            self.assertIn('rep movsb',retained)
        # The configured CFG proves an unreachable DF write has no effect.
        for text in ('jmp 1f; std; 1: nop', 'jmp 1f; ud2; 1: nop',
                     '1: nop; .pushsection __ex_table,\\22aM\\22,@progbits,12\\0A.long 1b-.,1b-.,20\\0A.popsection'):
            lifted,_=self.lower(local.replace('testq %rax,%rax; jz 1f; nop; 1: nop',text))
            self.assertNotIn('rep movsb',lifted)
            self.assertIn('load volatile i8',lifted)

    def test_string_memory_uses_source_direction_and_volatile_accesses(self):
        for width,suffix in ((8,'b'),(16,'w'),(32,'l'),(64,'q')):
            source=f'''define {{ptr,ptr,i64}} @transfer(ptr %d,ptr %s,i64 %count) {{
%result = call {{ptr,ptr,i64}} asm sideeffect "rep movs{suffix}", "={{di}},={{si}},={{cx}},0,1,2,~{{memory}}"(ptr %d,ptr %s,i64 %count)
ret {{ptr,ptr,i64}} %result
}}
'''
            lifted,_=self.lower(source)
            self.assertNotIn('rep movs',lifted)
            self.assertIn(f'load volatile i{width}',lifted)
            self.assertIn(f'store volatile i{width}',lifted)
            for prefix in ('call void asm sideeffect "std", "~{dirflag},~{flags}"()\n',
                           'call void asm sideeffect "popfq", "~{dirflag},~{flags}"()\n'):
                retained,_=self.lower(source.replace('%result =',prefix+'%result ='))
                self.assertIn('rep movs'+suffix,retained)
            retained,_=self.lower(source.replace('asm sideeffect "rep','asm "rep'))
            self.assertIn('rep movs'+suffix,retained)
            empty,_=self.lower(source.replace('i64 %count)\nret','i64 0)\nret'))
            self.assertNotIn('rep movs'+suffix,empty)
            stores,_=self.lower(f'''define {{ptr,i64}} @fill(ptr %d,i64 %count,i{width} %value) {{
%result = call {{ptr,i64}} asm sideeffect "rep stos{suffix}", "={{di}},={{cx}},0,1,{{ax}},~{{memory}}"(ptr %d,i64 %count,i{width} %value)
ret {{ptr,i64}} %result
}}''')
            self.assertNotIn('rep stos'+suffix,stores)
            self.assertIn(f'store volatile i{width}',stores)
        source='''define {ptr,ptr} @one(ptr %d,ptr %s) {
%result = call {ptr,ptr} asm sideeffect "movsb", "={di},={si},0,1,~{memory}"(ptr %d,ptr %s)
ret {ptr,ptr} %result
}'''
        lifted,_=self.lower(source)
        self.assertNotIn('"movsb"',lifted)
        self.assertIn('load volatile i8',lifted)
        source='''define {ptr,ptr,i64} @join(ptr %d,ptr %s,i64 %n,i1 %set) {
entry: br i1 %set,label %a,label %b
a: call void asm sideeffect "std", "~{dirflag},~{flags}"()
br label %join
b: br label %join
join:
%result = call {ptr,ptr,i64} asm sideeffect "rep movsb", "={di},={si},={cx},0,1,2,~{memory}"(ptr %d,ptr %s,i64 %n)
ret {ptr,ptr,i64} %result
}'''
        retained,_=self.lower(source)
        self.assertIn('rep movsb',retained)
        text='1: rep movsb; 2: .pushsection __ex_table,"aM",@progbits,12\n.long 1b-.,2b-.,3\n.popsection'.replace('"','\\22').replace('\n','\\0A')
        retained,_=self.lower(source.replace('rep movsb',text).replace('"std"','"cld"'))
        self.assertIn('__ex_table',retained)

    def test_stack_identities_follow_aggregate_phi_and_select(self):
        declarations='''declare i64 @llvm.read_register.i64(metadata)
declare void @llvm.write_register.i64(metadata,i64)
declare void @opaque()
!0 = !{!"rsp"}
'''
        body='''define i64 @merged(i1 %choose,i64 %value,ptr %escape) {
entry: br i1 %choose,label %a,label %b
a:
%sa = call i64 @llvm.read_register.i64(metadata !0)
%aresult = call {i64,i64} asm "popcntq $2,$0", "={ax},={rsp},{di},{rsp}"(i64 %value,i64 %sa)
br label %join
b:
%sb = call i64 @llvm.read_register.i64(metadata !0)
%bresult = call {i64,i64} asm "popcntq $2,$0; movq $0,$0", "={ax},={rsp},{di},{rsp}"(i64 %value,i64 %sb)
br label %join
join:
%aggregate = phi {i64,i64} [%aresult,%a],[%bresult,%b]
%selected = select i1 %choose,{i64,i64} %aggregate,{i64,i64} %aggregate
%sp = extractvalue {i64,i64} %selected,1
call void @llvm.write_register.i64(metadata !0,i64 %sp)
%result = extractvalue {i64,i64} %aggregate,0
ret i64 %result
}
'''
        for source in (body,body.replace('entry: br','entry:\n%shared = call i64 @llvm.read_register.i64(metadata !0)\nbr').replace(
                '%sa = call i64 @llvm.read_register.i64(metadata !0)','').replace(
                '%sb = call i64 @llvm.read_register.i64(metadata !0)','').replace('i64 %sa','i64 %shared').replace('i64 %sb','i64 %shared')):
            lifted,_=self.lower(source+declarations)
            self.assertNotIn('call i64 @llvm.read_register',lifted)
            self.assertNotIn('call void @llvm.write_register',lifted)
            self.assertIn('llvm.ctpop.i64',lifted)
        for source in (body.replace('call void @llvm.write_register','store i64 %sp,ptr %escape\ncall void @llvm.write_register'),
                       body.replace('call void @llvm.write_register','call void @opaque()\ncall void @llvm.write_register'),
                       body.replace('br label %join','call void @opaque()\nbr label %join',1),
                       body.replace('i64 %sb)','i64 8)')):
            retained,_=self.lower(source+declarations)
            self.assertIn('call void @llvm.write_register',retained)
        older=body.replace('entry: br','entry:\n%older = call i64 @llvm.read_register.i64(metadata !0)\ncall void @opaque()\n%later = call i64 @llvm.read_register.i64(metadata !0)\nbr').replace(
            '%sa = call i64 @llvm.read_register.i64(metadata !0)','').replace(
            '%sb = call i64 @llvm.read_register.i64(metadata !0)','').replace('i64 %sa','i64 %older').replace('i64 %sb','i64 %later')
        retained,_=self.lower(older+declarations)
        self.assertIn('call void @llvm.write_register',retained)

    def test_unobserved_stack_writes_require_a_bound_identity(self):
        for result,constraints,args,text in (
            ('void','{ax}','i64 %value','movq $0,%rsp'),
            ('void','{ax}','i64 %value','movl ${0:k},%esp'),
            ('i64','={rsp},{rsp}','i64 %value','addq $$8,$0'),
            ('i64','={ax},{rsp}','i64 %value','movq $1,$0'),
        ):
            source=f'define {result} @control(i64 %value) {{\n'+('' if result=='void' else '%result = ')+f'call {result} asm sideeffect "{text}", "{constraints}"({args})\n'+('ret void' if result=='void' else 'ret i64 %result')+'\n}'
            retained,_=self.lower(source)
            self.assertIn('asm sideeffect "'+text,retained)

    def test_scalar_memory_stores_preserve_flags_and_volatility(self):
        bodies=[]
        for bits,suffix in ((8,'b'),(16,'w'),(32,'l'),(64,'q')):
            bodies.append(f'''define {{i{bits},i8}} @store{bits}(ptr %p,i{bits} %x,i{bits} %y) {{
%result = call {{i{bits},i8}} asm sideeffect "add{suffix} $3,$0; mov{suffix} $0,$2; mov{suffix} $$-1,1(${{2:a}})", "=r,={{@ccc}},=*m,r,0,~{{memory}}"(ptr elementtype(i{bits}) %p,i{bits} %y,i{bits} %x)
ret {{i{bits},i8}} %result
}}''')
        lifted,_=self.lower('\n'.join(bodies))
        self.assertNotIn('addb',lifted)
        for bits in (8,16,32,64):
            self.assertIn(f'store volatile i{bits}',lifted)
        self.assertIn('~{memory}',lifted)
        ordinary,_=self.lower('''define void @plain(ptr %p,i64 %x) {
call void asm "testq $1,$1; movq $1,$0", "=*m,r"(ptr elementtype(i64) %p,i64 %x)
ret void
}''')
        self.assertIn('store i64',ordinary)
        self.assertNotIn('store volatile',ordinary)
        for text in ('movq $1,%gs:$0','lock addq $1,$0','xchgq $1,$0'):
            retained,_=self.lower(f'''define void @control(ptr %p,i64 %x) {{
call void asm sideeffect "{text}", "=*m,r,~{{memory}}"(ptr elementtype(i64) %p,i64 %x)
ret void
}}''')
            self.assertIn('asm sideeffect "'+text,retained)

    def test_asm_goto_binds_cfg_and_preserves_duplicate_successor_edges(self):
        body='''define i32 @choose(i64 %value,i64 %index) {
callbr void asm sideeffect "testq $0,$0; je ${2:l}; btq $1,$0; jc ${3:l}", "r,r,!i,!i,~{memory},~{flags}"(i64 %value,i64 %index)
to label %fallthrough [label %zero,label %set]
fallthrough: ret i32 11
zero: ret i32 22
set: ret i32 33
}
define i32 @duplicate(i64 %value) {
callbr void asm sideeffect "testq $0,$0; je ${1:l}; js ${2:l}", "r,!i,!i,~{flags}"(i64 %value)
to label %fallthrough [label %yes,label %yes]
fallthrough: ret i32 11
yes:
%result = phi i32 [22,%0],[22,%0]
ret i32 %result
}
'''
        lifted,_=self.lower(body)
        self.assertNotIn('callbr',lifted)
        self.assertNotIn('testq',lifted)
        self.assertIn('~{memory}',lifted)
        with tempfile.TemporaryDirectory() as temporary:
            out=Path(temporary);(out/'lifted.ll').write_text(lifted)
            subprocess.run(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',out/'lifted.ll','-o',out/'code.o'],check=True,capture_output=True)
        for text in ('je ${0:l}','retq; jmp ${0:l}',
                     '1: movq (%rax),%rax; jmp ${0:l}; .pushsection __ex_table,"aM",@progbits,12\n.long 1b-.,${0:l}-.,3\n.popsection'):
            escaped=text.replace('"','\\22').replace('\n','\\0A')
            retained,_=self.lower('define i32 @control() {\n'
                f'callbr void asm sideeffect "{escaped}", "!i,~{{flags}}"() to label %no [label %yes]\n'
                'no: ret i32 0\nyes: ret i32 1\n}')
            self.assertIn('callbr',retained)

    def test_valued_asm_goto_keeps_outputs_flags_and_successor_separate(self):
        source='''define i64 @choose(i64 %input,i64 %delta) {
entry:
%out=callbr {i64,i8} asm sideeffect "addq $2,$0; jc ${4:l}; testq $0,$0; jz ${5:l}", "={ax},={@ccc},r,0,!i,!i,~{memory},~{flags}"(i64 %delta,i64 %input) to label %fall [label %carried,label %zero]
fall:
%a=extractvalue {i64,i8} %out,0
%af=extractvalue {i64,i8} %out,1
%aw=zext i8 %af to i64
%ar=xor i64 %a,%aw
ret i64 %ar
carried:
%b=extractvalue {i64,i8} %out,0
%bf=extractvalue {i64,i8} %out,1
%bw=zext i8 %bf to i64
%br=add i64 %b,%bw
ret i64 %br
zero:
%c=extractvalue {i64,i8} %out,0
ret i64 %c
}
define i64 @duplicate(i64 %input) {
entry:
%out=callbr i64 asm sideeffect "movq $1,$0; testq $0,$0; je ${2:l}; js ${3:l}", "={ax},r,!i,!i,~{flags}"(i64 %input) to label %fall [label %yes,label %yes]
fall: ret i64 %out
yes:
%value=phi i64 [%out,%entry],[%out,%entry]
ret i64 %value
}
'''
        lifted,_=self.lower(source)
        self.assertNotIn('callbr',lifted)
        self.assertNotIn('addq',lifted)
        with tempfile.TemporaryDirectory() as temporary:
            folder=Path(temporary);input=folder/'lifted.ll';input.write_text(lifted)
            completed=subprocess.run(['llc-18','-mtriple=bpf','-mcpu=v3','-filetype=obj',input,'-o',folder/'code.o'],capture_output=True,text=True)
            self.assertEqual(completed.returncode,0,completed.stderr)
            subprocess.run(['clang-18','-shared','-fPIC','-O2',input,'-o',folder/'lifted.so'],check=True,capture_output=True)
            native=ctypes.CDLL(str(folder/'lifted.so'))
            native.choose.argtypes=[ctypes.c_uint64,ctypes.c_uint64];native.choose.restype=ctypes.c_uint64
            native.duplicate.argtypes=[ctypes.c_uint64];native.duplicate.restype=ctypes.c_uint64
            mask=(1<<64)-1
            for value,delta in ((0,0),(0,1),(1,mask),(mask,1),(mask,mask),(1<<63,1<<63)):
                total=value+delta;expected=((total&mask)+int(total>mask))&mask
                self.assertEqual(native.choose(value,delta),expected)
                self.assertEqual(native.duplicate(value),value)

        # A register result does not authorize discarding the fault edge.
        fault='''define i8 @fault(ptr %p) {
%out=callbr i8 asm sideeffect "1: movb $1,$0\\0A.pushsection __ex_table, \\22aM\\22, @progbits, 12\\0A.balign 4\\0A.long 1b-.\\0A.long ${2:l}-.\\0A.long 3\\0A.popsection", "=q,*m,!i,~{flags}"(ptr elementtype(i8) %p) to label %ok [label %bad]
ok: ret i8 %out
bad: ret i8 0
}'''
        retained,_=self.lower(fault)
        self.assertIn('callbr i8',retained)
        self.assertIn('__ex_table',retained)

    def test_setcc_preserves_other_register_bytes_and_source_flags(self):
        conditions=('o','no','b','ae','e','ne','be','a','s','ns','p','np','l','ge','le','g')
        bodies=[]
        for index,condition in enumerate(conditions):
            for byte in ('al','ah'):
                bodies.append(f'''define {{i64,i8}} @set{index}_{byte}(i64 %left,i64 %right) {{
%out=call {{i64,i8}} asm "cmpq $3,$2; set{condition} %{byte}", "={{ax}},={{@ccc}},0,r,~{{flags}}"(i64 %left,i64 %right)
ret {{i64,i8}} %out
}}''')
        lifted,_=self.lower('\n'.join(bodies))
        self.assertNotIn(' asm ',lifted)
        self.assertNotIn('freeze',lifted)
        # Compare the full RAX word and unchanged carry after the byte write.
        wrappers='\n'.join(f'define i64 @value{i}_{b}(i64 %x,i64 %y) {{\n%a=call {{i64,i8}} @set{i}_{b}(i64 %x,i64 %y)\n%v=extractvalue {{i64,i8}} %a,0\nret i64 %v\n}}\ndefine i8 @carry{i}_{b}(i64 %x,i64 %y) {{\n%a=call {{i64,i8}} @set{i}_{b}(i64 %x,i64 %y)\n%v=extractvalue {{i64,i8}} %a,1\nret i8 %v\n}}' for i in range(16) for b in ('al','ah'))
        with tempfile.TemporaryDirectory() as temporary:
            folder=Path(temporary);input=folder/'lifted.ll';input.write_text(lifted+'\n'+wrappers)
            subprocess.run(['clang-18','-shared','-fPIC','-O2',input,'-o',folder/'lifted.so'],check=True,capture_output=True)
            library=ctypes.CDLL(str(folder/'lifted.so'));mask=(1<<64)-1
            for left,right in ((0,0),(0,1),(1,0),(mask,1),(1<<63,1),((1<<63)-1,mask),(0x1122334455667788,0x8877665544332211)):
                result=(left-right)&mask;carry=left<right;zero=result==0;sign=bool(result&(1<<63));overflow=bool((left^right)&(left^result)&(1<<63));parity=(result&255).bit_count()%2==0
                truth=(overflow,not overflow,carry,not carry,zero,not zero,carry or zero,not(carry or zero),sign,not sign,parity,not parity,sign!=overflow,sign==overflow,zero or sign!=overflow,not(zero or sign!=overflow))
                for i,value in enumerate(truth):
                    for byte,shift in (('al',0),('ah',8)):
                        fn=getattr(library,f'value{i}_{byte}');fn.argtypes=[ctypes.c_uint64]*2;fn.restype=ctypes.c_uint64
                        cf=getattr(library,f'carry{i}_{byte}');cf.argtypes=[ctypes.c_uint64]*2;cf.restype=ctypes.c_uint8
                        self.assertEqual(fn(left,right),(left&~(255<<shift))|(int(value)<<shift))
                        self.assertEqual(cf(left,right),int(carry))

    def test_configured_feature_alternatives_select_asm_goto_successors(self):
        text='''771: jmp 6f
772:
.skip -(((775f-774f)-(772b-771b)) > 0) * ((775f-774f)-(772b-771b)),0x90
773:
.pushsection .altinstructions,"aM",@progbits,14
.long 771b-.
.long 774f-.
.4byte 117
.byte 773b-771b
.byte 775f-774f
.popsection
.pushsection .altinstr_replacement,"ax"
774: jmp ${4:l}
775:
.popsection
772:
773:
.pushsection .altinstructions,"aM",@progbits,14
.long 771b-.
.long 774f-.
.4byte ${0:c}
.byte 773b-771b
.byte 775f-774f
.popsection
.pushsection .altinstr_replacement,"ax"
774:
775:
.popsection
.pushsection .altinstr_aux,"ax"
6: testb $1,${2:a}
jnz ${3:l}
jmp ${4:l}
.popsection'''.replace('"','\\22').replace('\n','\\0A')
        body='@capability = global i8 0\ndefine i32 @configured() {\n'+f'''
callbr void asm sideeffect "{text}", "i,i,i,!i,!i,~{{flags}}"(i32 44,i8 8,ptr @capability)
to label %default [label %yes,label %no]
default: ret i32 11
yes: ret i32 22
no: ret i32 33
}}
'''
        for features,result in (({117:1,44:1},11),({117:1,44:0},33)):
            lifted,_=self.lower(body,features)
            self.assertNotIn('callbr',lifted)
            self.assertIn(f'ret i32 {result}',lifted)
        for features in (None,{}, {117:1}, {117:0,44:0}):
            retained,_=self.lower(body,features)
            self.assertIn('callbr',retained)

    def test_proved_stack_results_remove_only_closed_register_pairs(self):
        declarations='''declare i64 @llvm.read_register.i64(metadata)
declare void @llvm.write_register.i64(metadata,i64)
!0 = !{!"rsp"}
'''
        body='''define i64 @count(i64 %value) {
%stack = call i64 @llvm.read_register.i64(metadata !0)
%v = call {i64,i64} asm "popcntq $2,$0", "={ax},={rsp},{di},{rsp},~{flags}"(i64 %value,i64 %stack)
%sp = extractvalue {i64,i64} %v,1
call void @llvm.write_register.i64(metadata !0,i64 %sp)
%answer = extractvalue {i64,i64} %v,0
ret i64 %answer
}
'''
        lifted,_=self.lower(body+declarations)
        self.assertNotIn('call i64 @llvm.read_register',lifted)
        self.assertNotIn('call void @llvm.write_register',lifted)
        self.assertIn('llvm.ctpop.i64',lifted)
        # The immediate constraint is absent from helper parameters. Project
        # identities against the bound arguments, not source operand indices.
        immediate=body.replace('"popcntq $2,$0"','"movq $2,$0"').replace(
            '"={ax},={rsp},{di},{rsp},~{flags}"(i64 %value,i64 %stack)',
            '"={ax},={rsp},i,{rsp},~{flags}"(i64 17,i64 %stack)')
        lifted,_=self.lower(immediate+declarations)
        self.assertNotIn('call i64 @llvm.read_register',lifted)
        self.assertNotIn('call void @llvm.write_register',lifted)
        self.assertIn('ret i64 17',lifted)
        # Numeric stack observations and instructions interposed before the
        # restore keep their real register intrinsics; no invented SP value.
        live=body.replace('ret i64 %answer','%observed = xor i64 %answer,%stack\nret i64 %observed')
        intervening=body.replace('call void @llvm.write_register',
            'call void @effect()\ncall void @llvm.write_register')+'declare void @effect()\n'
        changed=body.replace('popcntq $2,$0','popcntq $2,$0; addq $$8,%rsp')
        for control in (live,intervening,changed):
            retained,_=self.lower(control+declarations)
            self.assertIn('call i64 @llvm.read_register',retained)
            self.assertIn('call void @llvm.write_register',retained)

    def test_goto_results_are_projected_only_on_unobserved_successors(self):
        for bits,suffix in ((8,'b'),(16,'w'),(32,'l'),(64,'q')):
            body=f'''define i{bits} @choose(i{bits} %input) {{
entry:
%v=callbr i{bits} asm sideeffect "test{suffix} $$1,$1; jz ${{2:l}}; mov{suffix} $1,$0", "=r,r,!i,~{{flags}}"(i{bits} %input) to label %ok [label %skip]
ok: ret i{bits} %v
skip: ret i{bits} 42
}}'''
            lifted,_=self.lower(body)
            self.assertNotIn('callbr',lifted)
            for observed in (body.replace(f'skip: ret i{bits} 42',f'skip: ret i{bits} %v'),
                    body.replace(f'skip: ret i{bits} 42',
                        f'skip: %p=phi i{bits} [ %v, %entry ]\nret i{bits} %p'),
                    body.replace(f'skip: ret i{bits} 42',
                        f'skip: br label %shared\nshared: ret i{bits} %v'),
                    body.replace(f'@choose(i{bits} %input)',f'@choose(i{bits} %input,ptr %dst)').replace(
                        f'skip: ret i{bits} 42',
                        f'skip: store i{bits} %v,ptr %dst\nret i{bits} 42')):
                retained,_=self.lower(observed)
                self.assertIn('callbr',retained)
            # Omitting a returned value cannot omit a read inside the body.
            internal=body.replace('test'+suffix+' $$1,$1',
                'test'+suffix+' $0,$0').replace(f'ok: ret i{bits} %v',f'ok: ret i{bits} 0')
            retained,_=self.lower(internal)
            self.assertIn('callbr',retained)
        pointer='''define ptr @choose(ptr %input) {
entry:
%v=callbr ptr asm sideeffect "testq $1,$1; jz ${2:l}; movq $1,$0", "=r,r,!i,~{flags}"(ptr %input) to label %ok [label %skip]
ok: ret ptr %v
skip: ret ptr null
}'''
        lifted,_=self.lower(pointer)
        self.assertNotIn('callbr',lifted)
        # Any observable member keeps the whole aggregate conservative.
        aggregate='''define i64 @choose(i64 %input) {
entry:
%v=callbr {i64,i8} asm sideeffect "testq $2,$2; jz ${3:l}; movq $2,$0", "=r,={@ccz},r,!i,~{flags}"(i64 %input) to label %ok [label %skip]
ok: %word=extractvalue {i64,i8} %v,0
ret i64 %word
skip: ret i64 42
}'''
        lifted,_=self.lower(aggregate)
        self.assertNotIn('callbr',lifted)
        observed=aggregate.replace('skip: ret i64 42',
            'skip: %other=extractvalue {i64,i8} %v,0\nret i64 %other')
        retained,_=self.lower(observed)
        self.assertIn('callbr',retained)
        for text in ('movq $1,%rsp; jmp ${2:l}','std; jmp ${2:l}'):
            effect=pointer.replace('testq $1,$1; jz ${2:l}; movq $1,$0',text).replace(
                'ok: ret ptr %v','ok: ret ptr null')
            retained,_=self.lower(effect)
            self.assertIn('callbr',retained)

    def lower(self,body,features=None,legacy_table="",passes="p-x86-lower,default<O2>,verify"):
        with tempfile.TemporaryDirectory() as temporary:
            out=Path(temporary);source=out/'input.ll';result=out/'output.ll'
            source.write_text('target triple = "x86_64-pc-linux-gnu"\n'+body)
            table=out/'table.tsv';table.write_text(legacy_table)
            env=dict(os.environ,P_X86_TABLE=str(table))
            if features is not None:
                feature_file=out/'features.tsv'
                feature_file.write_text(''.join(f'{bit}\t{value}\n' for bit,value in features.items()))
                env['EBPFOS_ASM_FILES_FEATURES']=str(feature_file)
            subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),'-passes='+passes,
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
                    source_access=body.replace('%v = call',f'%before=load volatile i{bits},ptr %memory,align {bits//8}\n%v = call').replace(f'ptr align {bits//8} %memory','ptr %memory')
                    proved,_=self.lower(source_access)
                    self.assertNotIn(' asm sideeffect "lock',proved)
                    self.assertIn(f'atomicrmw volatile {operation}',proved)
                    for control in (source_access.replace(f'align {bits//8}','align 1'),
                                    source_access.replace(f'%before=load volatile i{bits},ptr %memory,align {bits//8}\n','')):
                        retained,_=self.lower(control)
                        self.assertIn(' asm sideeffect "lock',retained)
                    precise,_=self.lower(body.replace('~{memory},',''))
                    self.assertIn(f'atomicrmw volatile {operation}',precise)
                    self.assertNotIn('asm sideeffect "", "~{memory}"',precise)
                    for control in (body.replace('lock; ',''),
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
            '"stc; adcq ($2),$0; lock xaddq $0,($2)", "=r,={@ccc},r,0,~{memory}"(ptr %memory,i64 %x)',
        ):
            control,_=self.lower('define {i64,i8} @control(i64 %x,i64 %y,ptr %memory) {\n%v = call {i64,i8} asm sideeffect '+source+'\nret {i64,i8} %v\n}')
            self.assertIn('asm sideeffect '+source.split(', "=')[0],control)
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
    def test_cpuid_preserves_constant_inputs_and_rejects_missing_indexed_inputs(self):
        bindings='!ebpfos.koperation.bindings = !{!0}\n!0 = !{!"cpuid",i32 103}\n'
        for leaf in (0,1,7):
            body=f'''define {{i32,i32,i32,i32}} @query() {{
 %v = call {{i32,i32,i32,i32}} asm "cpuid", "={{ax}},={{bx}},={{cx}},={{dx}},0"(i32 {leaf})
 ret {{i32,i32,i32,i32}} %v
 }}'''
            lifted,_=self.lower(body+bindings)
            if leaf in (0,1):
                self.assertNotIn('asm "cpuid"',lifted)
                self.assertIn('!ebpfos.koperation.func',lifted)
                self.assertNotIn('freeze',lifted)
            else:
                self.assertIn('asm "cpuid"',lifted)
        unknown='''define i32 @query(i32 %leaf) {
 %v = call i32 asm "cpuid", "={ax},0,~{bx},~{cx},~{dx}"(i32 %leaf)
 ret i32 %v
 }'''
        retained,_=self.lower(unknown+bindings)
        self.assertIn('asm "cpuid"',retained)
        indexed='''define {i32,i32} @indexed(i32 %leaf,i32 %subleaf) {
 %v = call {i32,i32} asm "cpuid", "={ax},={cx},0,1,~{bx},~{dx}"(i32 %leaf,i32 %subleaf)
 ret {i32,i32} %v
 }'''
        lifted,_=self.lower(indexed+bindings)
        self.assertNotIn('asm "cpuid"',lifted)
        for leaf in (0,1):
            body=f'define i32 @unbound() {{\n%v = call i32 asm "cpuid", "={{ax}},0,~{{bx}},~{{cx}},~{{dx}}"(i32 {leaf})\nret i32 %v\n}}'
            retained,_=self.lower(body)
            self.assertIn('asm "cpuid"',retained)

    def test_mc_implicit_register_queries_and_configured_timestamp_alternatives(self):
        bindings='''!ebpfos.koperation.bindings = !{!0,!1,!2,!3}
!0 = !{!"rdtsc",i32 101}
!1 = !{!"rdtscp",i32 102}
!2 = !{!"cpuid",i32 103}
!3 = !{!"lfence",i32 104}
'''
        direct='''define {i64,i64,i64,i8} @serial(i32 %x) {
%v = call {i64,i64,i64,i8} asm sideeffect "testl $4,$4; rdtscp", "={ax},={dx},={cx},={@cce},r,~{memory}"(i32 %x)
ret {i64,i64,i64,i8} %v
}
define {i64,i64,i64,i64} @identity(i32 %leaf,i32 %subleaf) {
%v = call {i64,i64,i64,i64} asm sideeffect "cpuid; movl %eax,%eax", "={ax},={bx},={cx},={dx},0,2,~{memory}"(i32 %leaf,i32 %subleaf)
ret {i64,i64,i64,i64} %v
}'''
        lifted,_=self.lower(direct+bindings)
        self.assertNotIn('testl',lifted)
        self.assertNotIn('cpuid;',lifted)
        self.assertIn('!ebpfos.koperation.func',lifted)
        self.assertIn('i32 102',lifted)
        self.assertIn('i32 103',lifted)
        with tempfile.TemporaryDirectory() as temporary:
            out=Path(temporary);source=out/'lifted.ll';report=out/'remaining.json';table=out/'empty.tsv'
            source.write_text(lifted);table.write_text('')
            completed=subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),
                '-passes=p-x86-lower,p-x86-inline-mc-inventory,verify','-disable-output',source],
                env=dict(os.environ,P_X86_TABLE=str(table),P_X86_INLINE_MC_REPORT=str(report)),
                check=True,capture_output=True,text=True)
            self.assertIn('unmapped=0',completed.stderr)
            inventory=json.loads(report.read_text())
            self.assertEqual(inventory['bound_koperations'],2)
            self.assertEqual(inventory['functions_with_nonempty_inline_asm'],0)
        # The Linux alternative entries are ordered. The last enabled entry
        # wins; the selected LFENCE binds its own ordering operation.
        text='''771: rdtsc
772:
.skip -(((781f-780f)-(772b-771b)) > 0) * ((781f-780f)-(772b-771b)),0x90
773:
.skip -(((783f-782f)-(773b-771b)) > 0) * ((783f-782f)-(773b-771b)),0x90
774:
.pushsection .altinstructions,"aM",@progbits,14
.long 771b-.
.long 780f-.
.4byte 642
.byte 774b-771b
.byte 781f-780f
.long 771b-.
.long 782f-.
.4byte 59
.byte 774b-771b
.byte 783f-782f
.popsection
.pushsection .altinstr_replacement,"ax"
780: lfence; rdtsc
781:
782: rdtscp
783:
.popsection'''.replace('"','\\22').replace('\n','\\0A')
        body=f'define {{i64,i64}} @ordered() {{\n%v = call {{i64,i64}} asm sideeffect "{text}", "={{ax}},={{dx}},~{{ecx}}"()\nret {{i64,i64}} %v\n}}'
        for features in ({59:1,642:0},{59:1,642:1},{59:0,642:0},{59:0,642:1}):
            lowered,_=self.lower(body+bindings,features)
            self.assertNotIn('.altinstructions',lowered)
            self.assertIn('!ebpfos.koperation.func',lowered)
            self.assertEqual('= !{i32 104}' in lowered,not features[59] and bool(features[642]))
        missing,_=self.lower(body+bindings.replace('!3 = !{!\"lfence\",i32 104}', '!3 = !{!\"absent\",i32 104}'),{59:0,642:1})
        self.assertIn(' asm ',missing)
        for source,features in ((body,None),(direct,None),
                                (direct.replace('sideeffect ',''),None)):
            control,_=self.lower(source+('' if source==direct else bindings),features)
            self.assertIn(' asm ',control)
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
                    self.assertNotIn('lock cmpxchgq',lifted)
                    self.assertEqual(lifted.count('asm sideeffect "", "~{memory}"'),2)
                else:self.assertIn('asm sideeffect',lifted)
