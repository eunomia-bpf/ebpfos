#!/usr/bin/env python3
"""Host controls for constraint bits versus decoded full-register writes."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

PLUGIN = Path(os.environ['ASM_INLINE_PLUGIN']).resolve()


class RegisterWidths(unittest.TestCase):
    def lower(self, body, result=64, argument=32, constraint='r', metadata=''):
        source = f'''target triple = "x86_64-pc-linux-gnu"
define i{result} @probe(i{argument} %input) {{
 %v = call i{result} asm "{body}", "=r,{constraint},~{{flags}}"(i{argument} %input){metadata}
 ret i{result} %v
}}
'''
        if metadata:
            source += '!0 = !{i32 9}\n'
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            (work/'input.ll').write_text(source)
            completed = subprocess.run(['opt-18', '-load-pass-plugin='+str(PLUGIN),
                '-passes=p-x86-lower,verify', '-S', work/'input.ll', '-o', work/'output.ll'],
                capture_output=True, text=True)
            self.assertEqual(completed.returncode, 0, completed.stderr)
            return (work/'output.ll').read_text()

    def test_unbound_input_high_bits_stay_unbound(self):
        for constraint in ('r', 'q', 'er'):
            for body in ('movq ${1:q},$0', 'movq ${1:q},$0; notq $0',
                         'movl $1,${0:k}; xorq ${1:q},$0'):
                with self.subTest(constraint=constraint, body=body):
                    output = self.lower(body, constraint=constraint)
                    self.assertIn(' asm ', output)
                    self.assertNotIn('zext i32 %input to i64', output)

    def test_decoded_narrow_write_defines_the_complete_output(self):
        for operation in ('movl $1,${0:k}', 'addl $$0,${0:k}',
                          'shrl $$32,${0:k}', 'notl ${0:k}'):
            with self.subTest(operation=operation):
                tied = operation != 'movl $1,${0:k}'
                output = self.lower(operation+'; notq $0',
                    argument=64 if tied else 32, constraint='0' if tied else 'r')
                self.assertNotIn(' asm ', output)
                self.assertIn('zext i32', output)

    def test_full_input_and_narrow_return_keep_lifting(self):
        for result, argument, body in ((64, 64, 'movq $1,$0; notq $0'),
                                      (32, 32, 'movl $1,$0; notl $0'),
                                      (32, 64, 'movq $1,${0:q}; notl $0')):
            with self.subTest(result=result, argument=argument):
                self.assertNotIn(' asm ', self.lower(body, result=result, argument=argument))

    def test_proved_native_bits_use_the_common_lifter(self):
        output = self.lower('movq ${1:q},$0',
            metadata=', !ebpfos.asm.zero-high-banks !0')
        self.assertNotIn(' asm ', output)
        self.assertIn('zext i32', output)


if __name__ == '__main__':
    unittest.main()
