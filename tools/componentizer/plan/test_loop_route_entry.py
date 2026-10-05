#!/usr/bin/env python3
"""Native differential through the real C++ route-entry producer.

The test orchestrates Clang, pahole and LLVM passes; it emits no ABI or IR.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import tempfile

from test_loop_steps import SOURCE, MULTIBLOCK, ROOT

BYVAL = r'''
#include <stdint.h>
struct state { volatile uint64_t remaining; uint64_t seed, extra; };
__attribute__((noinline))
void retry(struct state state, volatile uint64_t *out) {
  do {
    state.seed = state.seed * UINT64_C(6364136223846793005) + 1;
    *out = state.seed;
    --state.remaining;
  } while (state.remaining);
}
'''
CALLER = r'''
#include <stdint.h>
#ifdef RESULT_ENTRY
#ifdef RESULT_SIGNED
typedef int8_t source_result;
#else
typedef uint64_t source_result;
#endif
extern source_result ebpfos_function_entry(void *, void *, uint64_t, uint64_t);
source_result ordinary(void *a, void *b, uint64_t seed, uint64_t stop) {
  return ebpfos_function_entry(a, b, seed, stop);
}
#else
extern void ebpfos_function_entry(void *, void *, uint64_t);
void ordinary(void *a, void *b, uint64_t seed) { ebpfos_function_entry(a, b, seed); }
#endif
'''
WRAPPER_CALLER = r'''
#include <stdint.h>
extern int ebpfos_program(const uint64_t *);
int ordinary_program(const uint64_t *context) { return ebpfos_program(context); }
'''


def run(*args, **kwargs):
    return subprocess.run(list(map(str, args)), check=True, **kwargs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--entry-plugin', type=Path)
    parser.add_argument('--libbpf-build', type=Path,
                        default=ROOT / '.build/libbpf-syscall-probe/build')
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='p-loop-route-') as temp:
        work = Path(temp)
        flags = subprocess.check_output(['llvm-config', '--cxxflags', '--ldflags',
                                         '--libs', 'core', 'passes', 'analysis'], text=True).split()
        plugin = args.entry_plugin.resolve() if args.entry_plugin else work / 'entry.so'
        if not args.entry_plugin:
            library = args.libbpf_build.resolve()
            run('clang++', '-fPIC', '-shared', *flags, '-std=c++17',
                '-I' + str(ROOT / 'kernel/tools/lib'),
                ROOT / 'tools/componentizer/function_route/route_entry.cpp',
                '-L' + str(library), '-lbpf', '-Wl,-rpath,' + str(library),
                '-Wl,-z,defs', '-o', plugin)
        library = args.libbpf_build.resolve()
        run('clang++', '-fPIC', '-shared', *flags, '-std=c++17',
            '-I' + str(ROOT / 'kernel/tools/lib'),
            ROOT / 'tools/componentizer/function_route/route_publish.cpp',
            '-L' + str(library), '-lbpf', '-Wl,-rpath,' + str(library),
            '-Wl,-z,defs', '-o', work / 'publish.so')
        run('clang++', '-fPIC', '-shared', ROOT / 'tools/componentizer/plan/loop_steps.cpp',
            '-o', work / 'loops.so', *flags, '-Wl,-z,defs')
        run('clang++', *flags, '-std=c++17',
            '-I' + str(ROOT / 'kernel/tools/lib'),
            ROOT / 'tools/componentizer/plan/test_loop_step_types.cpp',
            '-L' + str(library), '-lbpf', '-Wl,-rpath,' + str(library),
            '-o', work / 'check-loop-types')
        signed = MULTIBLOCK.replace('uint64_t retry(', 'int8_t retry(')
        for name, source, scalar in [('void', SOURCE, False), ('result', MULTIBLOCK, True),
                                     ('signed', signed, True)]:
            folder = work / name
            folder.mkdir()
            (folder / 'source.c').write_text(source)
            (folder / 'baseline.c').write_text(source.replace('retry', 'baseline')
                                                   .replace('prelude', 'baseline_prelude'))
            run('clang', '-O1', '-g', '-emit-llvm', '-c', folder / 'source.c',
                '-o', folder / 'source.bc')
            run(work / 'check-loop-types', '--scope-pointer-types',
                folder / 'source.bc', folder / 'scoped-source.bc')
            (folder / 'scoped-source.bc').replace(folder / 'source.bc')
            run('clang', '-O1', '-g', '-c', folder / 'source.c', '-o', folder / 'source.o')
            run('pahole', '-J', folder / 'source.o')
            run('clang', '-O1', '-c', folder / 'baseline.c', '-o', folder / 'baseline.o')
            env = {**os.environ, 'EBPFOS_ROUTE_BTF': str(folder / 'source.o'),
                   'EBPFOS_ROUTE_SYMBOL': 'retry',
                   'EBPFOS_ROUTE_NATIVE_ABI': str(folder / 'source.bc')}
            env.pop('EBPFOS_ROUTE_COHORT', None)
            env.pop('P_LOOP_ROOT', None) # Exercise the unified driver's symbol.
            generated = run('opt', '-load-pass-plugin=' + str(plugin),
                            '-passes=ebpfos-route-entry,verify', folder / 'source.bc',
                            '-o', folder / 'entry.bc', env=env, capture_output=True, text=True)
            report = json.loads(generated.stdout)
            if report['retry'].get('entry') != 'ebpfos_function_entry':
                raise RuntimeError(report)
            run('opt', '-load-pass-plugin=' + str(work / 'loops.so'),
                '-passes=p-loop-steps,verify', folder / 'entry.bc', '-o', folder / 'stepped.bc', env=env)
            run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj',
                folder / 'stepped.bc', '-o', folder / 'step-types.o')
            run(work / 'check-loop-types', folder / 'stepped.bc', folder / 'step-types.o')
            ir = subprocess.check_output(['llvm-dis', folder / 'stepped.bc', '-o', '-'], text=True)
            if 'step.return:' not in ir or '"ebpfos.resumable"' not in ir:
                raise RuntimeError('compiler typed entry was not checkpointed: ' + name)
            run('clang', '-O2', '-c', folder / 'stepped.bc', '-o', folder / 'stepped.o')
            defines = (['-DRESULT_ENTRY'] if scalar else []) + (['-DRESULT_SIGNED'] if name == 'signed' else [])
            run('clang', '-O2', *defines,
                ROOT / 'experiments/p-planner/loop-steps/direct-entry-native.c',
                folder / 'baseline.o', folder / 'stepped.o', '-o', folder / 'compare')
            run(folder / 'compare')
            run('opt', '-passes=always-inline,verify', folder / 'stepped.bc',
                '-o', folder / 'inlined.bc')
            run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', folder / 'inlined.bc',
                '-o', folder / 'bpf.o')
            # Exercise the same producer order as the unified typed-export
            # pipeline: publishing precedes the loop split.
            run('opt', '-load-pass-plugin=' + str(work / 'publish.so'),
                '-passes=ebpfos-route-publish-entry,verify', folder / 'entry.bc',
                '-o', folder / 'published.bc', env=env)
            run('opt', '-load-pass-plugin=' + str(work / 'loops.so'),
                '-passes=p-loop-steps,verify', folder / 'published.bc',
                '-o', folder / 'published-stepped.bc', env=env)
            published = subprocess.check_output(
                ['llvm-dis', folder / 'published-stepped.bc', '-o', '-'], text=True)
            if 'step.return:' not in published or published.count('!ebpfos.component.entry-only') != 1:
                raise RuntimeError('published continuation markers missing: ' + name)
            run('clang', '-O2', '-c', folder / 'published-stepped.bc',
                '-o', folder / 'published-stepped.o')
            run('clang', '-O2', *defines, '-DPUBLISHED_ENTRY',
                ROOT / 'experiments/p-planner/loop-steps/direct-entry-native.c',
                folder / 'baseline.o', folder / 'published-stepped.o', '-o', folder / 'published-compare')
            run(folder / 'published-compare')
            run('opt', '-passes=always-inline,verify', folder / 'published-stepped.bc',
                '-o', folder / 'published-inlined.bc')
            run('llc', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', folder / 'published-inlined.bc',
                '-o', folder / 'published-bpf.o')
            # A store after the typed call would replay a completion effect.
            # Metadata alone must not authorize that wrapper as a boundary.
            original = subprocess.check_output(
                ['llvm-dis', folder / 'published.bc', '-o', '-'], text=True)
            if original.count('ret i32 0') != 1:
                raise RuntimeError('unexpected producer fixture return')
            (folder / 'effect.ll').write_text(original.replace(
                'ret i32 0', 'store volatile i32 1, ptr @post_effect\n  ret i32 0') +
                '\n@post_effect = global i32 0\n')
            run('opt', '-load-pass-plugin=' + str(work / 'loops.so'),
                '-passes=p-loop-steps,verify', folder / 'effect.ll',
                '-o', folder / 'effect-out.bc', env=env)
            effect = subprocess.check_output(['llvm-dis', folder / 'effect-out.bc', '-o', '-'], text=True)
            if 'step.yield:' in effect:
                raise RuntimeError('effectful published wrapper was checkpointed')
            (folder / 'volatile.ll').write_text(original.replace(' load ptr,', ' load volatile ptr,'))
            run('opt', '-load-pass-plugin=' + str(work / 'loops.so'),
                '-passes=p-loop-steps,verify', folder / 'volatile.ll',
                '-o', folder / 'volatile-out.bc', env=env)
            volatile = subprocess.check_output(['llvm-dis', folder / 'volatile-out.bc', '-o', '-'], text=True)
            if 'step.yield:' in volatile:
                raise RuntimeError('volatile context decoder was checkpointed')
            (folder / 'wrapper-caller.c').write_text(WRAPPER_CALLER)
            run('clang', '-O1', '-emit-llvm', '-c', folder / 'wrapper-caller.c',
                '-o', folder / 'wrapper-caller.bc')
            run('llvm-link', folder / 'published.bc', folder / 'wrapper-caller.bc',
                '-o', folder / 'wrapper-nested.bc')
            run('opt', '-load-pass-plugin=' + str(work / 'loops.so'),
                '-passes=p-loop-steps,verify', folder / 'wrapper-nested.bc',
                '-o', folder / 'wrapper-nested-out.bc', env=env)
            nested_program = subprocess.check_output(
                ['llvm-dis', folder / 'wrapper-nested-out.bc', '-o', '-'], text=True)
            if 'step.yield:' in nested_program:
                raise RuntimeError('published wrapper with an ordinary caller was checkpointed')
            # An ordinary compiled caller cannot consume a yielded result.
            # Linking it must leave this typed entry/root pair unchanged.
            (folder / 'caller.c').write_text(CALLER)
            run('clang', '-O1', *defines, '-emit-llvm', '-c', folder / 'caller.c', '-o', folder / 'caller.bc')
            run('llvm-link', folder / 'entry.bc', folder / 'caller.bc', '-o', folder / 'nested.bc')
            run('opt', '-load-pass-plugin=' + str(work / 'loops.so'),
                '-passes=p-loop-steps,verify', folder / 'nested.bc', '-o', folder / 'nested-out.bc', env=env)
            nested = subprocess.check_output(['llvm-dis', folder / 'nested-out.bc', '-o', '-'], text=True)
            if 'step.yield:' in nested:
                raise RuntimeError('typed entry with an ordinary caller was checkpointed')
        # By-value storage is recreated by the ABI on each invocation; it is
        # not in-place checkpoint memory, even though LLVM uses a pointer.
        (work / 'byval.c').write_text(BYVAL)
        run('clang', '-O1', '-g', '-emit-llvm', '-c', work / 'byval.c', '-o', work / 'byval.bc')
        run('clang', '-O1', '-g', '-c', work / 'byval.c', '-o', work / 'byval.o')
        run('pahole', '-J', work / 'byval.o')
        env = {**env, 'EBPFOS_ROUTE_BTF': str(work / 'byval.o'),
               'EBPFOS_ROUTE_NATIVE_ABI': str(work / 'byval.bc')}
        run('opt', '-load-pass-plugin=' + str(plugin), '-passes=ebpfos-route-entry,verify',
            work / 'byval.bc', '-o', work / 'byval-entry.bc', env=env)
        run('opt', '-load-pass-plugin=' + str(work / 'loops.so'), '-passes=p-loop-steps,verify',
            work / 'byval-entry.bc', '-o', work / 'byval-out.bc', env=env)
        ir = subprocess.check_output(['llvm-dis', work / 'byval-out.bc', '-o', '-'], text=True)
        if 'byval(' not in ir or 'step.yield:' in ir:
            raise RuntimeError('ABI-owned byval storage was treated as persistent memory')
        print('PASS: C++ typed/published entries, 6000 native cases; effectful/ordinary callers/byval unchanged')


if __name__ == '__main__': main()
