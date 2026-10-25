#!/usr/bin/env python3
"""Repeated private ABI calls reuse stack storage and preserve native values."""
import argparse
from pathlib import Path
import subprocess
import tempfile


def run(*args):
    result = subprocess.run(list(map(str, args)), capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    return result.stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plugin', type=Path, required=True)
    parser.add_argument('--baseline-plugin', type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='abi-frame-lifetime-') as directory:
        out = Path(directory)
        for mode in ('arguments', 'results'):
            if mode == 'arguments':
                callee = '''__attribute__((noinline)) unsigned long callee(
                    unsigned long x, unsigned long a, unsigned long b,
                    unsigned long c, unsigned long d, unsigned long e) {
                    return ((x ^ a) + b) ^ ((c + d) * e);
                }'''
                calls = ''.join(f'x = callee(x, {i+1}, {i+2}, {i+3}, {i+4}, {i+5});\n'
                                for i in range(32))
            else:
                callee = '''struct result { unsigned long a, b; };
                    __attribute__((noinline)) struct result callee(unsigned long x) {
                    return (struct result){x + 1, x ^ 2};
                }'''
                calls = ''.join(f'{{ struct result r = callee(x + {i}); '
                                'x = r.a ^ r.b; }\n' for i in range(64))
            source = out / (mode + '.c')
            source.write_text(callee + '\nunsigned long entry(unsigned long x) {\n' +
                              calls + 'return x;\n}\n')
            run('clang', '-O1', '-emit-llvm', '-c', source, '-o', out / 'source.bc')
            run('clang', '-O1', '-Dentry=native_entry', '-Dcallee=native_callee',
                '-c', source, '-o', out / 'native.o')
            for label, plugin in (('baseline', args.baseline_plugin), ('new', args.plugin)):
                run('opt', '-load-pass-plugin=' + str(plugin.resolve()),
                    '-passes=ebpfos-pack-defined-return,ebpfos-pack-defined-abi,verify',
                    out / 'source.bc', '-o', out / (label + '.bc'))
                codegen = subprocess.run(['llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                    str(out / (label + '.bc')), '-o', str(out / (label + '.bpf.o'))],
                    capture_output=True, text=True)
                if label == 'baseline':
                    assert codegen.returncode and 'BPF stack limit is exceeded' in codegen.stderr, codegen.stderr
                else:
                    assert codegen.returncode == 0, codegen.stderr
                    run('clang', '-O1', '-c', out / 'new.bc', '-o', out / 'new.o')
            harness = out / 'main.c'
            harness.write_text('''#include <stdio.h>
                unsigned long entry(unsigned long), native_entry(unsigned long);
                int main(void) {
                  unsigned long x = 0x49b6e375c12d80afUL;
                  for (unsigned i = 0; i < 100000; ++i) {
                    x ^= x << 13; x ^= x >> 7; x ^= x << 17;
                    if (entry(x) != native_entry(x)) return 1;
                  }
                  puts("100000 native differential inputs");
                }''')
            run('clang', harness, out / 'new.o', out / 'native.o', '-o', out / 'check')
            print(mode + ': ' + run(out / 'check').strip() + '; stack rejection cleared')


if __name__ == '__main__':
    main()
