#!/usr/bin/env python3
"""MC assembly diagnostics; no kernel execution is claimed by these tests."""
import ctypes
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE=Path(__file__).resolve().parent

class ModuleAssembly(unittest.TestCase):
    def test_directives_code_bytes_relocations_and_native_store(self):
        with tempfile.TemporaryDirectory() as temp:
            work=Path(temp)
            flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','irreader','object','mc','mcparser','x86','support','--system-libs'],text=True).split()
            for source,name in [(HERE/'fixtures/asm_module_symbols.cpp','symbols'),(HERE/'asm_module_object.cpp','module-object')]:
                subprocess.run(['clang++-18',source,*flags,'-std=c++17','-O2','-o',work/name],check=True,capture_output=True)
            subprocess.run([work/'symbols'],check=True,capture_output=True)
            fixture=HERE/'fixtures/asm_module_object.ll'
            subprocess.run([work/'module-object',fixture,work/'mc.o',work/'report.json'],check=True,capture_output=True)
            report=json.loads((work/'report.json').read_text())
            self.assertEqual(report['source'],'original-module.c')
            self.assertEqual(report['labels'],['module_store','module_tail'])
            # Clang independently assembles the identical original module asm.
            subprocess.run(['clang-18','-O0','-c',fixture,'-o',work/'clang.o'],check=True,capture_output=True)
            for name in ('mc','clang'):
                subprocess.run(['llvm-objcopy-18','--dump-section=.text='+str(work/(name+'.text')),work/(name+'.o')],check=True,capture_output=True)
            self.assertEqual((work/'mc.text').read_bytes(),(work/'clang.text').read_bytes())
            relocs=subprocess.check_output(['llvm-readelf-18','-r',work/'mc.o'],text=True)
            self.assertIn('R_X86_64_PLT32',relocs)
            self.assertIn('external_callee - 4',relocs)
            source=work/'callee.c';source.write_text('void external_callee(void) {}\n')
            subprocess.run(['clang-18','-shared','-fPIC',source,work/'mc.o','-o',work/'native.so'],check=True,capture_output=True)
            library=ctypes.CDLL(str(work/'native.so'))
            library.module_store.argtypes=[ctypes.c_void_p]
            for value in (0,1,0xffffffff):
                words=(ctypes.c_uint32*3)(value,value,value)
                library.module_store(ctypes.byref(words,4))
                self.assertEqual(list(words),[value,0x1234,value])

if __name__=='__main__':unittest.main()
