#!/usr/bin/env python3
"""Host LLVM diagnostics for integral register-state pointer recovery."""
import ctypes
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class PointerRegisterState(unittest.TestCase):
    def test_dynamic_recurrences_and_exclusions(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags', '--libs',
                                            'core', 'passes', '--system-libs'], text=True).split()
            subprocess.run(['clang++-18', '-shared', '-fPIC', HERE/'pointer_register_state.cpp',
                            *flags, '-std=c++17', '-O2', '-o', work/'pass.so'], check=True)
            subprocess.run(['opt-18', '-load-pass-plugin='+str(work/'pass.so'),
                            '-passes=function(ebpfos-pointer-register-state,dce),verify', '-S',
                            HERE/'pointer-register-state-fixture.ll', '-o', work/'lowered.ll'], check=True)
            text = (work/'lowered.ll').read_text()
            walk = text.split('@walk(', 1)[1].split('\n}', 1)[0]
            self.assertIn('phi ptr', walk)
            self.assertIn('getelementptr i8', walk)
            self.assertNotIn('inttoptr', walk)
            global_walk = text.split('@global_walk(', 1)[1].split('\n}', 1)[0]
            self.assertIn('phi ptr', global_walk)
            self.assertNotIn('inttoptr', global_walk)
            for name in ('mixed', 'two_addresses', 'address_projection', 'narrow', 'nonintegral', 'short_index'):
                body = text.split('@'+name+'(', 1)[1].split('\n}', 1)[0]
                self.assertIn('inttoptr', body)
                self.assertNotIn('getelementptr', body)
            libraries = []
            for name, source in [('original', HERE/'pointer-register-state-fixture.ll'), ('lowered', work/'lowered.ll')]:
                subprocess.run(['clang-18', '-shared', '-fPIC', '-O2', source, '-o', work/(name+'.so')], check=True)
                library = ctypes.CDLL(str(work/(name+'.so')))
                library.walk.argtypes = [ctypes.c_void_p, ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint64]
                library.walk.restype = ctypes.c_uint64
                library.global_walk.argtypes = [ctypes.c_uint64]*3
                library.global_walk.restype = ctypes.c_uint64
                library.choose.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_bool, ctypes.c_uint64]
                library.choose.restype = ctypes.c_uint64
                libraries.append(library)
            data = (ctypes.c_ubyte*512)(*((i*37+11)&255 for i in range(512)))
            for library in libraries:
                global_bytes = (ctypes.c_ubyte*512).in_dll(library, 'global_bytes')
                global_bytes[:] = data[:]
            mask = (1 << 64)-1
            for count in range(33):
                for step in (-3, -1, 0, 1, 3):
                    start = 128
                    expected = sum(data[start+i*step] for i in range(count))
                    for library in libraries:
                        self.assertEqual(library.walk(data, start, step&mask, count), expected)
                        self.assertEqual(library.global_walk(start, step&mask, count), expected)
            for a in (0, 1, 0x123456789abcdef0, mask):
                for b in (7, 0xfedcba9876543210):
                    for offset in (0, 1, 17, mask):
                        for condition in (False, True):
                            for library in libraries:
                                self.assertEqual(library.choose(a, b, condition, offset),
                                                 ((a if condition else b)-offset)&mask)


if __name__ == '__main__':
    unittest.main()
