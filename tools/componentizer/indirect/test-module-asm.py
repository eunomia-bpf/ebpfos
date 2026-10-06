#!/usr/bin/env python3
"""Host diagnostic for LLVM MC module-assembly return effects (no KVM claim)."""
import argparse
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--work', type=Path, required=True)
    args = parser.parse_args()
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    flags = subprocess.check_output(['llvm-config', '--cxxflags', '--ldflags', '--libs',
        'core', 'passes', 'mc', 'mcparser', 'mcdisassembler', 'object', 'irreader',
        'bitwriter', '--system-libs'], text=True).split()
    subprocess.run(['clang++', '-O2', '-shared', '-fPIC', HERE / 'module_asm.cpp',
                    '-o', work / 'module_asm.so', *flags, '-Wl,-z,defs'], check=True)
    subprocess.run(['clang++', '-O2', HERE / 'test-module-asm.cpp',
                    '-o', work / 'check', *flags], check=True)
    subprocess.run(['opt', '-load-pass-plugin=' + str(work / 'module_asm.so'),
                    '-passes=ebpfos-module-asm-return,verify',
                    HERE / 'fixtures/module_asm.ll', '-o', work / 'fixture.bc'], check=True)
    subprocess.run([work / 'check', work / 'fixture.bc', work / 'execute.bc'], check=True)
    subprocess.run(['clang', work / 'execute.bc', '-o', work / 'execute'], check=True)
    subprocess.run([work / 'execute'], check=True)
    subprocess.run(['sh', HERE / 'build.sh', work / 'indirect.so'], check=True)
    subprocess.run(['clang', '-target', 'x86_64-linux-gnu', '-O2', '-g', '-emit-llvm', '-c',
                    HERE / 'fixtures/module_asm.c', '-o', work / 'debug-source.bc'], check=True)
    subprocess.run(['opt', '-load-pass-plugin=' + str(work / 'indirect.so'),
                    '-load-pass-plugin=' + str(work / 'module_asm.so'),
                    '-passes=ebpfos-indirect-candidates,ebpfos-module-asm-return,verify',
                    work / 'debug-source.bc', '-o', work / 'debug-whole.bc'], check=True)
    subprocess.run([work / 'check', '--debug-fixture', work / 'debug-whole.bc',
                    work / 'debug-execute.bc'], check=True)
    subprocess.run(['llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                    work / 'debug-execute.bc', '-o', work / 'return.o'], check=True)
    print('LLVM AST exclusions and native return execution passed (host diagnostic)')


if __name__ == '__main__':
    main()
