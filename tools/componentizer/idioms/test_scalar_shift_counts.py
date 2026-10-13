#!/usr/bin/env python3
"""Pure count extraction: real ABI, source effects, and arbitrary scalar inputs."""
import ctypes
import json
from pathlib import Path
import random
import subprocess
import tempfile
import unittest

HERE = Path(__file__).resolve().parent


class ScalarShiftCounts(unittest.TestCase):
    def test_source_values_and_effects_survive_extraction(self):
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            flags = subprocess.check_output([
                'llvm-config-18', '--cxxflags', '--ldflags', '--libs',
                'core', 'analysis', 'passes', 'transformutils', '--system-libs'], text=True).split()
            subprocess.run(['clang++-18', '-shared', '-fPIC',
                            HERE/'constant_loop_counts.cpp', *flags, '-std=c++17',
                            '-O2', '-o', work/'pass.so'], check=True, capture_output=True)
            source = '#include <stdint.h>\nvolatile uint64_t observed;\n'
            for name, bits in [('wide', 64), ('narrow', 32), ('two_roots', 64), ('loaded', 64)]:
                typ = 'uint%d_t' % bits
                args = typ+' word'+(', '+typ+' other' if name == 'two_roots' else '')
                value = 'word ^ other' if name == 'two_roots' else 'observed' if name == 'loaded' else 'word'
                source += typ+' '+name+'('+args+') { '+typ+' x='+value+', count=0;\n'
                step = bits//2
                while step:
                    source += '{ %s old=x; int high=old >= ((%s)1 << %d); ' % (typ, typ, step)
                    source += 'x=high ? old >> %d : old; count |= high ? %d : 0; }\n' % (step, step)
                    step //= 2
                source += 'return word >> count; }\n'
            source += 'extern uint64_t unknown(uint64_t);\n'
            source += 'uint64_t opaque(uint64_t word) { return word >> unknown(word); }\n'
            source += 'uint64_t unknown(uint64_t word) { return word & 63; }\n'
            (work/'input.c').write_text(source)
            subprocess.run(['clang-18', '-g', '-O2', '-fPIC',
                            '-emit-llvm', '-c', work/'input.c', '-o', work/'original.bc'],
                           check=True, capture_output=True)
            for arm, passname, label in [('lowered', 'ebpfos-scalar-shift-counts', 'scalar_shift_count'),
                                         ('general', 'ebpfos-scalar-computations', 'scalar_computation')]:
                result = subprocess.run(['opt-18', '-load-pass-plugin='+str(work/'pass.so'),
                                         '-passes='+passname+',verify',
                                         work/'original.bc', '-o', work/(arm+'.bc')],
                                        check=True, capture_output=True, text=True)
                for name in ['wide', 'narrow', 'loaded']:
                    self.assertIn(label+' '+name+' ', result.stderr)
                self.assertNotIn(label+' two_roots ', result.stderr)
                self.assertNotIn(label+' opaque ', result.stderr)
                ir = subprocess.check_output(['llvm-dis-18', work/(arm+'.bc'), '-o', '-'], text=True)
                for body in ir.split('define ')[1:]:
                    if body.split('{', 1)[0].find('@__ebpfos_'+label+'.') < 0:
                        continue
                    definition = body.split('\n}', 1)[0]
                    self.assertNotIn(' load ', definition)
                    self.assertNotIn(' store ', definition)
                    self.assertNotIn('@unknown', definition)
            # Generated callback instructions can have no source location even
            # though their function has BTF debug information. The new call
            # must still receive a valid location in that function's scope.
            import re
            ir = subprocess.check_output(['llvm-dis-18', work/'original.bc', '-o', '-'], text=True)
            (work/'no-locations.ll').write_text(re.sub(r', !dbg !\d+', '', ir))
            subprocess.run(['opt-18', '-load-pass-plugin='+str(work/'pass.so'),
                            '-passes=ebpfos-scalar-computations,verify',
                            work/'no-locations.ll', '-o', work/'no-locations.bc'],
                           check=True, capture_output=True)
            libraries = []
            for arm in ['original', 'lowered', 'general', 'no-locations']:
                subprocess.run(['clang-18', '-shared', '-fPIC', '-O2', work/(arm+'.bc'),
                                '-o', work/(arm+'.so')], check=True, capture_output=True)
                lib = ctypes.CDLL(str(work/(arm+'.so')))
                for name in ['wide', 'loaded', 'opaque']:
                    getattr(lib, name).argtypes = [ctypes.c_uint64]
                    getattr(lib, name).restype = ctypes.c_uint64
                lib.two_roots.argtypes = [ctypes.c_uint64, ctypes.c_uint64]
                lib.two_roots.restype = ctypes.c_uint64
                lib.narrow.argtypes = [ctypes.c_uint32]
                lib.narrow.restype = ctypes.c_uint32
                libraries.append(lib)
            rng = random.Random(0x534c494345)
            inputs = [0, 1, (1<<64)-1] + [((1<<bit)+offset)&((1<<64)-1)
                      for bit in range(64) for offset in [-1, 0, 1]]
            inputs += [rng.getrandbits(64) for _ in range(1024)]
            for value in inputs:
                other = rng.getrandbits(64)
                for lib in libraries:
                    ctypes.c_uint64.in_dll(lib, 'observed').value = other
                for name in ['wide', 'narrow', 'loaded', 'opaque']:
                    expected = getattr(libraries[0], name)(value)
                    for lib in libraries[1:]:
                        self.assertEqual(expected, getattr(lib, name)(value))
                expected = libraries[0].two_roots(value, other)
                for lib in libraries[1:]:
                    self.assertEqual(expected, lib.two_roots(value, other))
                for lib in libraries:
                    self.assertEqual(ctypes.c_uint64.in_dll(lib, 'observed').value, other)
            print(json.dumps({'cases':len(inputs), 'functions':5,
                              'comparisons':len(inputs)*5*3, 'outlined_per_mode':3}))


if __name__ == '__main__':
    unittest.main()
