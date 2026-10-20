#!/usr/bin/env python3
"""Compiler diagnostics; execution claims require the separate KVM pilot."""
import ctypes
import random
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE=Path(__file__).resolve().parent

class ConstantLoops(unittest.TestCase):
    def test_exact_counts_preserve_effects_and_leave_unknown_exits(self):
        with tempfile.TemporaryDirectory() as temp:
            work=Path(temp)
            flags=subprocess.check_output(['llvm-config-18','--cxxflags','--ldflags','--libs','core','passes','analysis','--system-libs'],text=True).split()
            subprocess.run(['clang++-18','-shared','-fPIC',HERE/'constant_loop_counts.cpp',*flags,'-std=c++17','-O2','-I',HERE.parents[2]/'kernel/tools/lib','-I',HERE.parents[2]/'kernel/tools/include','-l:libbpf.so.1','-o',work/'pass.so'],check=True,capture_output=True)
            subprocess.run(['clang-18','-O2','-emit-llvm','-c',HERE/'constant-loop-counts-fixture.c','-o',work/'original.bc'],check=True,capture_output=True)
            result=subprocess.run(['opt-18','-load-pass-plugin='+str(work/'pass.so'),'-passes=function(loop-simplify,ebpfos-constant-loop-counts,instcombine,simplifycfg,dce),verify',work/'original.bc','-o',work/'lowered.bc'],check=True,capture_output=True,text=True)
            self.assertIn('constant_loop_count fixed_pointer_loop backedges=7',result.stderr)
            self.assertIn('constant_loop_count nested_fixed backedges=7',result.stderr)
            self.assertNotIn('constant_loop_count variable_loop',result.stderr)
            self.assertNotIn('constant_loop_count early_exit',result.stderr)
            libraries=[]
            for name in ('original','lowered'):
                subprocess.run(['clang-18','-shared','-fPIC','-O2',work/(name+'.bc'),'-o',work/(name+'.so')],check=True,capture_output=True)
                library=ctypes.CDLL(str(work/(name+'.so')))
                for function in ('fixed_pointer_loop','variable_loop','early_exit','nested_fixed'):
                    getattr(library,function).restype=ctypes.c_uint64
                library.fixed_pointer_loop.argtypes=[ctypes.c_void_p]*2
                library.early_exit.argtypes=[ctypes.c_void_p]
                library.variable_loop.argtypes=library.nested_fixed.argtypes=[ctypes.c_void_p,ctypes.c_uint64]
                libraries.append(library)
            rng=random.Random(0x434f554e54)
            for case in range(256):
                values=[rng.getrandbits(64) for _ in range(128)]
                if case&1:values[(case>>1)&7]=7
                inputs=(ctypes.c_uint64*128)(*values)
                outputs=[(ctypes.c_uint64*8)() for _ in libraries]
                self.assertEqual(*[lib.fixed_pointer_loop(inputs,out) for lib,out in zip(libraries,outputs)])
                self.assertEqual(bytes(outputs[0]),bytes(outputs[1]))
                self.assertEqual(*[lib.early_exit(inputs) for lib in libraries])
                self.assertEqual(*[lib.variable_loop(inputs,case%129) for lib in libraries])
                self.assertEqual(*[lib.nested_fixed(inputs,case%17) for lib in libraries])

if __name__=='__main__':unittest.main()
