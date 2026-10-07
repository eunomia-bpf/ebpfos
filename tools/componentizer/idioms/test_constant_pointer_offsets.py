#!/usr/bin/env python3
"""LLVM diagnostics; actual kernel execution is recorded by the assembly pilot."""
import ctypes
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE=Path(__file__).resolve().parent

class ConstantPointerOffsets(unittest.TestCase):
    def test_constant_loads_phi_uses_and_unsupported_pointer_forms(self):
        with tempfile.TemporaryDirectory() as temp:
            work=Path(temp)
            flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','passes','analysis','--system-libs'],text=True).split()
            subprocess.run(['clang++-18','-shared','-fPIC',HERE/'constant_pointer_offsets.cpp',*flags,'-std=c++17','-O2','-o',work/'pass.so'],check=True,capture_output=True)
            subprocess.run(['opt-18','-load-pass-plugin='+str(work/'pass.so'),'-passes=function(ebpfos-constant-pointer-offsets),verify','-S',HERE/'constant-pointer-offsets-fixture.ll','-o',work/'lowered.ll'],check=True,capture_output=True)
            lowered=(work/'lowered.ll').read_text()
            phi=lowered.split('define i64 @offset_phi',1)[1].split('\n}',1)[0]
            self.assertIn('getelementptr i8',phi)
            self.assertIn('phi ptr',phi)
            for name in ('unknown_or','narrow','nonintegral','short_index'):
                body=lowered.split('@'+name+'(',1)[1].split('\n}',1)[0]
                self.assertIn('inttoptr',body)
                self.assertNotIn('getelementptr',body)
            subprocess.run(['opt-18','-passes=default<O2>,verify','-S',work/'lowered.ll','-o',work/'optimized.ll'],check=True,capture_output=True)
            constant=(work/'optimized.ll').read_text().split('@constant_loads()',1)[1].split('\n}',1)[0]
            self.assertIn('ret i32 23',constant)
            self.assertNotIn('load ',constant)
            libraries=[]
            for name,source in [('original',HERE/'constant-pointer-offsets-fixture.ll'),('lowered',work/'lowered.ll')]:
                subprocess.run(['clang-18','-shared','-fPIC','-O2',source,'-o',work/(name+'.so')],check=True,capture_output=True)
                library=ctypes.CDLL(str(work/(name+'.so')))
                library.offset_phi.argtypes=[ctypes.c_void_p,ctypes.c_bool]
                library.offset_phi.restype=ctypes.c_uint64
                library.unknown_or.argtypes=[ctypes.c_void_p]
                library.unknown_or.restype=ctypes.c_uint64
                libraries.append(library)
            mask=(1<<64)-1
            for address in (0,1,7,8,15,16,0x123456789abcdef0,mask,mask-8):
                for condition in (False,True):
                    expected=(address+(15 if condition else -17))&mask
                    for library in libraries:self.assertEqual(library.offset_phi(address,condition),expected)
                for library in libraries:self.assertEqual(library.unknown_or(address),address|7)

if __name__=='__main__':unittest.main()
