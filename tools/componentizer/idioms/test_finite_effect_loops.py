#!/usr/bin/env python3
"""Host diagnostics: exact effects/order, conditional entry and unknown bounds."""
import ctypes
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class FiniteEffects(unittest.TestCase):
    def test_effects_and_exclusions(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags',
                '--libs', 'core', 'passes', 'analysis', 'transformutils', '--system-libs'], text=True).split()
            subprocess.run(['clang++-18', '-shared', '-fPIC', HERE/'constant_loop_counts.cpp',
                *flags, '-std=c++17', '-O2', '-o', work/'pass.so'], check=True)
            subprocess.run(['clang-18', '-O2', '-emit-llvm', '-c',
                HERE/'finite-effect-loops-fixture.c', '-o', work/'original.bc'], check=True)
            transformed = subprocess.run(['opt-18', '-load-pass-plugin='+str(work/'pass.so'),
                '-passes=function(ebpfos-finite-effect-loops),verify', work/'original.bc',
                '-o', work/'lowered.bc'], check=True, capture_output=True, text=True)
            self.assertIn('finite_effect_loop finite_effects trips=5', transformed.stderr)
            self.assertIn('finite_effect_loop atomic trips=5', transformed.stderr)
            for name in ('unknown', 'early', 'large'):
                self.assertNotIn('finite_effect_loop '+name, transformed.stderr)
            # Late zero-count lowering has already chosen a verifier-visible
            # bitmap scan. Do not run another optimizer on an unrelated body.
            (work/'untouched.ll').write_text('''define i64 @scan(i64 %x) {
entry:
  %part = and i64 %x, 15
  %empty = icmp eq i64 %part, 0
  %shifted = lshr i64 %x, 4
  %word = select i1 %empty, i64 %shifted, i64 %x
  %base = select i1 %empty, i64 4, i64 0
  %low = and i64 %word, 1
  %n = add i64 %base, %low
  %identity = add i64 %n, 0
  ret i64 %identity
}
''')
            subprocess.run(['opt-18', '-load-pass-plugin='+str(work/'pass.so'),
                '-passes=function(ebpfos-finite-effect-loops),verify', work/'untouched.ll',
                '-o', work/'untouched.bc'], check=True)
            subprocess.run(['llvm-diff-18', work/'untouched.ll', work/'untouched.bc'], check=True)
            # An unselected loop can still need pointer LCSSA. Adding
            # those PHIs without unrolling it broke the RCU writer's closed
            # field/read proof. Preserve such bodies exactly, not just scans
            # without a loop.
            (work/'pointer-loop.ll').write_text('''define ptr @pointer_loop(ptr %p, i64 %n) {
entry:
  br label %loop
loop:
  %i = phi i64 [0, %entry], [%next, %loop]
  %slot = getelementptr ptr, ptr %p, i64 %i
  %value = load ptr, ptr %slot
  %next = add i64 %i, 1
  %again = icmp ult i64 %next, %n
  br i1 %again, label %loop, label %exit
exit:
  ret ptr %value
}
''')
            subprocess.run(['opt-18', '-load-pass-plugin='+str(work/'pass.so'),
                '-passes=function(ebpfos-finite-effect-loops),verify', work/'pointer-loop.ll',
                '-o', work/'pointer-loop.bc'], check=True)
            subprocess.run(['llvm-diff-18', work/'pointer-loop.ll', work/'pointer-loop.bc'], check=True)
            libraries = []
            for name in ('original', 'lowered'):
                subprocess.run(['clang-18', '-shared', '-fPIC', '-O0', work/(name+'.bc'),
                    '-o', work/(name+'.so')], check=True)
                library = ctypes.CDLL(str(work/(name+'.so')))
                library.finite_effects.argtypes = [ctypes.c_void_p, ctypes.c_uint64, ctypes.c_uint]
                library.unknown.argtypes = [ctypes.c_void_p, ctypes.c_uint]
                library.early.argtypes = library.large.argtypes = library.atomic.argtypes = [ctypes.c_void_p]
                library.atomic.restype = library.read_event.restype = ctypes.c_uint64
                libraries.append(library)
            for case in range(256):
                buffers = [(ctypes.c_uint64*40)(*[case+i for i in range(40)]) for _ in libraries]
                for library, buffer in zip(libraries, buffers):
                    library.reset_events()
                    library.finite_effects(ctypes.byref(buffer, 8), case, case % 2)
                self.assertEqual(*map(bytes, buffers))
                for library in libraries:
                    self.assertEqual(library.event_count(), 5 if case % 2 else 0)
                    for i in range(library.event_count()):
                        self.assertEqual(library.read_event(i), (i << 32) | (case+i))
                for function in ('unknown', 'early', 'large', 'atomic'):
                    if function == 'early':
                        for buffer in buffers: buffer[1+case % 6] = 0
                    values = []
                    for library, buffer in zip(libraries, buffers):
                        args = [ctypes.byref(buffer, 8)]
                        if function == 'unknown': args.append(case % 34)
                        values.append(getattr(library, function)(*args))
                    if function == 'atomic': self.assertEqual(*values)
                    self.assertEqual(*map(bytes, buffers))


if __name__ == '__main__': unittest.main()
