#!/usr/bin/env python3
"""LLVM host checks for subtraction underflow, effects, and zero-divisor loops."""
import argparse
import ctypes
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parents[1] / 'subtraction-loops'


def check(plugin):
    plugin = Path(plugin)
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        source, fixed = work/'source.bc', work/'fixed.bc'
        subprocess.run(['llvm-as-18', HERE/'guards.ll', '-o', source], check=True)
        result = subprocess.run(['opt-18', '-load-pass-plugin='+str(plugin.resolve()),
            '-passes=function(ebpfos-subtraction-loops),verify', source, '-o', fixed],
            capture_output=True, text=True, check=True)
        assert result.stderr == ('SUBTRACTION_LOOPS guarded_nonzero loops=1\n'
                                 'SUBTRACTION_LOOPS zero_may_spin loops=1\n'
                                 'SUBTRACTION_LOOPS strict_guarded loops=1\n')
        text = subprocess.check_output(['llvm-dis-18', fixed, '-o', '-'], text=True)
        zero = text.split('@zero_may_spin(', 1)[1].split('\n}', 1)[0]
        assert 'subtraction.zero' in zero and 'subtraction.positive' in zero
        for name in ('underflow', 'volatile_effect', 'previous_value', 'rejoined_guard'):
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
            loaded = ctypes.CDLL(str(library))
            functions = [loaded.guarded_nonzero, loaded.strict_guarded]
            for function in functions:
                function.argtypes = (ctypes.c_uint32, ctypes.c_uint32)
                function.restype = ctypes.c_uint32
            libraries.append(functions)
        for original, fixed in zip(*libraries):
            for value in range(4096):
                initial = (0xffffffff - value * 97) & 0xffffffff
                assert original(value, initial) == fixed(value, initial), value
    print('Four excluded loops unchanged; zero-divisor path retained; 8192 defined arithmetic outputs match.')
