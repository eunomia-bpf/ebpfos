#!/usr/bin/env python3
"""Build committed C++ passes and write their unified orchestration recipe."""
import argparse
import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PASSES = {
    'sections': 'sections/pass.cpp', 'machine': 'imports/machine.cpp',
    'lifter': 'plan/x86_ir_pass.cpp', 'indirect': 'indirect/pass.cpp',
    'loops': 'plan/loop_steps.cpp',
    'abi': 'arena_abi_pass.cpp', 'route_entry': 'function_route/route_entry.cpp',
    'route_native_abi': 'function_route/route_native_abi.cpp',
    'route_slot': 'function_route/route_slot.cpp',
    'route_publish': 'function_route/route_publish.cpp',
    'route_binding': 'function_route/route_binding.cpp',
    'route_globals': 'function_route/route_globals.cpp',
    'btf_types': 'btf_type_pass.cpp',
}


def prepare(args):
    program_type = args.program_type
    if args.entry_mode == 'slot':
        if program_type not in (None, 'RAW_TRACEPOINT'):
            raise ValueError('slot entry requires RAW_TRACEPOINT import authority')
        program_type = 'RAW_TRACEPOINT'
    elif args.entry_mode == 'typed-export':
        if program_type not in (None, 'TRACING'):
            raise ValueError('typed export requires TRACING import authority')
        program_type = 'TRACING'
    build = args.build.resolve()
    build.mkdir(parents=True, exist_ok=True)
    if not args.build_cut_authority and not args.splitter:
        raise ValueError('--splitter is required without --build-cut-authority')
    revision = subprocess.check_output(['git', 'rev-parse', args.revision], cwd=ROOT, text=True).strip()
    # Copy whole committed files. Never interpret or edit source/IR text.
    def copy(source, name):
        (build / name).parent.mkdir(parents=True, exist_ok=True)
        (build / name).write_bytes(subprocess.check_output(['git', 'show', revision + ':' + source], cwd=ROOT))
    for source in ('plan/asm_lifter.h', 'plan/koperation_data.h',
                   'plan/loop_iterators.h', 'function_route/route_btf.h'):
        copy('tools/componentizer/' + source, Path(source).name)
    copy('tools/componentizer/function_route/route_btf.h', 'function_route/route_btf.h')
    for name, source in PASSES.items():
        copy('tools/componentizer/' + source, name + '.cpp')
        flags = subprocess.check_output(['llvm-config', '--cxxflags', '--ldflags', '--libs',
                                         'core', 'passes', 'mc', 'mcparser', '--system-libs'], text=True).split()
        extra = []
        if name.startswith('route_') or name == 'btf_types':
            library = args.libbpf.resolve()
            extra = ['-I', str(ROOT / 'kernel/tools/lib'), '-L', str(library), '-lbpf',
                     '-Wl,-rpath,' + str(library)]
        with (build / (name + '-build.log')).open('w') as log:
            subprocess.run(['nice', '-n', '10', 'clang++', '-O2', '-shared', '-fPIC',
                            build / (name + '.cpp'), '-o', build / (name + '.so'),
                            *flags, *extra, '-Wl,-z,defs'], stdout=log, stderr=log, check=True)
    plugin = lambda name: str(build / (name + '.so'))
    canonical = args.canonical.resolve()
    cfg = {
        'entry_mode': args.entry_mode,
        'input': str(canonical / 'linked-ir.bc'), 'btf': str(canonical / 'vmlinux'),
        'cohort': str(args.cohort.resolve()), 'jobs': args.jobs,
        'entry_plugin': plugin('route_entry'), 'native_abi_plugin': plugin('route_native_abi'),
        'splitter': str(args.splitter.resolve()) if args.splitter else None,
        'native_addresses': str(canonical / 'native-addresses.tsv'),
        'native_btf_functions': str(args.native_btf_functions.resolve()),
        'kop_ids': str(canonical / 'koperation-ids-complete.tsv'),
        'env': {'P_X86_TABLE': str(canonical / 'p-source-table.tsv'),
                'U_SECTION_FEATURES': str(canonical / 'feature-bits.tsv'),
                'EBPFOS_NATIVE_ADDRESSES': str(canonical / 'native-addresses.tsv'),
                'EBPFOS_TYPE_BTF': str(canonical / 'vmlinux')},
        'lowering': {name: plugin(name) for name in ('sections', 'machine', 'lifter')},
        'whole_steps': [{'plugins': [plugin('indirect')], 'passes': 'ebpfos-indirect-candidates,verify'}],
        'pre_entry_steps': [{'stage': 'lower', 'plugins': [plugin('btf_types')],
                             'passes': 'ebpfos-btf-types,verify'}],
        'steps': [
            {'stage': 'lower', 'plugins': [plugin('loops')],
             'passes': 'p-loop-iterators,p-loop-steps,verify'},
            {'stage': 'link', 'plugins': [plugin('indirect')],
             'passes': 'ebpfos-indirect-dispatch,verify', 'args': ['-mtriple=bpf']},
            {'stage': 'lower', 'plugins': [plugin('route_globals')],
             'passes': 'ebpfos-native-globals,globaldce,verify'},
            {'stage': 'lower', 'plugins': [plugin('btf_types')],
             'passes': 'ebpfos-btf-types,verify'},
            {'stage': 'lower', 'plugins': [plugin('abi')],
             'passes': 'ebpfos-pack-defined-return,ebpfos-pack-defined-abi,'
                       'ebpfos-lower-wide-mul-compare,ebpfos-lower-wide-mul-shift,'
                       'ebpfos-lower-const-tables,internalize,globaldce,verify',
             'args': ['-internalize-public-api-list=ebpfos_function_entry,i_native_calls']},
        ],
    }
    if args.entry_mode == 'slot':
        cfg['program_type'] = 'RAW_TRACEPOINT'
        cfg['entry_steps'] = [{'plugins': [plugin('route_slot')],
                               'passes': 'ebpfos-route-slot-program,verify', 'report': True}]
        cfg['entry_validation'] = {'plugin': plugin('route_slot'),
                                   'passes': 'ebpfos-route-validate-slot,verify'}
    elif args.entry_mode == 'typed-export':
        cfg['program_type'] = 'TRACING'
        cfg['entry_steps'] = [{'plugins': [plugin('route_publish')],
                               'passes': 'ebpfos-route-publish-entry,verify', 'report': True}]
        cfg['steps'][-1]['args'] = ['-internalize-public-api-list='
                                   'ebpfos_function_entry,ebpfos_program,ebpfos_entry_license,i_native_calls']
        cfg['load_command'] = ['python3', str(ROOT / 'runtime/run_unified_load.py'),
                               '--image', str(canonical / 'image.bzImage'),
                               '--libbpf', str(canonical / 'libbpf-current-cc0b.a'),
                               '--work', str(build / 'load-guest')]
    if args.build_cut_authority:
        if not program_type:
            raise ValueError('--build-cut-authority requires --program-type')
        source_root = Path('cut-authority-src/tools')
        for source in ('componentizer/imports/cut_authority.cpp',
                       'ownership/btf_model.cpp', 'ownership/btf_model.h',
                       'componentizer/whole_kernel/split.cpp'):
            (build / source_root / source).parent.mkdir(parents=True, exist_ok=True)
            copy('tools/' + source, source_root / source)
        splitter = build / 'cut-splitter'
        split_flags = subprocess.check_output(
            ['llvm-config', '--cxxflags', '--ldflags', '--libs',
             'core', 'irreader', 'bitwriter', 'transformutils', 'ipo'],
            text=True).split()
        with (build / 'cut-splitter-build.log').open('w') as log:
            subprocess.run(['nice', '-n', '10', 'clang++', '-O2',
                            build / source_root / 'componentizer/whole_kernel/split.cpp',
                            '-o', splitter, *split_flags, '-Wl,-z,defs'],
                           stdout=log, stderr=log, check=True)
        authority = build / 'cut-authority'
        flags = subprocess.check_output(
            ['llvm-config', '--cxxflags', '--ldflags', '--libs', 'support'],
            text=True).split()
        with (build / 'cut-authority-build.log').open('w') as log:
            subprocess.run(['nice', '-n', '10', 'clang++', '-O2', '-std=c++17',
                            '-isystem', subprocess.check_output(
                                ['llvm-config', '--includedir'], text=True).strip(),
                            '-I' + str(ROOT / 'kernel/tools/include/uapi'),
                            '-I' + str(ROOT / 'kernel/tools/include'),
                            '-I' + str(ROOT / 'kernel/tools/lib'),
                            build / source_root / 'componentizer/imports/cut_authority.cpp',
                            build / source_root / 'ownership/btf_model.cpp',
                            '-o', authority, *flags, '-std=c++17',
                            '-l:libbpf.so.1', '-lelf', '-lz'],
                           stdout=log, stderr=log, check=True)
        cfg.update(splitter=str(splitter), cut_authority=str(authority),
                   program_type=program_type)
        if args.field_ownership:
            cfg['field_ownership'] = str(args.field_ownership.resolve())
    elif args.program_type or args.field_ownership:
        raise ValueError('--program-type and --field-ownership require --build-cut-authority')
    # Other lowering can make a native data import dead.  Delete the dead
    # instructions first, then its unused IR declaration before BPF codegen.
    cfg['steps'].append({'stage': 'lower', 'plugins': [plugin('machine')],
                         'passes': 'function(instcombine,dce),u-prune-unused-externs,verify'})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(cfg, indent=2) + '\n')
    (build / 'revision.txt').write_text(revision + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--splitter', type=Path)
    parser.add_argument('--native-btf-functions', type=Path, required=True)
    parser.add_argument('--cohort', type=Path, default=ROOT / 'experiments/m2-busybox-set/canonical-executed.tsv')
    parser.add_argument('--canonical', type=Path, default=Path('/workspaces/canonical/20261004-f696333e3'))
    parser.add_argument('--libbpf', type=Path, default=ROOT / '.build/libbpf-syscall-probe/build')
    parser.add_argument('--revision', default='HEAD')
    parser.add_argument('--entry-mode', choices=('slot', 'native', 'typed-export'), default='native',
                        help='native ABI baseline (default), narrow scalar slot, or typed export with tracing load entry')
    parser.add_argument('--jobs', type=int, default=4, choices=range(1, 5))
    parser.add_argument('--build-cut-authority', action='store_true')
    parser.add_argument('--program-type', choices=('SYSCALL', 'RAW_TRACEPOINT', 'TRACING'))
    parser.add_argument('--field-ownership', type=Path)
    prepare(parser.parse_args())
