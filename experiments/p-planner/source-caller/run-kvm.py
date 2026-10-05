#!/usr/bin/env python3
"""Compile the native entry in Kbuild and execute its verified stepped body."""
import importlib.util
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
spec = importlib.util.spec_from_file_location('step_guest', HERE.parent / 'loop-steps/run-direct-slot.py')
guest = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guest)


def run(*args, **kwargs):
    return subprocess.run(list(map(str, args)), check=True, **kwargs)


def main():
    build, out = (Path(arg).resolve() for arg in sys.argv[1:3])
    large = len(sys.argv) > 3 and sys.argv[3] == 'large-iterators'
    work = ROOT / '.build/p-source-caller'
    plugins = work / 'compiler'
    stage = work / 'root'
    for directory in ('bin', 'dev', 'proc', 'sys', 'tmp'):
        (stage / directory).mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)
    llvm = subprocess.check_output(['llvm-config', '--cxxflags', '--ldflags',
                                    '--libs', 'core', 'passes', 'analysis'], text=True).split()
    with (out / 'loops-build.log').open('w') as log:
        run('clang++', '-O2', '-fPIC', '-shared', ROOT / 'tools/componentizer/plan/loop_steps.cpp',
            '-o', plugins / 'loops.so', *llvm, '-Wl,-z,defs', stdout=log, stderr=subprocess.STDOUT)
    shutil.copy2(HERE / 'fixture.c', work / 'fixture.c')
    shutil.copy2(HERE / 'source.c', work / 'source.c')
    includes = '-I' + str(HERE)
    if large:
        includes += ' -DP_LARGE_ITERATORS'
    (work / 'Makefile').write_text('obj-y := source.o fixture.o\nccflags-y := ' + includes + '\n')
    with (out / 'fixture-reference-build.log').open('w') as log:
        run('make', '-C', ROOT / 'kernel', 'O=' + str(build), 'LLVM=1',
            'M=' + str(work), 'source.o', stdout=log, stderr=subprocess.STDOUT)
    # Capture normal Kbuild's command as argv, adding only LLVM IR emission.
    command = (work / '.source.o.cmd').read_text().splitlines()[0].split(' := ', 1)[1]
    args = shlex.split(command.split(';', 1)[0])
    args[args.index('-o') + 1] = str(work / 'source.bc')
    args.append('-emit-llvm')
    with (out / 'fixture-ir-build.log').open('w') as log:
        run(*args, cwd=work, stdout=log, stderr=subprocess.STDOUT)
    shutil.copy2(work / 'source.o', work / 'source-reference.o')
    run('pahole', '-J', work / 'source-reference.o')
    # Keep only the bootstrap BTF, not another large kernel build/image.
    run('llvm-objcopy', '--only-section=.BTF', build / 'vmlinux', work / 'runtime-btf.o')
    env = dict(os.environ, EBPFOS_ROUTE_BTF=str(work / 'source-reference.o'),
               EBPFOS_ROUTE_RUNTIME_BTF=str(work / 'runtime-btf.o'),
               EBPFOS_ROUTE_SYMBOL='p_caller_pc', EBPFOS_ROUTE_NATIVE_ABI=str(work / 'source.bc'),
               EBPFOS_ROUTE_TYPED_ORACLE='1',
               P_X86_TABLE='/workspaces/canonical/20261004-f696333e3/p-source-table.tsv')
    env.pop('EBPFOS_ROUTE_COHORT', None)
    run('opt', '-load-pass-plugin=' + str(plugins / 'route_entry.so'),
        '-passes=ebpfos-route-entry,verify', work / 'source.bc', '-o', work / 'entry.bc', env=env)
    with (out / 'binding.json').open('w') as report:
        run('opt', '-load-pass-plugin=' + str(plugins / 'route_binding.so'),
            '-passes=ebpfos-route-native-binding,verify', work / 'entry.bc',
            '-o', work / 'native.bc', env=env, stdout=report)
    binding = json.loads((out / 'binding.json').read_text())['p_caller_pc']
    source = work / 'entry.bc'
    for plugin, passes, name in (
            ('route_publish', 'ebpfos-route-publish-entry', 'published'),
            ('lifter', 'p-x86-lower', 'lifted'),
            ('loops', 'p-loop-iterators,p-loop-steps', 'stepped')):
        target = work / (name + '.bc')
        with (out / (name + '.log')).open('w') as log:
            run('opt', '-load-pass-plugin=' + str(plugins / (plugin + '.so')),
                '-passes=' + passes + ',verify', source, '-o', target,
                env=env, stdout=log, stderr=subprocess.STDOUT)
        source = target
    marker = 'P_LOOP_ITERATOR' if large else 'P_LOOP_STEP'
    if marker + '\tp_caller_pc' not in (out / 'stepped.log').read_text():
        raise RuntimeError('caller fixture did not use the selected loop lowering')
    run('opt', '-passes=always-inline,internalize,globaldce,verify',
        '-internalize-public-api-list=ebpfos_function_entry,ebpfos_program,ebpfos_entry_license',
        source, '-o', work / 'final.bc')
    run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', work / 'final.bc',
        '-o', stage / 'provider.o')
    run('llvm-dis', work / 'final.bc', '-o', out / 'provider.ll')
    macros = {'P_CALLER_SLOT': 'slot', 'P_CALLER_COMPILED': 'compiled',
              'P_CALLER_FALLBACK': 'fallback', 'P_CALLER_ORACLE': 'native_oracle'}
    flags = includes + ' ' + ' '.join('-D' + key + '=' + binding[value]
                                     for key, value in macros.items())
    (work / 'Makefile').write_text('obj-y := source.o fixture.o\nccflags-y := ' + flags + '\n')
    cohort = work / 'native-cohort.txt'
    cohort.write_text('p_caller_pc\n')
    env.update(EBPFOS_ROUTE_EMIT='1', EBPFOS_ROUTE_TYPED_NATIVE='1', EBPFOS_ROUTE_COHORT=str(cohort))
    kcflags = ' '.join('-fpass-plugin=' + str(plugins / (name + '.so'))
                      for name in ('route_entry', 'route_binding'))
    with (out / 'fixture-native-build.log').open('w') as log:
        run('make', '-C', ROOT / 'kernel', 'O=' + str(build), 'LLVM=1',
            'M=' + str(work), 'KCFLAGS=' + kcflags, 'source.o', env=env,
            stdout=log, stderr=subprocess.STDOUT)
        run('make', '-C', ROOT / 'kernel', 'O=' + str(build), 'LLVM=1',
            'M=' + str(work), 'fixture.o', stdout=log, stderr=subprocess.STDOUT)
    # KCFLAGS belongs only to this diagnostic object. Relink the reused
    # ordinary kernel build without recompiling its unrelated native bodies.
    with (out / 'image-build.log').open('w') as log:
        run('make', '-C', ROOT / 'kernel', 'O=' + str(build), 'LLVM=1', '-j3',
            'KBUILD_VMLINUX_OBJS=built-in.a lib/lib.a arch/x86/lib/lib.a ' +
            str(work / 'source.o') + ' ' + str(work / 'fixture.o'),
            'bzImage', stdout=log, stderr=subprocess.STDOUT)
    run('cc', '-O2', '-Wall', '-Wextra', '-Werror', '-D__EXPORTED_HEADERS__',
        *(['-DP_LARGE_ITERATORS'] if large else []),
        '-I' + str(ROOT / 'kernel/tools/lib'), '-I' + str(ROOT / 'kernel/include/uapi'),
        HERE / 'run.c', '-o', stage / 'bin/runner',
        ROOT / '.build/libbpf-syscall-probe/build/libbpf.a', '-lelf', '-lz', '-lzstd')
    # The common guest boots the ELF runner without arguments.
    (stage / 'role').write_text(str(binding['role']) + '\n')
    guest.boot_guest(work, out, build, 'P_SOURCE_CALLER_KVM_PASS')
    shutil.rmtree(stage)
    (work / 'initramfs.cpio').unlink(missing_ok=True)


if __name__ == '__main__':
    main()
