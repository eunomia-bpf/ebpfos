#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-only
"""Compiler controls for source initializer evidence and emitted data."""
import argparse
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    root = Path(__file__).resolve().parents[3]
    flags = subprocess.check_output([
        'llvm-config-18', '--cxxflags', '--ldflags', '--libs', '--system-libs'
    ], text=True).split()
    executable = args.out.resolve() / 'initializer-references'
    subprocess.run([
        'clang++-18', '-O0', *flags, '-std=c++17',
        '-I' + str(root / 'kernel/tools/lib'),
        '-I' + str(root / 'kernel/tools/include'),
        str(Path(__file__).with_suffix('.cpp')), '-l:libbpf.so.1', '-lelf', '-lz',
        '-o', str(executable)
    ], check=True)
    subprocess.run([str(executable)], check=True)


if __name__ == '__main__':
    main()
