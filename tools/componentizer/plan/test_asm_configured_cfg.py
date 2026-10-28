#!/usr/bin/env python3
"""Configured MC diagnostics; joined lowering also requires ASM_INLINE_PLUGIN.
Execution evidence is separate KVM.
"""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

PLUGIN = Path(os.environ['ASM_FILE_BATCH_PLUGIN']).resolve()


class ConfiguredCFG(unittest.TestCase):
    def run_batch(self, assembly, ir, names, feature=0, native=False, inline=False):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            (work/'input.S').write_text(assembly)
            subprocess.run(['llvm-mc-18', '-triple=x86_64-linux-gnu', '-filetype=obj',
                            work/'input.S', '-o', work/'input.o'], check=True, capture_output=True)
            (work/'input.ll').write_text('target triple = "x86_64-linux-gnu"\n'+ir)
            (work/'features.tsv').write_text(f'7 {feature}\n')
            catalog=dict(functions=[dict(function=name,
                size=1, source_candidates=[dict(object=str(work/'input.o'),
                    nonrelocated_bytes_match=True)]) for name in names])
            if native:
                subprocess.run(['ld.lld-18', work/'input.o', '-e', 'caller', '-o', work/'native.elf',
                                '-Map='+str(work/'native.map')], check=True, capture_output=True)
                catalog['linker_map']=str(work/'native.map')
            (work/'catalog.json').write_text(json.dumps(catalog))
            env=dict(os.environ, EBPFOS_ASM_FILES_CATALOG=str(work/'catalog.json'),
                     EBPFOS_ASM_FILES_FEATURES=str(work/'features.tsv'),
                     EBPFOS_ASM_FILES_IMAGE=str(work/'native.elf') if native else 'none',
                     EBPFOS_ASM_FILES_REPORT=str(work/'report.json'))
            inline_options=['-load-pass-plugin='+os.environ['ASM_INLINE_PLUGIN']] if inline else []
            pipeline='ebpfos-asm-file-batch,'+('p-x86-lower,default<O2>,' if inline else '')+'verify'
            subprocess.run(['opt-18', '-load-pass-plugin='+str(PLUGIN), *inline_options,
                            '-passes='+pipeline, work/'input.ll',
                            '-S', '-o', work/'output.ll'], check=True, capture_output=True, env=env)
            return json.loads((work/'report.json').read_text()), (work/'output.ll').read_text()

    def test_replaced_call_carries_only_native_proved_register_bits(self):
        template='''1: call leaf
.skip 10,0x90
2:
.pushsection .altinstr_replacement,"ax"
4: addq $17,%rax
5:
.popsection
.pushsection .altinstructions,"a"
.long 1b-.,4b-.,7
.byte 2b-1b,5b-4b
.popsection'''
        native='''.text
.globl leaf
.type leaf,@function
leaf: addq $17,%rax
retq
.size leaf,.-leaf
.globl caller
.type caller,@function
caller:
movl %edi,%eax
'''+template+'''
retq
.size caller,.-caller
'''
        text=template.replace('"','\\22').replace('\n','\\0A').replace('$','$$')
        ir=f'''define i64 @caller(i32 %v) {{
%r=call i64 asm sideeffect "{text}", "={{ax}},{{ax}},~{{cc}}"(i32 %v)
ret i64 %r
}}
'''
        report, lowered=self.run_batch(native,ir,['leaf'],1,native=True,inline=True)
        self.assertEqual(report['native_inline_register_sites'],1,report)
        self.assertEqual(report['rebound_callers'],[],report)
        self.assertNotIn('asm sideeffect',lowered)
        self.assertIn('zext i32',lowered)
        for definition in ('movw %di,%ax', 'movabsq $0x100000000,%rax',
                           'testl %edi,%edi\njz 6f\nmovl %edi,%eax\n6:'):
            report, lowered=self.run_batch(native.replace('movl %edi,%eax',definition),
                                           ir,['leaf'],1,native=True)
            self.assertEqual(report['native_inline_register_sites'],0,report)
            self.assertNotIn('!ebpfos.asm.zero-high-banks',lowered)

    def test_nonfaulting_configured_exception_sites_have_no_recovery_edge(self):
        source='''.text
.globl leaf
.type leaf,@function
leaf:
1: movq (%rdi),%rax
.fill 2,1,0x90
2: leaq 17(%rdi),%rax
retq
3: movl $0,%eax
retq
.size leaf,.-leaf
.pushsection .altinstr_replacement,"ax"
4: jmp 2b
5:
.popsection
.pushsection .altinstructions,"a"
.long 1b-.,4b-.,7
.byte 2b-1b,5b-4b
.popsection
.pushsection __ex_table,"a"
.balign 4
.long 1b-.,3b-.,3
.popsection
'''
        report, ir=self.run_batch(source, 'declare i64 @leaf(ptr)\n', ['leaf'], 1)
        self.assertEqual(report['lifted'], 1, report)
        self.assertNotIn('asm ', ir)
        # The original load still needs real fault semantics when selected.
        report, _=self.run_batch(source, 'declare i64 @leaf(ptr)\n', ['leaf'], 0)
        self.assertEqual(report['lifted'], 0, report)
        self.assertIn('descriptor', report['functions'][0]['failure'])
        # An active branch to the fixup must not be pruned merely because
        # the branch itself cannot fault.
        report, _=self.run_batch(source.replace('4: jmp 2b', '4: jmp 3b').replace('3: movl $0,%eax\nretq', '3: ud2'),
                               'declare i64 @leaf(ptr)\n', ['leaf'], 1)
        self.assertEqual(report['lifted'], 0, report)

    def test_inert_exception_record_does_not_erase_native_register_facts(self):
        source='''.text
.globl leaf
.type leaf,@function
leaf: addq $17,%rax
retq
.size leaf,.-leaf
.globl caller
.type caller,@function
caller:
movl %edi,%eax
1: .skip 10,0x90
2: call leaf
retq
.size caller,.-caller
.pushsection .altinstr_replacement,"ax"
4: jmp 2b
5:
.popsection
.pushsection .altinstructions,"a"
.long 1b-.,4b-.,7
.byte 2b-1b,5b-4b
.popsection
.pushsection __ex_table,"a"
.balign 4
.long 1b-.,2b-.,3
.popsection
'''
        ir='''define i64 @caller(i32 %v) {
%r=call i64 asm sideeffect "call leaf", "={ax},{ax}"(i32 %v)
ret i64 %r
}
'''
        for feature in (0,1):
            report, _=self.run_batch(source, ir, ['leaf'], feature, native=True)
            self.assertEqual(report['lifted'], 1, report)
            self.assertEqual(report['functions'][0]['native_caller_zero_high_inputs'], [0])
        report, _=self.run_batch(source.replace('4: jmp 2b',
            '4: movabsq $0x100000000,%rax'), ir, ['leaf'], 1, native=True)
        self.assertEqual(report['lifted'], 0, report)

    def test_only_unreachable_instructions_and_fault_records_are_removed(self):
        source='''.text
.globl leaf
.type leaf,@function
leaf:
1: jmp 3f
2: rdmsr
4: ud2
3: leaq 17(%rdi,%rdi,2),%rax
retq
.size leaf,.-leaf
.pushsection __ex_table,"a"
.balign 4
.long 2b-.
.long 4b-.
.long 9
.popsection
'''
        report, ir=self.run_batch(source, 'declare i64 @leaf(i64)\n', ['leaf'])
        self.assertEqual(report['lifted'], 1, report)
        self.assertNotIn('asm ', ir)
        for control in (source.replace('1: jmp 3f', '1: testq %rdi,%rdi\njz 3f'),
                        source.replace('1: jmp 3f', '1: nop')):
            report, _=self.run_batch(control, 'declare i64 @leaf(i64)\n', ['leaf'])
            self.assertEqual(report['lifted'], 0, report)
            self.assertIn('typed invalid-opcode exception context', report['functions'][0]['failure'])

    def test_configured_caller_register_facts_follow_selected_instructions(self):
        leaf='''.text
.globl leaf
.type leaf,@function
leaf: addq $17,%rax
retq
.size leaf,.-leaf
'''
        call_ir='''define i64 @caller(i32 %v) {
%r=call i64 asm sideeffect "call leaf", "={ax},{ax}"(i32 %v)
ret i64 %r
}
'''
        cases=[
            # An inactive overwrite supplies no register definition.
            ('movl %edi,%eax\n1: .skip 10,0x90\n2:\ncall leaf',
             'movabsq $0x100000000,%rax', True, False),
            # A selected narrow write proves the high half from machine code.
            ('1: movabsq $0x100000000,%rax\n2:\ncall leaf',
             'movl %edi,%eax', False, True),
            # A replacement branch bypasses that narrow definition.
            ('1: .skip 5,0x90\n2:\nmovl %edi,%eax\n3: call leaf',
             'jmp 3b', True, False),
        ]
        for original, replacement, default_ok, selected_ok in cases:
            source=leaf+f'''.globl caller
.type caller,@function
caller:
{original}
retq
.size caller,.-caller
.pushsection .altinstr_replacement,"ax"
4: {replacement}
5:
.popsection
.pushsection .altinstructions,"a"
.long 1b-.,4b-.,7
.byte 2b-1b,5b-4b
.popsection
'''
            for feature, expected in ((0,default_ok),(1,selected_ok)):
                with self.subTest(original=original, feature=feature):
                    report, _=self.run_batch(source, call_ir, ['leaf'], feature, native=True)
                    row=report['functions'][0]
                    self.assertEqual(row['lifted'], expected, report)
                    if expected:self.assertEqual(row['native_caller_zero_high_inputs'], [0])
                    else:self.assertIn('incoming state', row['failure'])

    def test_replacement_call_has_its_own_incoming_register_state(self):
        source='''.text
.globl leaf
.type leaf,@function
leaf: addq $17,%rax
retq
.size leaf,.-leaf
.globl caller
.type caller,@function
caller:
movl %edi,%eax
1: .skip 5,0x90
2: retq
.size caller,.-caller
.pushsection .altinstr_replacement,"ax"
4: call leaf
5:
.popsection
.pushsection .altinstructions,"a"
.long 1b-.,4b-.,7
.byte 2b-1b,5b-4b
.popsection
'''
        template='''1: .skip 5,0x90
2:
.pushsection .altinstr_replacement,"ax"
4: call leaf
5:
.popsection
.pushsection .altinstructions,"a"
.long 1b-.,4b-.,7
.byte 2b-1b,5b-4b
.popsection'''.replace('"','\\22').replace('\n','\\0A')
        ir=f'''define i64 @caller(i32 %v) {{
%r=call i64 asm sideeffect "{template}", "={{ax}},{{ax}}"(i32 %v)
ret i64 %r
}}
'''
        report, lowered=self.run_batch(source, ir, ['leaf'], 1, native=True)
        row=report['functions'][0]
        self.assertTrue(row['lifted'], report)
        self.assertEqual(row['native_caller_zero_high_inputs'], [0])
        self.assertEqual(report['rebound_callers'], ['caller'])
        self.assertNotIn('asm sideeffect', lowered)
        report, _=self.run_batch(source.replace('movl %edi,%eax','movw %di,%ax'), ir,
                                 ['leaf'], 1, native=True)
        self.assertFalse(report['functions'][0]['lifted'], report)

    def test_fixed_alternative_call_rebinds_only_a_configured_bare_call(self):
        source='''.text
.globl leaf
.type leaf,@function
leaf: leaq 17(%rdi),%rax
retq
.size leaf,.-leaf
'''
        template='''1: call leaf
2:
.pushsection .altinstr_replacement,"ax"
4: movl $$7,%eax
5:
.popsection
.pushsection .altinstructions,"a"
.long 1b-.,4b-.,7
.byte 2b-1b,5b-4b
.popsection'''
        def ir(text):
            escaped=text.replace('"','\\22').replace('\n','\\0A')
            return f'''define i64 @caller(i64 %v) {{
%r=call i64 asm sideeffect "{escaped}", "={{ax}},{{di}}"(i64 %v)
ret i64 %r
}}
'''
        report, lowered=self.run_batch(source, ir(template), ['leaf'], 0)
        self.assertEqual(report['rebound_callers'], ['caller'], report)
        self.assertIn('call i64 @leaf(i64 %v)', lowered)
        self.assertNotIn('asm sideeffect', lowered)
        for feature, text in ((1,template),
                              (0,template+'\n.pushsection __ex_table,"a"\n.long 1b-.,2b-.,3\n.popsection'),
                              (0,template+'\n.pushsection .rodata,"a"\n.long 7\n.popsection')):
            report, lowered=self.run_batch(source, ir(text), ['leaf'], feature)
            self.assertEqual(report['rebound_callers'], [], report)
            self.assertIn('asm sideeffect', lowered)

    def test_alternative_selection_precedes_reachability(self):
        source='''.text
.globl leaf
.type leaf,@function
leaf:
1: jmp 3f
2: ud2
3: leaq 17(%rdi,%rdi,2),%rax
retq
.size leaf,.-leaf
.pushsection .altinstr_replacement,"ax"
4: .byte 0x90,0x90
5:
.popsection
.pushsection .altinstructions,"a"
.long 1b-.
.long 4b-.
.long 7
.byte 2b-1b,5b-4b
.popsection
'''
        report, _=self.run_batch(source, 'declare i64 @leaf(i64)\n', ['leaf'], 0)
        self.assertEqual(report['lifted'], 1, report)
        report, _=self.run_batch(source, 'declare i64 @leaf(i64)\n', ['leaf'], 1)
        self.assertEqual(report['lifted'], 0, report)
        self.assertIn('typed invalid-opcode exception context', report['functions'][0]['failure'])

    def test_reachable_recovery_enters_the_original_shared_symbol_offset(self):
        source='''.section .fixup,"ax"
.type shared,@function
shared: ud2
handler: movq $-14,%rax
retq
.size shared,.-shared
.text
.globl leaf
.type leaf,@function
leaf:
xorl %eax,%eax
1: movq (%rdi),%rax
retq
.size leaf,.-leaf
.pushsection __ex_table,"a"
.balign 4
.long 1b-.
.long handler-.
.long 3
.popsection
'''
        ir='declare i64 @leaf(ptr)\n!ebpfos.koperation.bindings=!{!0}\n!0=!{!"fault_mov64",i32 101}\n'
        report, lowered=self.run_batch(source, ir, ['leaf'])
        self.assertEqual(report['lifted'], 1, report)
        self.assertIn('-14', lowered)
        report, _=self.run_batch(source.replace('.long handler-.', '.long shared-.'), ir, ['leaf'])
        self.assertEqual(report['lifted'], 0, report)
        self.assertIn('typed invalid-opcode exception context', report['functions'][0]['failure'])

    def test_recovery_reachability_includes_a_back_branch_into_the_body(self):
        source='''.section .fixup,"ax"
.type shared,@function
shared: jmp dead
.size shared,.-shared
.text
.globl leaf
.type leaf,@function
leaf:
xorl %eax,%eax
1: movq (%rdi),%rax
retq
dead: ud2
retq
.size leaf,.-leaf
.pushsection __ex_table,"a"
.balign 4
.long 1b-.
.long shared-.
.long 3
.popsection
'''
        ir='declare i64 @leaf(ptr)\n!ebpfos.koperation.bindings=!{!0}\n!0=!{!"fault_mov64",i32 101}\n'
        report, _=self.run_batch(source, ir, ['leaf'])
        self.assertEqual(report['lifted'], 0, report)
        self.assertIn('typed invalid-opcode exception context', report['functions'][0]['failure'])

    def test_two_fault_sites_enter_different_offsets_of_one_shared_symbol(self):
        source='''.section .fixup,"ax"
.type shared,@function
shared: ud2
handler1: movq $-14,%rax
retq
handler2: movq $-5,%rax
retq
.size shared,.-shared
.text
.globl leaf
.type leaf,@function
leaf:
xorl %eax,%eax
1: movq (%rdi),%rax
testq %rsi,%rsi
jz 3f
2: movq (%rdi),%rax
3: retq
.size leaf,.-leaf
.pushsection __ex_table,"a"
.balign 4
.long 1b-.
.long handler1-.
.long 3
.long 2b-.
.long handler2-.
.long 3
.popsection
'''
        ir='declare i64 @leaf(ptr,i64)\n!ebpfos.koperation.bindings=!{!0}\n!0=!{!"fault_mov64",i32 101}\n'
        report, lowered=self.run_batch(source, ir, ['leaf'])
        self.assertEqual(report['lifted'], 1, report)
        self.assertIn('-14', lowered)
        self.assertIn('-5', lowered)

    def test_configured_call_binds_abi_without_removing_caller_metadata(self):
        source=''.join(f'''.text
.globl leaf{i}
.type leaf{i},@function
leaf{i}: leaq {i}(%rdi),%rax
retq
.size leaf{i},.-leaf{i}
''' for i in (1,2))
        template='''1: call leaf1
2:
.pushsection .altinstr_replacement,"ax"
4: call leaf2
5:
.popsection
.pushsection .altinstructions,"a"
.long 1b-.
.long 4b-.
.long 7
.byte 2b-1b,5b-4b
.popsection
.pushsection __ex_table,"a"
.balign 4
.long 1b-.
.long 2b-.
.long 3
.popsection'''
        def call_ir(text):
            escaped=text.replace('"','\\22').replace('\n','\\0A')
            return f'''define i64 @caller(i64 %v) {{
%r=call i64 asm sideeffect "{escaped}", "={{ax}},{{di}},~{{memory}},~{{flags}}"(i64 %v)
ret i64 %r
}}
'''
        for feature, chosen in ((0,'leaf1'),(1,'leaf2')):
            report, ir=self.run_batch(source, call_ir(template), ['leaf1','leaf2'], feature)
            rows={r['function']:r for r in report['functions']}
            self.assertTrue(rows[chosen]['lifted'], report)
            self.assertEqual(rows['leaf2' if chosen=='leaf1' else 'leaf1']['lifted'], bool(feature), report)
            self.assertIn('__ex_table', ir)
            self.assertIn('asm sideeffect', ir)
            self.assertEqual(report['rebound_callers'], [])
        for control in (template.replace('.long 3\n','.long 1\n'),
                        template.replace('.long 2b-.\n.long 3','.long 1b-.\n.long 3'),
                        'xorq %rdi,%rdi\n'+template):
            report, _=self.run_batch(source, call_ir(control), ['leaf1','leaf2'], 1)
            self.assertEqual(report['lifted'], 0, report)
