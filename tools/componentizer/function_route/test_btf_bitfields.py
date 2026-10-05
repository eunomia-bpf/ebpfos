#!/usr/bin/env python3
"""Check real native bitfield ABI through the C++ entry pass (host diagnostic)."""
import ctypes
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[3]
SOURCE = r"""
struct flags { unsigned first:16; unsigned second:1; };
struct flags target(struct flags value) { value.second ^= 1; return value; }
struct wide { unsigned first, second; };
struct wide wide_target(struct wide value) { value.second ^= 1; return value; }
"""


def run(*args, **kwargs):
    return subprocess.run(list(map(str,args)),check=True,capture_output=True,text=True,**kwargs)


class BTFBitfieldTest(unittest.TestCase):
    def test_native_bitfield_and_integer_records_use_real_frontend_abi(self):
        plugins = Path(os.environ.get('ROUTE_PLUGIN_DIR',ROOT/'.build/i-indirect'))
        with tempfile.TemporaryDirectory(prefix='route-bitfield-') as directory:
            work=Path(directory)
            (work/'source.c').write_text(SOURCE)
            run('clang','-O2','-g','-fPIC','-emit-llvm','-c',work/'source.c','-o',work/'source.bc')
            run('clang','-O2','-g','-c',work/'source.c','-o',work/'source.o')
            run('pahole','-J',work/'source.o')
            (work/'names').write_text('target\nwide_target\n')
            env={**os.environ,'EBPFOS_ROUTE_BTF':str(work/'source.o'),
                 'EBPFOS_ROUTE_COHORT':str(work/'names'),
                 'EBPFOS_ROUTE_NATIVE_DECLARATIONS':str(work/'native.c')}
            run('opt','-load-pass-plugin='+str(plugins/'route_native_abi.so'),
                '-passes=ebpfos-route-native-abi','-disable-output',work/'source.bc',env=env)
            run('clang','-O2','-g','-emit-llvm','-c',work/'native.c','-o',work/'native.bc')
            env['EBPFOS_ROUTE_NATIVE_ABI']=str(work/'native.bc')
            for name,word in [('target',ctypes.c_uint32),('wide_target',ctypes.c_uint64)]:
                single={**env,'EBPFOS_ROUTE_SYMBOL':name}
                single.pop('EBPFOS_ROUTE_COHORT')
                run('opt','-load-pass-plugin='+str(plugins/'route_entry.so'),
                    '-passes=ebpfos-route-entry,ebpfos-route-validate-entry,verify',
                    work/'source.bc','-o',work/(name+'.bc'),env=single)
                run('clang','-shared','-fPIC',work/(name+'.bc'),'-o',work/(name+'.so'))
                lib=ctypes.CDLL(str(work/(name+'.so')))
                entry,oracle=lib.ebpfos_function_entry,getattr(lib,name)
                entry.argtypes=oracle.argtypes=[word]
                entry.restype=oracle.restype=word
                for value in (0,1,65535,65536,65537,131071):
                    self.assertEqual(entry(value),oracle(value))


if __name__ == '__main__':
    unittest.main()
