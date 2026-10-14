#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Host controls for typed allocation identity; no guest or source fixture."""
import argparse
from pathlib import Path
import shlex
import subprocess


def run(*args):
    subprocess.run(list(map(str, args)), check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True)
    args = parser.parse_args()
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    root = Path(__file__).resolve().parents[3]
    source = Path(__file__).with_suffix('.cpp')
    flags = shlex.split(subprocess.check_output(
        ['llvm-config-18', '--cxxflags', '--ldflags', '--libs', '--system-libs'], text=True))
    binary = work / 'global-identities'
    run('clang++-18', *flags, '-std=c++17', '-I'+str(root/'kernel/tools/lib'),
        '-I'+str(root/'kernel/tools/include'), source, '-l:libbpf.so.1', '-lelf', '-lz',
        '-o', binary)
    cases = ['static_eq', 'static_ne', 'static_wrong_debug', 'static_duplicate_symbol',
             'static_wrong_size', 'static_global_symbol', 'static_nonalloc',
             'static_tls', 'static_executable', 'static_undefined']
    for name in cases:
        section = '.section .rodata,"a",@progbits'
        if name == 'static_nonalloc':
            section = '.section .private_data,"",@progbits'
        elif name == 'static_tls':
            section = '.section .tdata,"awT",@progbits'
        elif name == 'static_executable':
            section = '.text'
        binding = '.globl' if name == 'static_global_symbol' else '.local'
        size = 8 if name == 'static_wrong_size' else 16
        text = (f'{section}\n{binding} operations\n.type operations,@object\n'
                f'operations: .zero {size}\n.size operations,{size}\n')
        if name == 'static_undefined':
            text = '.data\n.quad operations\n'
        assembly = work / (name+'.s')
        assembly.write_text(text)
        obj = work / (name+'.o')
        run('llvm-mc-18', '-triple=x86_64-linux-gnu', '-filetype=obj', assembly, '-o', obj)
        objects = [obj]
        if name == 'static_duplicate_symbol':
            other = work / (name+'-other.o')
            run('llvm-mc-18', '-triple=x86_64-linux-gnu', '-filetype=obj', assembly, '-o', other)
            objects.append(other)
        run('ld.lld-18', '-shared', *objects, '-o', work/(name+'.elf'))
    run(binary, work, work)


if __name__ == '__main__':
    main()
