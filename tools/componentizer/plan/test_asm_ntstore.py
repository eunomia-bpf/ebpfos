#!/usr/bin/env python3
"""MC controls for ordinary MOVNTI; execution/footprints are tested in KVM."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

PLUGIN=Path(os.environ['ASM_INLINE_PLUGIN']).resolve()

class Ntstore(unittest.TestCase):
    def lower(self,instruction,bindings=True):
        source=f'''target triple = "x86_64-pc-linux-gnu"
define void @store(ptr %address,i64 %value) {{
 call void asm sideeffect "{instruction}", "r,r,~{{memory}},~{{flags}}"(ptr %address,i64 %value)
 ret void
}}
'''
        if bindings:
            source+='''!ebpfos.koperation.bindings=!{!0,!1}
!0=!{!"ntstore32",i32 101}
!1=!{!"ntstore64",i32 102}
'''
        with tempfile.TemporaryDirectory() as directory:
            work=Path(directory);(work/'input.ll').write_text(source)
            result=subprocess.run(['opt-18','-load-pass-plugin='+str(PLUGIN),
                '-passes=p-x86-lower,verify','-S',work/'input.ll','-o',work/'output.ll'],
                capture_output=True,text=True)
            self.assertEqual(result.returncode,0,result.stderr)
            return (work/'output.ll').read_text()

    def test_widths_and_address_modes(self):
        for part in ('k','q'):
            for address in ('($0)','3($0)'):
                with self.subTest(part=part,address=address):
                    output=self.lower('movnti ${1:'+part+'},'+address)
                    self.assertNotIn('movnti ',output)
                    self.assertIn('!ebpfos.koperation.memory',output)
                    self.assertIn('!ebpfos.koperation.func',output)

    def test_missing_binding_and_unsupported_prefix_context_stay_open(self):
        probes=[('movnti ${1:q},($0)',False),
                ('lock movnti ${1:q},($0)',True),
                ('movnti ${1:q},%gs:($0)',True),
                ('movnti ${1:k},(%eax)',True)]
        for instruction,bindings in probes:
            with self.subTest(instruction=instruction,bindings=bindings):
                output=self.lower(instruction,bindings)
                self.assertIn(' asm ',output)
                self.assertNotIn('!ebpfos.koperation.func',output)

if __name__=='__main__': unittest.main()
