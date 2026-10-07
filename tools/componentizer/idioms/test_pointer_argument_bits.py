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
                            '-passes=ebpfos-pointer-argument-bits,ebpfos-pointer-argument-bits,verify', '-S',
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
            byte = text.split('define internal i64 @project_bytes(', 1)[1].split('\n}', 1)[0]
            self.assertNotIn('trunc i64 %a ', byte)
            self.assertNotIn('trunc i64 %b ', byte)
            self.assertEqual(byte.split(')')[0].count('i64 '), 3)
            wide = text.split('define internal i32 @too_wide(', 1)[1].split('\n}', 1)[0]
            self.assertNotIn('address_low_bits', wide)
            self.assertIn('trunc i64 %a to i32', wide)
            libraries = []
            for name, source in [('original', HERE/'pointer-argument-bits-fixture.ll'), ('lowered', work/'lowered.ll')]:
                subprocess.run(['clang-18', '-shared', '-fPIC', '-O2', source, '-o', work/(name+'.so')], check=True)
                library = ctypes.CDLL(str(work/(name+'.so')))
                library.entry.argtypes = [ctypes.c_uint64, ctypes.c_uint8]
                library.entry.restype = ctypes.c_uint64
                library.wide_entry.argtypes = [ctypes.c_uint64, ctypes.c_uint64]
                library.wide_entry.restype = ctypes.c_uint64
                libraries.append(library)
            # Both libraries have distinct real aligned allocations. Compare
            # results over identical write sequences, including the second call.
            for seed in range(1024):
                index, value = seed&63, (seed*37+11)&255
                self.assertEqual(libraries[0].entry(index, value), libraries[1].entry(index, value))
                left, right = (seed*37)&255, (seed*17+11)&255
                difference = ((left-right+128)&255)-128
                expected = left+right+difference+77
                for library in libraries:
                    self.assertEqual(library.wide_entry(left, right), expected)

            subprocess.run(['opt-18', '-load-pass-plugin='+str(work/'pass.so'),
                            '-passes=ebpfos-pointer-argument-bits,ebpfos-pointer-argument-bits,function(dce),verify', '-S',
                            HERE/'pointer-argument-chain-fixture.ll', '-o', work/'chain.ll'], check=True)
            text = (work/'chain.ll').read_text()
            for name in ('chain_leaf', 'chain_middle', 'chain_outer'):
                body = text.split('define internal i64 @'+name+'(', 1)[1].split('\n}', 1)[0]
                self.assertIn('address_low_bits', body)
                self.assertEqual(len(body.split(')')[0].split(',')), 5)
                self.assertNotIn('ptrtoint', body)
            for name in ('unknown_leaf', 'unknown_forward', 'limited_leaf', 'limited_forward', 'cycle_a', 'cycle_b'):
                body = text.split('define internal i64 @'+name+'(', 1)[1].split('\n}', 1)[0]
                self.assertNotIn('address_low_bits', body)
            chains = []
            for name, source in [('original', HERE/'pointer-argument-chain-fixture.ll'), ('lowered', work/'chain.ll')]:
                subprocess.run(['clang-18', '-shared', '-fPIC', '-O2', source, '-o', work/(name+'-chain.so')], check=True)
                library = ctypes.CDLL(str(work/(name+'-chain.so')))
                library.chain_entry.argtypes = [ctypes.c_uint64, ctypes.c_uint64, ctypes.c_uint8, ctypes.c_void_p]
                library.chain_entry.restype = ctypes.c_uint64
                library.unknown_entry.argtypes = [ctypes.c_void_p]
                library.unknown_entry.restype = ctypes.c_uint64
                chains.append(library)
            for seed in range(1024):
                left, right, value = (seed*37)&255, (seed*17+11)&255, (seed*19)&255
                if seed&7 == 0: right = left
                buffers = [(ctypes.c_ubyte*288)(*([0xa5]*288)) for _ in chains]
                results = [library.chain_entry(left, right, value, ctypes.byref(buffer, 16))
                           for library, buffer in zip(chains, buffers)]
                difference = ((left-right+128)&255)-128
                expected = left+right+difference+(value^85)+(value^85 if left==right else value)
                second_difference = ((value-right+128)&255)-128
                expected += value+right+second_difference+(value^85)+(value^85 if value==right else value)
                self.assertEqual(results, [expected]*2)
                self.assertEqual(*map(bytes, buffers))
                self.assertEqual(bytes(buffers[0])[:16]+bytes(buffers[0])[272:], bytes([0xa5]*32))
                self.assertEqual(*[library.unknown_entry(ctypes.byref(buffers[0], seed&15)) for library in chains])


if __name__ == '__main__':
    unittest.main()
