#!/usr/bin/env python3
"""LLVM diagnostics for guard normalization; stock KVM runs are separate."""
import ctypes
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class ScaledNonzeroGuards(unittest.TestCase):
    def test_countdown_effects_and_proof_exclusions(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags', '--libs',
                                            'core', 'passes', 'analysis', '--system-libs'], text=True).split()
            subprocess.run(['clang++-18', '-shared', '-fPIC', HERE/'scaled_nonzero_guards.cpp',
                            *flags, '-std=c++17', '-O2', '-o', work/'pass.so'], check=True)
            subprocess.run(['opt-18', '-load-pass-plugin='+str(work/'pass.so'),
                            '-passes=function(ebpfos-scaled-nonzero-guards),verify', '-S',
                            HERE/'scaled-nonzero-guards-fixture.ll', '-o', work/'lowered.ll'], check=True)
            text = (work/'lowered.ll').read_text()
            guarded = text.split('@guarded(', 1)[1].split('\n}', 1)[0]
            self.assertIn('icmp eq i32 %guarded.quotient, 0', guarded)
            self.assertNotIn('%words = lshr', guarded)
            for name in ('unknown_low_bits', 'before_guard'):
                self.assertNotIn('guarded.quotient', text.split('@'+name+'(', 1)[1].split('\n}', 1)[0])
            libraries = []
            for name, source in [('original', HERE/'scaled-nonzero-guards-fixture.ll'), ('lowered', work/'lowered.ll')]:
                subprocess.run(['clang-18', '-shared', '-fPIC', '-O2', source, '-o', work/(name+'.so')], check=True)
                library = ctypes.CDLL(str(work/(name+'.so')))
                library.guarded.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
                library.guarded.restype = ctypes.c_uint32
                libraries.append(library)
            for seed in range(1024):
                input_value = (seed*0x01020305)&0xffffffff
                count = (input_value&56)>>3
                expected = bytes(range(count, 0, -1))+bytes([0xa5])*(32-count)
                for library in libraries:
                    buffer = (ctypes.c_ubyte*32)(*([0xa5]*32))
                    self.assertEqual(library.guarded(buffer, input_value), count)
                    self.assertEqual(bytes(buffer), expected)


if __name__ == '__main__':
    unittest.main()
