#!/usr/bin/env python3
"""Host controls for the opcode refused by the actual MC lifting attempt."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

PLUGIN = Path(os.environ['ASM_INLINE_PLUGIN']).resolve()


class McRefusal(unittest.TestCase):
    def lower(self, body, signature='void', constraints='~{memory},~{flags}', arguments='', bindings='', features=None):
        source = f'''target triple = "x86_64-pc-linux-gnu"
define {signature} @probe() {{
 %v = call {signature} asm sideeffect "{body}", "{constraints}"({arguments})
 ret {signature} {'%v' if signature != 'void' else ''}
}}
{bindings}
'''.replace(' %v = call void', ' call void')
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            (work/'input.ll').write_text(source)
            env = dict(os.environ)
            if features is not None:
                (work/'features.tsv').write_text(features)
                env['EBPFOS_ASM_FILES_FEATURES'] = str(work/'features.tsv')
            result = subprocess.run(['opt-18', '-load-pass-plugin='+str(PLUGIN),
                '-passes=p-x86-lower,verify', '-S', work/'input.ll', '-o', work/'output.ll'],
                capture_output=True, text=True, env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            output = (work/'output.ll').read_text()
            diagnostic = subprocess.run(['opt-18', '-load-pass-plugin='+str(PLUGIN),
                '-passes=p-x86-require-lowered', '-disable-output', work/'output.ll'],
                capture_output=True, text=True, env=env)
            return output, diagnostic

    def test_exception_diagnostic_uses_the_configured_alternative(self):
        body = r'''1:rep movsb;.skip 3,0x90;2:\0A.pushsection __ex_table, \22a\22\0A.balign 4\0A.long 1b-.\0A.long 2b-.\0A.long 3\0A.popsection\0A.pushsection .altinstructions, \22a\22\0A.long 1b-.\0A.long 3f-.\0A.long 65536+580\0A.byte 2b-1b\0A.byte 4f-3f\0A.popsection\0A.pushsection .altinstr_replacement, \22ax\22\0A3:call unknown_leaf;4:\0A.popsection'''
        options = dict(signature='{i64,ptr,ptr}',
            constraints='={cx},={di},={si},0,1,2,~{memory},~{flags}',
            arguments='i64 1,ptr null,ptr null',
            bindings='!ebpfos.koperation.bindings=!{!0}\n!0=!{!"fault_rep_movsb",i32 101}\n')
        output, diagnostic = self.lower(body, features='580 0\n', **options)
        self.assertEqual(diagnostic.returncode, 0, diagnostic.stderr)
        self.assertIn('opcode=CALL64pcrel32; exception recovery required', diagnostic.stderr)
        self.assertIn('type/data 3', diagnostic.stderr)
        self.assertNotIn('opcode=MOVSB', diagnostic.stderr)
        self.assertIn(body, output)
        self.assertNotIn('!ebpfos.koperation.func !', output)
        # The other configured arm still uses the existing REP lowering.
        output, diagnostic = self.lower(body, features='580 1\n', **options)
        self.assertEqual(diagnostic.returncode, 0, diagnostic.stderr)
        self.assertNotIn('__ex_table', output)
        self.assertNotIn('unknown_leaf', output)
        self.assertIn('!ebpfos.koperation.func !', output)
        # A missing feature has no decoded opcode; never invent the original.
        output, diagnostic = self.lower(body, features='', **options)
        self.assertEqual(diagnostic.returncode, 0, diagnostic.stderr)
        self.assertIn('missing configured feature 580', diagnostic.stderr)
        self.assertNotIn('opcode=MOVSB', diagnostic.stderr)

    def test_exception_diagnostic_keeps_the_missing_descriptor(self):
        body = r'''1:movq (%rdi),%rax;2:\0A.pushsection __ex_table, \22a\22\0A.balign 4\0A.long 1b-.\0A.long 2b-.\0A.long 3\0A.popsection'''
        output, diagnostic = self.lower(body, signature='i64',
            constraints='={ax},{di},~{memory},~{flags}', arguments='ptr null')
        self.assertEqual(diagnostic.returncode, 0, diagnostic.stderr)
        self.assertIn('opcode=MOV64rm; fault MOV requires its image descriptor', diagnostic.stderr)
        self.assertNotIn('recovery register state requires binding', diagnostic.stderr)
        self.assertIn(body, output)

    def test_later_effect_and_missing_descriptor_are_the_refused_opcode(self):
        for body, opcode in [('movq $$0,%r8;ud2', 'TRAP'),
                             ('movq $$0,%r8;stac', 'STAC'),
                             ('movq $$0,%r8;sfence', 'SFENCE'),
                             ('movq $$0,%r8;negq (%r8)', 'NEG64m'),
                             ('movq $$0,%r8;call unknown_leaf', 'CALL64pcrel32')]:
            with self.subTest(opcode=opcode):
                output, diagnostic = self.lower(body)
                self.assertEqual(diagnostic.returncode, 0, diagnostic.stderr)
                self.assertIn('opcode='+opcode+';', diagnostic.stderr)
                self.assertNotIn('opcode=MOV64ri32;', diagnostic.stderr)
                self.assertIn('!ebpfos.asm.mc-refusal', output)
                self.assertIn(body, output)
                self.assertNotIn('define private', output)

    def test_whole_function_entry_proof_is_not_attributed_to_ret(self):
        output, diagnostic = self.lower('nop', 'i64', '={ax},~{flags}')
        self.assertEqual(diagnostic.returncode, 0, diagnostic.stderr)
        self.assertIn('function reads incoming state not bound by its caller ABI', diagnostic.stderr)
        self.assertNotIn('opcode=RET64', diagnostic.stderr)
        self.assertIn('!{!"", !"', output)

    def test_encoded_instructions_keep_the_decoded_failure(self):
        for body,opcode in [('.byte 0x66,0x0f,0xae,0xf1','TPAUSE'),
                            ('.byte 0x0f,0x0b','TRAP'),
                            ('.byte 0x0f,0x01,0xcb','STAC'),
                            ('.byte 0xf0,0x48,0x83,0x08,0x01','OR64mi8')]:
            with self.subTest(opcode=opcode):
                output,diagnostic=self.lower(body)
                self.assertEqual(diagnostic.returncode,0,diagnostic.stderr)
                self.assertIn('opcode='+opcode+';',diagnostic.stderr)
                if opcode=='OR64mi8':self.assertIn('locked opcode=',diagnostic.stderr)
                self.assertNotIn('MC instruction parse failed',diagnostic.stderr)
                self.assertIn(body,output)
        # No opcode is fabricated when decoding or entry-state proof fails.
        for body,signature,constraints in [('.byte 0x0f','void','~{flags}'),
                                            ('.byte 0x90','i64','={ax},~{flags}')]:
            with self.subTest(body=body):
                output,diagnostic=self.lower(body,signature,constraints)
                self.assertEqual(diagnostic.returncode,0,diagnostic.stderr)
                self.assertNotIn('MC instruction parse failed',diagnostic.stderr)
                self.assertNotIn('opcode=RET64',diagnostic.stderr)
                self.assertIn(body,output)

    def test_locked_first_instruction_keeps_its_storage_contract(self):
        for lead in ('', 'movq $$0,%r8;'):
            for operation in ('or', 'and', 'xor'):
                for suffix, bits in (('b', 8), ('w', 16), ('l', 32), ('q', 64)):
                    with self.subTest(lead=lead, operation=operation, bits=bits):
                        _, diagnostic = self.lower(lead+'lock '+operation+suffix+' $$1,(%r8)')
                        self.assertIn('locked opcode='+operation.upper()+str(bits), diagnostic.stderr)
                        self.assertIn('atomic memory update requires typed storage', diagnostic.stderr)

    def test_successful_lift_carries_no_refusal(self):
        output, diagnostic = self.lower('movq $$7,%rax', 'i64', '={ax},~{flags}')
        self.assertEqual(diagnostic.returncode, 0, diagnostic.stderr)
        self.assertNotIn('!ebpfos.asm.mc-refusal', output)
        self.assertNotIn(' asm ', output)

    def test_prefix_without_a_memory_update_is_not_attributed_to_ret(self):
        output, diagnostic = self.lower('movq $$0,%r8;lock')
        self.assertEqual(diagnostic.returncode, 0, diagnostic.stderr)
        self.assertNotIn('locked opcode=RET64', diagnostic.stderr)
        self.assertIn('asm sideeffect', output)

    def test_stale_refusal_is_replaced_by_the_current_attempt(self):
        # A second lowering pass queries the same still-unlowered source.
        # Its recorded opcode/reason must continue to name this attempt.
        output, diagnostic = self.lower('movq $$0,%r8;ud2')
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            (work/'input.ll').write_text(output.replace('!"TRAP",', '!"SFENCE",'))
            result = subprocess.run(['opt-18', '-load-pass-plugin='+str(PLUGIN),
                '-passes=p-x86-lower,p-x86-require-lowered', '-disable-output', work/'input.ll'],
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('opcode=TRAP;', result.stderr)
            self.assertNotIn('opcode=SFENCE;', result.stderr)
