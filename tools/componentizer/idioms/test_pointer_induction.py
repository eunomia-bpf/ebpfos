#!/usr/bin/env python3
"""Bounded host compiler diagnostics, not eBPF execution evidence."""
import ctypes
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class PointerInduction(unittest.TestCase):
    def test_cursor_memory_effects(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags', '--libs',
                                            'core', 'passes', 'analysis', '--system-libs'], text=True).split()
            subprocess.run(['clang++-18', '-shared', '-fPIC', HERE/'pointer_induction.cpp',
                            *flags, '-std=c++17', '-O2', '-o', work/'pass.so'], check=True)
            subprocess.run(['opt-18', '-load-pass-plugin='+str(work/'pass.so'),
                            '-passes=function(ebpfos-pointer-induction,instcombine,dce),verify', '-S',
                            HERE/'pointer-induction-fixture.ll', '-o', work/'lowered.ll'], check=True)
            text = (work/'lowered.ll').read_text()
            for name in ('backward', 'forward'):
                body = text.split('@'+name+'(', 1)[1].split('\n}', 1)[0]
                self.assertNotIn('phi ptr', body)
                self.assertIn('getelementptr i8, ptr %base', body)
            for name in ('different_step', 'different_origin', 'nonintegral', 'short_index'):
                self.assertIn('phi ptr', text.split('@'+name+'(', 1)[1].split('\n}', 1)[0])
            libraries = []
            for name, source in [('original', HERE/'pointer-induction-fixture.ll'), ('lowered', work/'lowered.ll')]:
                subprocess.run(['clang-18', '-shared', '-fPIC', '-O2', source, '-o', work/(name+'.so')], check=True)
                library = ctypes.CDLL(str(work/(name+'.so')))
                for function in ('forward', 'backward'):
                    getattr(library, function).argtypes = [ctypes.c_void_p, ctypes.c_uint64, ctypes.c_uint8]
                    getattr(library, function).restype = None
                libraries.append(library)
            for seed in range(1024):
                length, value = seed%97, (seed*37)&255
                for function in ('forward', 'backward'):
                    expected = bytearray([0xa5]*128)
                    positions = range(length) if function == 'forward' else range(length-4, -1, -4)
                    for position in positions: expected[8+position] = value
                    for library in libraries:
                        buffer = (ctypes.c_ubyte*128)(*([0xa5]*128))
                        getattr(library, function)(ctypes.addressof(buffer)+8, length, value)
                        self.assertEqual(bytes(buffer), expected)


if __name__ == '__main__':
    unittest.main()
