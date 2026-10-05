#!/usr/bin/env python3
"""Actual C++ typed/published producers, fixed body and reused direct-slot KVM."""
from pathlib import Path
import importlib.util
import os
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
spec = importlib.util.spec_from_file_location('slot', HERE / 'run-direct-slot.py')
slot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(slot)
run = slot.run


def main():
    build, out = (Path(arg).resolve() for arg in sys.argv[1:3])
    work = ROOT / '.build/p-published-slot'
    stage = work / 'root'
    for name in ('bin', 'dev', 'proc', 'sys'):
        (stage / name).mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    flags = subprocess.check_output(['llvm-config', '--cxxflags', '--ldflags', '--libs',
                                     'core', 'irreader', 'bitwriter', 'passes', 'analysis'], text=True).split()
    run('clang++', HERE / 'published-raw-fixture.cpp', *flags, '-o', work / 'raw-fixture')
    run('clang++', '-fPIC', '-shared', ROOT / 'tools/componentizer/plan/loop_steps.cpp',
        '-o', work / 'loops.so', *flags, '-Wl,-z,defs')
    for args, filename in [(['-emit-llvm'], 'source.bc'), ([], 'source.o')]:
        run('clang', '-O1', '-g', '-c', *args, HERE / 'published-fixture.c', '-o', work / filename)
    run('pahole', '-J', work / 'source.o')
    plugins = ROOT / '.build/p-unified-export/compiler'
    env = dict(os.environ, EBPFOS_ROUTE_BTF=str(work / 'source.o'),
               EBPFOS_ROUTE_SYMBOL='retry', EBPFOS_ROUTE_NATIVE_ABI=str(work / 'source.bc'))
    env.pop('P_LOOP_ROOT', None)
    env.pop('EBPFOS_ROUTE_COHORT', None)
    source = work / 'source.bc'
    for plugin, passes, filename in [('route_entry', 'ebpfos-route-entry', 'entry.bc'),
                                     ('route_publish', 'ebpfos-route-publish-entry', 'published.bc'),
                                     (None, 'p-loop-steps', 'stepped.bc')]:
        target = work / filename
        selected = plugins / (plugin + '.so') if plugin else work / 'loops.so'
        run('opt', '-load-pass-plugin=' + str(selected), '-passes=' + passes + ',verify',
            source, '-o', target, env=env)
        source = target
    for source, name in [(work / 'published.bc', 'original'), (work / 'stepped.bc', 'parent')]:
        run(work / 'raw-fixture', source, work / (name + '-raw.bc'))
        run('opt', '-passes=always-inline,internalize,globaldce,verify',
            '-internalize-public-api-list=ebpfos_program,ebpfos_entry_license',
            work / (name + '-raw.bc'), '-o', work / (name + '-final.bc'))
        run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / (name + '-final.bc'),
            '-o', stage / (name + '.o'))
    run('llvm-dis', work / 'stepped.bc', '-o', out / 'stepped.ll')
    for name in ('parent', 'original'):
        with (out / (name + '.disassembly.txt')).open('w') as log:
            run('llvm-objdump', '-dr', stage / (name + '.o'), stdout=log)
    run('cc', '-O2', '-Wall', '-Wextra', '-Werror', '-D__EXPORTED_HEADERS__',
        '-I' + str(ROOT / 'kernel/tools/lib'), '-I' + str(ROOT / 'kernel/include/uapi'),
        HERE / 'published-runner.c', '-o', stage / 'bin/runner',
        '/workspaces/canonical/20261004-f696333e3/libbpf-current-cc0b.a', '-lelf', '-lz', '-lzstd')
    slot.boot_guest(work, out, build, 'P_PUBLISHED_STEP_PASS')


if __name__ == '__main__':
    main()
