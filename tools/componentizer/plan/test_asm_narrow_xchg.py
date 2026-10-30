#!/usr/bin/env python3
"""MC narrow-XCHG binding controls; placeholder IDs are never loaded."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

PLUGIN = Path(os.environ['ASM_INLINE_PLUGIN']).resolve()


class NarrowExchange(unittest.TestCase):
    def lower(self, bits, binding=True, prefix='', alignment=1,
              different_pointer=False, pointee=None, modifier=None,
              segment='', table=True):
        pointee = bits if pointee is None else pointee
        modifier = ('b' if bits == 8 else 'w') if modifier is None else modifier
        suffix = 'b' if bits == 8 else 'w'
        descriptor = 101 if bits == 8 else 102
        source = f'''target triple = "x86_64-pc-linux-gnu"
define i{bits} @exchange(ptr align {alignment} %p,ptr %other,i{bits} %new) {{
 %old=call i{bits} asm sideeffect "{prefix}xchg{suffix} ${{0:{modifier}}}, {segment}$1", "=r,=*m,0,*m,~{{memory}},~{{cc}},~{{dirflag}},~{{fpsr}},~{{flags}}"(ptr elementtype(i{pointee}) %p,i{bits} %new,ptr elementtype(i{pointee}) {'%other' if different_pointer else '%p'})
 ret i{bits} %old
}}
'''
        if table:
            source += '!ebpfos.koperation.bindings=!{' + ('!0' if binding else '') + '}\n'
            if binding:
                source += f'!0=!{{!"locked_xchg{bits}",i32 {descriptor}}}\n'
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            (work/'input.ll').write_text(source)
            env = dict(os.environ)
            # A missing authoritative table row must override environment IDs.
            env[f'P_X86_KOP_LOCKED_XCHG{bits}_BTF_ID'] = str(descriptor)
            result = subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),
                '-passes=p-x86-lower,verify','-S',work/'input.ll','-o',work/'output.ll'],
                capture_output=True,text=True,env=env)
            self.assertEqual(result.returncode,0,result.stderr)
            output = (work/'output.ll').read_text()
            diagnostic = subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),
                '-passes=p-x86-require-lowered','-disable-output',work/'output.ll'],
                capture_output=True,text=True,env=env)
            return output, diagnostic

    def test_bound_exact_width_old_value_and_footprint(self):
        for bits, descriptor in ((8,101),(16,102)):
            for alignment in (1,bits//8):
                for prefix in ('','lock '):
                    with self.subTest(bits=bits,alignment=alignment,prefix=prefix):
                        out, diagnostic = self.lower(bits,prefix=prefix,alignment=alignment)
                        self.assertEqual(diagnostic.returncode,0,diagnostic.stderr)
                        self.assertNotIn('xchg'+('b' if bits == 8 else 'w')+' ${',out)
                        self.assertEqual(out.count('!ebpfos.koperation.func !'),1)
                        self.assertIn(f'!{{i32 {descriptor}}}',out)
                        self.assertIn(f'!{{i32 0, i32 {bits//8}, i1 true}}',out)
                        self.assertIn('!ebpfos.asm.preserves-df !',out)
                        self.assertIn(f'zext i{bits} %new to i32',out)
                        self.assertIn(f'to i{bits}',out)
                        self.assertNotIn('atomicrmw',out)
                        self.assertNotRegex(out, '(?m)^\\s*(?:%[^\\n=]+\\s*=\\s*)?store\\b')
                        self.assertNotRegex(out, '(?m)^\\s*(?:%[^\\n=]+\\s*=\\s*)?load\\b')

    def test_missing_binding_preserves_source_and_names_required_contract(self):
        for bits in (8,16):
            out, diagnostic = self.lower(bits,binding=False)
            self.assertEqual(diagnostic.returncode,0,diagnostic.stderr)
            self.assertIn('KOperation binding missing: locked_xchg'+str(bits),diagnostic.stderr)
            self.assertIn(' asm sideeffect "xchg',out)
            self.assertNotIn('!ebpfos.koperation.func !',out)
            self.assertNotRegex(out, '(?m)^\\s*(?:%[^\\n=]+\\s*=\\s*)?store\\b')
            self.assertNotRegex(out, '(?m)^\\s*(?:%[^\\n=]+\\s*=\\s*)?load\\b')

    def test_guarded_operand_forms_do_not_borrow_the_descriptor(self):
        for bits in (8,16):
            for options in ({'different_pointer':True},{'pointee':32},
                            {'modifier':'q'},{'segment':'%gs:'},
                            {'prefix':'rep '},{'prefix':'movl $$0,%eax;'}):
                with self.subTest(bits=bits,**options):
                    out, diagnostic = self.lower(bits,**options)
                    self.assertEqual(diagnostic.returncode,0,diagnostic.stderr)
                    self.assertIn(' asm ',out)
                    self.assertNotIn('!ebpfos.koperation.func !',out)
