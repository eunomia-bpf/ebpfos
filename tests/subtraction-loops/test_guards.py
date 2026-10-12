#!/usr/bin/env python3
"""LLVM host checks for subtraction underflow, effects, and zero-divisor loops."""
import argparse
import ctypes
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        source, fixed = work/'source.bc', work/'fixed.bc'
        subprocess.run(['llvm-as-18', HERE/'guards.ll', '-o', source], check=True)
        result = subprocess.run(['opt-18', '-load-pass-plugin='+str(args.plugin.resolve()),
            '-passes=function(ebpfos-subtraction-loops),verify', source, '-o', fixed],
            capture_output=True, text=True, check=True)
        assert result.stderr == ('SUBTRACTION_LOOPS guarded_nonzero loops=1\n'
                                 'SUBTRACTION_LOOPS zero_may_spin loops=1\n')
        text = subprocess.check_output(['llvm-dis-18', fixed, '-o', '-'], text=True)
        zero = text.split('@zero_may_spin(', 1)[1].split('\n}', 1)[0]
        assert 'subtraction.zero' in zero and 'subtraction.positive' in zero
        for name in ('underflow', 'volatile_effect', 'previous_value'):
            before, after = work/'before.bc', work/'after.bc'
            for input_file, output_file in ((source, before), (fixed, after)):
                subprocess.run(['llvm-extract-18', '--func='+name, input_file,
                                '-o', output_file], check=True)
            subprocess.run(['llvm-diff-18', before, after], check=True)
        libraries = []
        for name, input_file in (('original', source), ('fixed', fixed)):
            library = work/(name+'.so')
            subprocess.run(['clang-18', '-O1', '-shared', '-fPIC', input_file,
                            '-o', library], check=True)
            function = ctypes.CDLL(str(library)).guarded_nonzero
            function.argtypes = (ctypes.c_uint32, ctypes.c_uint32)
            function.restype = ctypes.c_uint32
            libraries.append(function)
        for value in range(4096):
            initial = (0xffffffff - value * 97) & 0xffffffff
            assert libraries[0](value, initial) == libraries[1](value, initial)
    print('Three excluded loops unchanged; zero-divisor path retained; 4096 defined arithmetic outputs match.')


if __name__ == '__main__':
    main()
