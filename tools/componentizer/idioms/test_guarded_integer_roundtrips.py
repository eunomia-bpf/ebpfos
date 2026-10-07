#!/usr/bin/env python3
"""LLVM diagnostics for source-guarded narrowing; KVM evidence is separate."""
import ctypes
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class GuardedIntegerRoundtrips(unittest.TestCase):
    def test_wrapped_tail_and_guard_boundaries(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags', '--libs',
                                            'core', 'passes', 'analysis', '--system-libs'], text=True).split()
            subprocess.run(['clang++-18', '-shared', '-fPIC', HERE/'guarded_integer_roundtrips.cpp',
                            *flags, '-std=c++17', '-O2', '-o', work/'pass.so'], check=True)
            subprocess.run(['opt-18', '-load-pass-plugin='+str(work/'pass.so'),
                            '-passes=function(ebpfos-guarded-integer-roundtrips),verify', '-S',
                            HERE/'guarded-integer-roundtrips-fixture.ll', '-o', work/'lowered.ll'], check=True)
            text = (work/'lowered.ll').read_text()
            tail = text.split('@tail(', 1)[1].split('\n}', 1)[0]
            self.assertIn('ret i64 %count', tail)
            guarded = text.split('@guarded(', 1)[1].split('\n}', 1)[0]
            self.assertNotIn('zext', guarded)
            restored = text.split('@restored_narrow(', 1)[1].split('\n}', 1)[0]
            self.assertNotIn('%restore =', restored)
            self.assertIn('trunc i64 %value to i32', restored)
            for name in ('unknown', 'different_addends', 'frozen'):
                self.assertIn('zext', text.split('@'+name+'(', 1)[1].split('\n}', 1)[0])
            libraries = []
            for name, source in [('original', HERE/'guarded-integer-roundtrips-fixture.ll'), ('lowered', work/'lowered.ll')]:
                subprocess.run(['clang-18', '-shared', '-fPIC', '-O2', source, '-o', work/(name+'.so')], check=True)
                library = ctypes.CDLL(str(work/(name+'.so')))
                for symbol in ('tail', 'guarded', 'unknown', 'different_addends', 'frozen', 'restored_narrow'):
                    function = getattr(library, symbol)
                    function.argtypes = [ctypes.c_uint64]
                    function.restype = ctypes.c_uint64
                library.restored_narrow.restype = ctypes.c_uint32
                libraries.append(library)
            for length in range(1024):
                for library in libraries:
                    self.assertEqual(library.tail(length), length%32)
            for value in (0, 1, 31, 32, (1<<32)-1, 1<<32, (1<<32)+1, (1<<64)-1):
                for name in ('guarded', 'unknown', 'different_addends', 'frozen', 'restored_narrow'):
                    self.assertEqual(getattr(libraries[0], name)(value), getattr(libraries[1], name)(value))


if __name__ == '__main__':
    unittest.main()
