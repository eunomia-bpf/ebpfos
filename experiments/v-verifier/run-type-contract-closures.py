#!/usr/bin/env python3
"""Preserve original small type closures and all compiler failures; no execution claim."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import resource
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(__doc__)
    parser.add_argument('--canonical', type=Path, required=True)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--fixture', choices=('rcu-read-side', 'srcu-read-side', 'user-memory'), required=True)
    parser.add_argument('--type-btf', type=Path,
                        help='Execution-image BTF for the production instruction bindings')
    args = parser.parse_args()
    canonical, out, build = (p.resolve() for p in (args.canonical, args.out, args.build))
    out.mkdir(parents=True, exist_ok=True)
    build.mkdir(parents=True, exist_ok=True)
    if args.type_btf:
        args.type_btf = args.type_btf.resolve()
        if not args.type_btf.is_file():
            parser.error(f'required instruction-binding BTF does not exist: {args.type_btf}')
    roots = {'rcu-read-side': ['bpf_rcu_read_lock', 'get_task_cred', 'bpf_rcu_read_unlock'],
             'srcu-read-side': ['__srcu_read_lock', '__srcu_read_unlock'],
             'user-memory': ['_copy_from_user', 'check_zeroed_user']}[args.fixture]
    globals_ = ['__preempt_count'] if args.fixture == 'rcu-read-side' else []
    types = (['task_struct', 'cred'] if args.fixture == 'rcu-read-side' else
             ['srcu_struct', 'srcu_data', 'srcu_ctr'] if args.fixture == 'srcu-read-side' else [])
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    commands = []

    def command(label, argv, allow_failure=False, env=None):
        argv = list(map(str, argv))
        record = {'label': label, 'argv': argv}
        if env:
            record['env'] = env
        commands.append(record)
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        with (out / (label + '.log')).open('w') as log:
            completed = subprocess.run(argv, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT,
                                       env={**os.environ, **env} if env else None)
        record['returncode'] = completed.returncode
        (out / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
        if completed.returncode and not allow_failure:
            raise subprocess.CalledProcessError(completed.returncode, argv)
        return completed.returncode

    def flags(*items):
        return subprocess.check_output(['llvm-config-18', *items], text=True).split()

    library = canonical / 'libbpf-current-cc0b.a'
    includes = ['-I', ROOT / 'kernel/tools/lib', '-I', ROOT / 'kernel/tools/include']
    command('build-extractor', ['clang++-18', '-O2', *flags('--cxxflags'), '-std=c++17',
        *includes, HERE / 'closure_tool.cpp', *flags('--ldflags', '--system-libs', '--libs',
        'core', 'irreader', 'bitwriter', 'transformutils', 'mc', 'mcparser', 'x86'), library, '-lelf', '-lz', '-lzstd',
        '-o', build / 'closure-tool'])
    command('build-mc', ['clang++-18', '-O2', '-shared', '-fPIC', *flags('--cxxflags'),
        '-std=c++17', HERE / 'closure_asm_pass.cpp', *flags('--ldflags', '--system-libs',
        '--libs', 'core', 'passes', 'mc', 'mcparser', 'x86'), '-Wl,-z,defs',
        '-o', build / 'closure_asm.so'])
    command('build-sections', ['clang++-18', '-O2', '-shared', '-fPIC',
        *flags('--cxxflags'), '-std=c++17', ROOT / 'tools/componentizer/sections/pass.cpp',
        *flags('--ldflags', '--system-libs', '--libs', 'core', 'passes'),
        '-Wl,-z,defs', '-o', build / 'sections.so'])
    command('build-assembly-dependencies', ['clang++-18', '-O2', *flags('--cxxflags'),
        '-std=c++17', ROOT / 'tools/componentizer/idioms/assembly_calls.cpp',
        *flags('--ldflags', '--system-libs', '--libs', 'core', 'irreader', 'mc', 'mcparser', 'x86'),
        '-o', build / 'assembly-calls'])
    command('extract-source', ['llvm-extract-18', '--recursive',
        *('--func=' + name for name in roots), *('--glob=' + name for name in globals_),
        canonical / 'linked-ir.bc', '-o', out / 'extracted.bc'])
    command('select-closure', [build / 'closure-tool', '--input', out / 'extracted.bc',
        *(v for name in roots for v in ('--root', name)), '--retain-members', '--llvm-only',
        '--out', out / 'closure.bc', '--graph', out / 'source-closure.tsv',
        '--btf', canonical / 'vmlinux.btf', '--header', out / 'types.h',
        *(v for name in types for v in ('--type', name))])
    # Keep the diagnostic LLVM projection, but independently attempt named
    # assembly dependency selection in the original module. A missing thunk
    # cannot become an accepted whole closure because LLVM has no operand for it.
    machine_selection = command('select-machine-dependencies', [build / 'closure-tool',
        '--input', canonical / 'linked-ir.bc', *(v for name in roots for v in ('--root', name)),
        '--retain-members', '--selection', out / 'machine-selection.json', '--out', out / 'unused-selection.bc',
        '--graph', out / 'machine-closure.tsv'], True)
    command('original-ir', ['llvm-dis-18', out / 'closure.bc', '-o', out / 'closure.ll'])
    # Collect assembly edges before section interpretation/CPU specialization.
    # An alternative's callee is a source dependency even when it is absent
    # from LLVM's ordinary C call graph. This inventory is conservative when
    # an operand template cannot be completely decoded.
    command('assembly-dependencies', [build / 'assembly-calls', out / 'closure.bc',
        out / 'assembly-dependencies.json'])
    # The production section pass already interprets .smp_locks metadata.
    # Running MC directly on the source incorrectly rejected otherwise
    # supported LOCK CMPXCHG instructions with their boot-time patch records.
    # No feature vector is supplied: unresolved alternatives/faults remain.
    command('interpret-sections', ['opt-18', '-load-pass-plugin', build / 'sections.so',
        '-passes=u-section-conventions,verify', out / 'closure.bc',
        '-o', out / 'sections.bc'])
    command('section-ir', ['llvm-dis-18', out / 'sections.bc', '-o', out / 'sections.ll'])
    mc_input = out / 'sections.bc'
    if args.fixture == 'srcu-read-side':
        command('build-hardware-fences', ['clang++-18', '-O2', '-shared', '-fPIC',
            *flags('--cxxflags'), '-std=c++17', ROOT / 'tools/componentizer/idioms/hardware_fences.cpp',
            *flags('--ldflags', '--system-libs', '--libs', 'core', 'passes', 'mc', 'mcparser', 'x86'),
            '-Wl,-z,defs', '-o', build / 'hardware_fences.so'])
        command('lift-hardware-fences', ['opt-18', '-load-pass-plugin', build / 'hardware_fences.so',
            '-passes=ebpfos-hardware-fences,verify', mc_input, '-o', out / 'fences.bc'])
        command('fence-ir', ['llvm-dis-18', out / 'fences.bc', '-o', out / 'fences.ll'])
        shutil.copy2(ROOT / 'tools/componentizer/idioms/hardware_fences.cpp', out / 'hardware_fences.cpp')
        mc_input = out / 'fences.bc'
    if args.fixture == 'user-memory':
        command('build-pointer-clamp', ['clang++-18', '-O2', '-shared', '-fPIC',
            *flags('--cxxflags'), '-std=c++17',
            ROOT / 'tools/componentizer/idioms/user_pointer_clamp.cpp',
            *flags('--ldflags', '--system-libs', '--libs', 'core', 'passes', 'mc', 'mcparser', 'x86'),
            '-Wl,-z,defs', '-o', build / 'user_pointer_clamp.so'])
        command('lower-pointer-clamp', ['opt-18', '-load-pass-plugin', build / 'user_pointer_clamp.so',
            '-passes=ebpfos-user-pointer-clamp,verify', mc_input, '-o', out / 'clamped.bc'])
        command('clamped-ir', ['llvm-dis-18', out / 'clamped.bc', '-o', out / 'clamped.ll'])
        mc_input = out / 'clamped.bc'
    if args.type_btf:
        command('build-instruction-bindings', ['clang++-18', '-O2', '-shared', '-fPIC',
            *flags('--cxxflags'), '-std=c++17', *includes,
            ROOT / 'tools/componentizer/idioms/koperation_bindings.cpp',
            *flags('--ldflags', '--system-libs', '--libs', 'core', 'passes', 'mc', 'mcparser', 'x86'),
            '-Wl,-z,defs', '-l:libbpf.so.1', '-o', build / 'koperation_bindings.so'])
        command('bind-source-instructions', ['opt-18', '-load-pass-plugin', build / 'koperation_bindings.so',
            '-passes=ebpfos-koperation-bindings,verify', mc_input, '-o', out / 'bound.bc'],
            env={'EBPFOS_TYPE_BTF': str(args.type_btf)})
        shutil.copy2(ROOT / 'tools/componentizer/idioms/koperation_bindings.cpp', out / 'koperation_bindings.cpp')
        mc_input = out / 'bound.bc'
    lowered = command('lower-mc', ['opt-18', '-load-pass-plugin', build / 'closure_asm.so',
        '-passes=v-closure-asm,verify', mc_input, '-o', out / 'closure-bpf.bc'], True)
    # Native code generation is diagnostic only. It exposes assembly callees
    # that LLVM's C-level call graph does not contain; it is never executed.
    command('native-codegen', ['clang-18', '-O2', '-c', out / 'closure.bc',
        '-o', out / 'native-closure.o'])
    command('native-disassembly', ['llvm-objdump-18', '-dr', out / 'native-closure.o'])
    command('native-external-symbols', ['llvm-nm-18', '--undefined-only', out / 'native-closure.o'])
    command('native-sections', ['llvm-readelf-18', '-S', out / 'native-closure.o'])
    # Intrinsic lowering can introduce a native memset libcall that is not a
    # source assembly dependency. Emit a second diagnostic with the product
    # scalar memory-loop lowering, preserving all original assembly/fixups.
    if args.fixture == 'user-memory':
        command('build-memory-loops', ['clang++-18', '-O2', '-shared', '-fPIC',
            *flags('--cxxflags'), '-std=c++17', *includes,
            ROOT / 'tools/componentizer/idioms/memory_loops.cpp',
            *flags('--ldflags', '--system-libs', '--libs', 'core', 'passes', 'analysis', 'transformutils'),
            '-Wl,-z,defs', '-l:libbpf.so.1', '-o', build / 'memory_loops.so'])
        command('lower-intrinsic-loops', ['opt-18', '-load-pass-plugin', build / 'memory_loops.so',
            '-passes=ebpfos-memory-loops,verify', out / 'closure.bc', '-o', out / 'intrinsic-loops.bc'])
        command('native-loops-codegen', ['llc-18', '-mtriple=x86_64-pc-linux-gnu', '-filetype=obj',
            out / 'intrinsic-loops.bc', '-o', out / 'native-loops.o'])
        command('native-loops-external-symbols', ['llvm-nm-18', '--undefined-only', out / 'native-loops.o'])
        command('native-loops-disassembly', ['llvm-objdump-18', '-dr', out / 'native-loops.o'])
        shutil.copy2(ROOT / 'tools/componentizer/idioms/memory_loops.cpp', out / 'memory_loops.cpp')
        shutil.copy2(ROOT / 'tools/componentizer/idioms/user_pointer_clamp.cpp', out / 'user_pointer_clamp.cpp')
    command('compiler', ['clang-18', '--version'])
    command('source-revision', ['git', 'rev-parse', 'HEAD'])
    for source in (Path(__file__), HERE / 'closure_tool.cpp', HERE / 'closure_asm_pass.cpp',
                   ROOT / 'tools/componentizer/plan/asm_lifter.h',
                   ROOT / 'tools/componentizer/plan/mc_bit_update.h',
                   ROOT / 'tools/componentizer/sections/pass.cpp',
                   ROOT / 'tools/componentizer/idioms/assembly_calls.cpp',
                   ROOT / 'tools/componentizer/idioms/assembly_dependencies.h'):
        shutil.copy2(source, out / source.name)
    missing = [line.split()[-1] for line in (out / 'native-external-symbols.log').read_text().splitlines()
               if line.split()]
    after_loops = ([line.split()[-1] for line in (out / 'native-loops-external-symbols.log').read_text().splitlines()
                    if line.split()] if args.fixture == 'user-memory' else missing)
    assembly = json.loads((out / 'assembly-dependencies.json').read_text())
    edges = sorted({(site['function'], transfer['symbol'])
        for site in assembly['inline_sites']
        for kind in ('calls', 'branches') for transfer in site[kind]
        if transfer['symbol'] and not transfer['local_label'] and not transfer['temporary_symbol']})
    unsupported = (out / 'lower-mc.log').read_text().count('CLOSURE_ASM_UNSUPPORTED function=')
    (out / 'summary.json').write_text(json.dumps({
        'roots': roots, 'llvm_selection_completed': True, 'mc_lowering_completed': lowered == 0,
        'external_machine_symbols': missing, 'external_symbols_after_intrinsic_loops': after_loops,
        'original_assembly_edges': [{'caller': caller, 'callee': callee} for caller, callee in edges],
        'section_interpretation_completed': True, 'remaining_unsupported_assembly_sites': unsupported,
        'complete_machine_closure_established': False,
        'named_assembly_dependency_selection_completed': machine_selection == 0,
        'stock_admission_attempted': False, 'kvm_execution_attempted': False,
        'new_admitted_functions': 0, 'paired_cases': 0,
        'failed_stage': 'mc_lowering' if lowered else 'requires_complete_machine_closure_and_driver',
    }, indent=2) + '\n')
    paths = [canonical / name for name in ('linked-ir.bc', 'vmlinux.btf', 'kernel.config')]
    if args.type_btf:
        paths.append(args.type_btf)
    (out / 'input-identities.json').write_text(json.dumps(
        {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}, indent=2) + '\n')
    print((out / 'summary.json').read_text(), end='')


if __name__ == '__main__':
    main()
