#!/usr/bin/env python3
"""Host LLVM diagnostics; assembly execution requires separate KVM runs."""
import ctypes
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class PointerIdentities(unittest.TestCase):
    def test_coupled_cursor_effects_and_origins(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags', '--libs',
                                            'core', 'passes', 'analysis', '--system-libs'], text=True).split()
            subprocess.run(['clang++-18', '-shared', '-fPIC', HERE/'pointer_identities.cpp',
                            *flags, '-std=c++17', '-O2', '-o', work/'pass.so'], check=True)
            subprocess.run(['opt-18', '-load-pass-plugin='+str(work/'pass.so'),
                            '-passes=function(ebpfos-pointer-identities),verify', '-S',
                            HERE/'pointer-identities-fixture.ll', '-o', work/'lowered.ll'], check=True)
            text = (work/'lowered.ll').read_text()
            cursor = text.split('@reverse_cursor(', 1)[1].split('\n}', 1)[0]
            self.assertNotIn('%restore =', cursor)
            self.assertIn('store i8 %byte, ptr %base', cursor)
            for name in ('unknown_offset', 'different_origin', 'nonintegral', 'short_index'):
                self.assertIn('getelementptr', text.split('@'+name+'(', 1)[1].split('\n}', 1)[0])
            libraries = []
            for name, source in [('original', HERE/'pointer-identities-fixture.ll'), ('lowered', work/'lowered.ll')]:
                subprocess.run(['clang-18', '-shared', '-fPIC', '-O2', source, '-o', work/(name+'.so')], check=True)
                library = ctypes.CDLL(str(work/(name+'.so')))
                library.reverse_cursor.argtypes = [ctypes.c_void_p, ctypes.c_uint64, ctypes.c_uint8]
                library.reverse_cursor.restype = ctypes.c_void_p
                libraries.append(library)
            for seed in range(1024):
                count, value = seed%97, (seed*37)&255
                for library in libraries:
                    buffer = (ctypes.c_ubyte*128)(*([0xa5]*128))
                    base = ctypes.addressof(buffer)+8
                    self.assertEqual(library.reverse_cursor(base, count, value), base)
                    expected = bytearray([0xa5]*128)
                    if count: expected[8] = value
                    self.assertEqual(bytes(buffer), expected)


if __name__ == '__main__':
    unittest.main()
