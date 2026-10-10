#!/usr/bin/env python3
"""Host controls for the opcode refused by the actual MC lifting attempt."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

PLUGIN = Path(os.environ['ASM_INLINE_PLUGIN']).resolve()


class McRefusal(unittest.TestCase):
    def lower(self, body, signature='void', constraints='~{memory},~{flags}', arguments='', bindings=''):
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
            result = subprocess.run(['opt-18', '-load-pass-plugin='+str(PLUGIN),
                '-passes=p-x86-lower,verify', '-S', work/'input.ll', '-o', work/'output.ll'],
                capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            output = (work/'output.ll').read_text()
            diagnostic = subprocess.run(['opt-18', '-load-pass-plugin='+str(PLUGIN),
                '-passes=p-x86-require-lowered', '-disable-output', work/'output.ll'],
                capture_output=True, text=True)
            return output, diagnostic

    def test_later_effect_and_missing_descriptor_are_the_refused_opcode(self):
        for body, opcode in [('movq $$0,%r8;ud2', 'TRAP'),
                             ('movq $$0,%r8;stac', 'STAC'),
                             ('movq $$0,%r8;sfence', 'SFENCE'),
                             ('movq $$0,%r8;negq (%r8)', 'NEG64m'),
                             ('movq $$0,%r8;call unknown_leaf', 'CALL64pcrel32')]:
            with self.subTest(opcode=opcode):
                output, diagnostic = self.lower(body)
                self.assertNotEqual(diagnostic.returncode, 0)
                self.assertIn('opcode='+opcode+';', diagnostic.stderr)
                self.assertNotIn('opcode=MOV64ri32;', diagnostic.stderr)
                self.assertIn('!ebpfos.asm.mc-refusal', output)
                self.assertIn(body, output)
                self.assertNotIn('define private', output)

    def test_whole_function_entry_proof_is_not_attributed_to_ret(self):
        output, diagnostic = self.lower('nop', 'i64', '={ax},~{flags}')
        self.assertNotEqual(diagnostic.returncode, 0)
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
                self.assertNotEqual(diagnostic.returncode,0)
                self.assertIn('opcode='+opcode+';',diagnostic.stderr)
                if opcode=='OR64mi8':self.assertIn('locked opcode=',diagnostic.stderr)
                self.assertNotIn('MC instruction parse failed',diagnostic.stderr)
                self.assertIn(body,output)
        # No opcode is fabricated when decoding or entry-state proof fails.
        for body,signature,constraints in [('.byte 0x0f','void','~{flags}'),
                                            ('.byte 0x90','i64','={ax},~{flags}')]:
            with self.subTest(body=body):
                output,diagnostic=self.lower(body,signature,constraints)
                self.assertNotEqual(diagnostic.returncode,0)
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
        self.assertNotEqual(diagnostic.returncode, 0)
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
            self.assertNotEqual(result.returncode, 0)
            self.assertIn('opcode=TRAP;', result.stderr)
            self.assertNotIn('opcode=SFENCE;', result.stderr)


if __name__ == '__main__':
    unittest.main()
