#!/usr/bin/env python3
"""Host compiler diagnostics for exact variable loop counts, not KVM evidence."""
import ctypes
import random
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


class ExactLoops(unittest.TestCase):
    def test_variable_count_effects_and_unproved_exits(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            flags = subprocess.check_output(['llvm-config-18', '--cxxflags', '--ldflags', '--libs',
                                            'core', 'passes', 'analysis', 'transformutils', '--system-libs'], text=True).split()
            subprocess.run(['clang++-18', '-shared', '-fPIC', HERE/'constant_loop_counts.cpp',
                            *flags, '-std=c++17', '-O2', '-I', HERE.parents[2]/'kernel/tools/lib',
                            '-I', HERE.parents[2]/'kernel/tools/include',
                            '-l:libbpf.so.1', '-o', work/'pass.so'], check=True)
            subprocess.run(['clang-18', '-O2', '-emit-llvm', '-c', HERE/'exact-loop-counts-fixture.c',
                            '-o', work/'c-original.bc'], check=True)
            subprocess.run(['llvm-link-18',work/'c-original.bc',HERE/'source-pointer-loop-bound-fixture.ll',
                            '-o',work/'original.bc'],check=True)
            result = subprocess.run(['opt-18', '-load-pass-plugin='+str(work/'pass.so'),
                '-passes=function(loop-simplify,ebpfos-exact-loop-counts,instcombine,simplifycfg,dce),verify',
                work/'original.bc', '-o', work/'lowered.bc'], check=True, capture_output=True, text=True)
            self.assertIn('exact_loop_count dynamic_pointer', result.stderr)
            self.assertNotIn('loop_count data_dependent', result.stderr)
            self.assertNotIn('loop_count early_exit', result.stderr)
            self.assertNotIn('source_loop_bound data_dependent', result.stderr)
            self.assertNotIn('source_loop_bound early_exit', result.stderr)
            self.assertIn('source_loop_bound bounded_pointer_scan', result.stderr)
            scalar_result = subprocess.run(['opt-18', '-load-pass-plugin='+str(work/'pass.so'),
                '-passes=function(loop-simplify,ebpfos-exact-loop-counts,instcombine,simplifycfg,dce),verify',
                HERE/'scalar-loop-count-fixture.ll', '-o', work/'scalar-lowered.bc'],
                check=True, capture_output=True, text=True)
            self.assertNotIn('loop_count scalar_loop', scalar_result.stderr)
            self.assertNotIn('source_loop_bound scalar_loop', scalar_result.stderr)
            libraries = []
            for name in ('original', 'lowered'):
                scalar_source = HERE/'scalar-loop-count-fixture.ll' if name=='original' else work/'scalar-lowered.bc'
                subprocess.run(['clang-18', '-shared', '-fPIC', '-O2', work/(name+'.bc'), scalar_source,
                                '-o', work/(name+'.so')], check=True)
                library = ctypes.CDLL(str(work/(name+'.so')))
                library.dynamic_pointer.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32]
                library.early_exit.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
                library.data_dependent.argtypes = [ctypes.c_void_p]
                library.scalar_loop.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32]
                library.bounded_pointer_scan.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
                for function in ('dynamic_pointer', 'data_dependent', 'early_exit', 'scalar_loop', 'bounded_pointer_scan'):
                    getattr(library, function).restype = ctypes.c_uint64
                libraries.append(library)
            rng = random.Random(0x4558414354)
            for case in range(1024):
                data = (ctypes.c_ubyte*256)(*[rng.randrange(1, 256) for _ in range(256)])
                data[(case >> 1) & 127] = 0
                data[(case >> 2) & 127] = 7
                count = case%129
                buffers = [(ctypes.c_ubyte*160)(*([0xa5]*160)) for _ in libraries]
                values = [library.dynamic_pointer(data, ctypes.byref(buffer, 8), count)
                          for library, buffer in zip(libraries, buffers)]
                self.assertEqual(*values)
                self.assertEqual(*map(bytes, buffers))
                self.assertEqual(bytes(buffers[0])[:8]+bytes(buffers[0])[8+count:], bytes([0xa5]*(160-count)))
                # Early NUL/character exits, the complete range, and output
                # canaries must survive adding the source-proved upper bound.
                scan = (ctypes.c_ubyte*514)(*([97]*514))
                position=case%514
                if position<512:scan[position]=0 if case<514 else ord('!')
                outputs=[(ctypes.c_ubyte*528)(*([0xa5]*528))for _ in libraries]
                self.assertEqual(*[library.bounded_pointer_scan(scan,ctypes.byref(output,8))
                                  for library,output in zip(libraries,outputs)])
                self.assertEqual(*map(bytes,outputs))
                written=min(position,512)
                self.assertEqual(bytes(outputs[0])[8:8+written],bytes([97]*written))
                self.assertEqual(bytes(outputs[0])[:8]+bytes(outputs[0])[8+written:],bytes([0xa5]*(528-written)))
                self.assertEqual(*[library.early_exit(data, count) for library in libraries])
                self.assertEqual(*[library.data_dependent(data) for library in libraries])
                buffers = [(ctypes.c_ubyte*160)(*([0xa5]*160)) for _ in libraries]
                values = [library.scalar_loop(data, ctypes.byref(buffer, 8), count)
                          for library, buffer in zip(libraries, buffers)]
                self.assertEqual(values, [sum(data[:count])]*2)
                self.assertEqual(*map(bytes, buffers))
                self.assertEqual(bytes(buffers[0])[8:8+count], bytes(data[:count]))
                self.assertEqual(bytes(buffers[0])[:8]+bytes(buffers[0])[8+count:], bytes([0xa5]*(160-count)))


if __name__ == '__main__':
    unittest.main()
