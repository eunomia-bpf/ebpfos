import shutil
from tests.toolchain import build
#!/usr/bin/env python3
"""Host diagnostic for LLVM MC module-assembly return effects (no KVM claim)."""
import argparse
import os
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
    shutil.copy2(build('indirect/module_asm.cpp', plugin=True), work / 'module_asm.so')
    shutil.copy2(build('indirect/test-module-asm.cpp'), work / 'check')
    subprocess.run(['opt', '-load-pass-plugin=' + str(work / 'module_asm.so'),
                    '-passes=ebpfos-module-asm-return,verify',
                    HERE / 'fixtures/module_asm.ll', '-o', work / 'fixture.bc'], check=True)
    subprocess.run([work / 'check', work / 'fixture.bc', work / 'execute.bc'], check=True)
    subprocess.run(['clang', work / 'execute.bc', '-o', work / 'execute'], check=True)
    subprocess.run([work / 'execute'], check=True)
    shutil.copy2(build('static_calls/pass.cpp', plugin=True), work / 'static.so')
    subprocess.run(['clang', '-target', 'x86_64-linux-gnu', '-O2', '-g', '-emit-llvm', '-c',
                    HERE / 'fixtures/module_asm.c', '-o', work / 'debug-source.bc'], check=True)
    subprocess.run(['clang-18', '-g', '-O1', '-c', HERE / 'fixtures/module_asm.c', '-o', work / 'types.o'], check=True)
    subprocess.run(['pahole', '-J', work / 'types.o'], check=True)
    environment = dict(os.environ, EBPFOS_STATIC_CALL_BTF=str(work / 'types.o'), EBPFOS_STATIC_CALL_OUT=str(work / 'calls.json'))
    subprocess.run(['opt', '-load-pass-plugin=' + str(work / 'static.so'),
                    '-load-pass-plugin=' + str(work / 'module_asm.so'),
                    '-passes=ebpfos-static-call-lower,ebpfos-module-asm-return,verify',
                    work / 'debug-source.bc', '-o', work / 'debug-whole.bc'], check=True, env=environment)
    subprocess.run([work / 'check', '--debug-fixture', work / 'debug-whole.bc',
                    work / 'debug-execute.bc'], check=True)
    subprocess.run(['llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                    work / 'debug-execute.bc', '-o', work / 'return.o'], check=True)
    print('LLVM AST exclusions and native return execution passed (host diagnostic)')
