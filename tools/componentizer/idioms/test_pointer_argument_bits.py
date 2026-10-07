#!/usr/bin/env python3
"""Private compiled-call projection diagnostics; no kernel execution claims."""
import ctypes
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class PointerArgumentBits(unittest.TestCase):
    def test_all_callers_and_nested_masks(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags', '--libs',
                                            'core', 'passes', 'analysis', 'transformutils', '--system-libs'], text=True).split()
            subprocess.run(['clang++-18', '-shared', '-fPIC', HERE/'pointer_argument_bits.cpp',
                            *flags, '-std=c++17', '-O2', '-o', work/'pass.so'], check=True)
            subprocess.run(['opt-18', '-load-pass-plugin='+str(work/'pass.so'),
                            '-passes=ebpfos-pointer-argument-bits,verify', '-S',
                            HERE/'pointer-argument-bits-fixture.ll', '-o', work/'lowered.ll'], check=True)
            text = (work/'lowered.ll').read_text()
            body = text.split('define internal i64 @project(', 1)[1].split('\n}', 1)[0]
            self.assertIn('i64 %address_low_bits', body)
            self.assertNotIn('and i64 %address,', body)
            self.assertIn('and i64 %address_low_bits, 1', body)
            self.assertIn('and i64 %address_low_bits, 7', body)
            for name in ('unknown', 'public', 'escaped', 'full_abi'):
                body = text.split('i64 @'+name+'(', 1)[1].split('\n}', 1)[0]
                self.assertNotIn('address_low_bits', body)
                self.assertIn('and i64 %address, 7', body)
            libraries = []
            for name, source in [('original', HERE/'pointer-argument-bits-fixture.ll'), ('lowered', work/'lowered.ll')]:
                subprocess.run(['clang-18', '-shared', '-fPIC', '-O2', source, '-o', work/(name+'.so')], check=True)
                library = ctypes.CDLL(str(work/(name+'.so')))
                library.entry.argtypes = [ctypes.c_uint64, ctypes.c_uint8]
                library.entry.restype = ctypes.c_uint64
                libraries.append(library)
            # Both libraries have distinct real aligned allocations. Compare
            # results over identical write sequences, including the second call.
            for seed in range(1024):
                index, value = seed&63, (seed*37+11)&255
                self.assertEqual(libraries[0].entry(index, value), libraries[1].entry(index, value))


if __name__ == '__main__':
    unittest.main()
