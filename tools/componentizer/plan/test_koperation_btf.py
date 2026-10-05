#!/usr/bin/env python3
"""Check catalog ABI discovery through real libbpf C type metadata."""
from pathlib import Path
import subprocess
import tempfile
import unittest


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


class BtfTest(unittest.TestCase):
    def test_scalar_pointer_result_and_parameter_abis(self):
        with tempfile.TemporaryDirectory(prefix='kop-btf-') as temp:
            out = Path(temp)
            flags = ['-O2', '-Wall', '-Wextra', '-Werror',
                     '-I', str(ROOT/'kernel/tools/lib')]
            for source, target in [('koperation_btf_id.c', 'reader'),
                                   ('test_koperation_btf.c', 'fixture')]:
                result = subprocess.run(['cc', *flags, str(HERE/source),
                                         '-o', str(out/target),
                                         '-l:libbpf.so.1', '-lelf', '-lz'],
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode, 0, result.stderr)
            subprocess.run([str(out/'fixture'), str(out/'test.btf')], check=True)
            cases = [
                ('cpuid', 'u64(u32,u32,u64*)', True),
                ('cpuid', 'u64(u64,u32,u64*)', False),
                ('cpuid', 'u64(u32,u32,u32*)', False),
                ('cpuid', 'u64(u32,u64*,u32)', False),
                ('cpuid', 'u64(u32,u32)', False),
                ('wrong_leaf', 'u64(u32,u32,u64*)', False),
                ('timestamp', 'u64()', True),
                ('timestamp', 'u64-nullary', True),
                ('timestamp', 'u64(u64)', False),
                ('short_return', 'u64()', False),
                ('aux', 'u64(u32*)', True),
                ('aux', 'u64-u32-pointer', True),
                ('aux', 'u64(u8*)', False),
                ('success', 'u64(u8*)', True),
                ('success', 'u64-u8-pointer', True),
                ('success', 'u64(u32*)', False),
                ('irq', 'void(unsigned long*)', True),
                ('irq', 'void-u64-pointer', True),
                ('irq', 'u64(u64*)', False),
                ('address', 'u64(u64)', True),
                ('address', 'u64-scalar', True),
                ('address', 'u64(u64*)', False),
                ('timestamp', 'u64(,)', False),
                ('timestamp', 'u64()extra', False),
                ('timestamp', 'unrecognized', False),
                ('absent', 'u64()', False),
                ('tagged_parts', 'void*(void*,u64,u64*)', True),
                ('tagged_parts', 'u64(void*,u64,u64*)', False),
                ('tagged_parts', 'void*(void*,u32,u64*)', False),
                ('tagged_parts', 'void*(void*,u64,u32*)', False),
                ('tagged_parts', 'void*(void*,u64)', False),
                ('tagged_parts', 'void(void*,u64,u64*)', False),
                ('typed_tagged_parts', 'void*(void*,u64,u64*)', False),
                ('scalar_tagged_result', 'void*(void*,u64,u64*)', False),
            ]
            for name, abi, matches in cases:
                with self.subTest(name=name, abi=abi):
                    result = subprocess.run([str(out/'reader'), str(out/'test.btf'),
                                             name, abi], capture_output=True, text=True)
                    self.assertEqual(result.returncode, 0 if matches else 1, result.stderr)
                    self.assertEqual(bool(result.stdout.strip()), matches)


if __name__ == '__main__':
    unittest.main()
