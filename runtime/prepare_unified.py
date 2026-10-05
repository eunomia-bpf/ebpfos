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
    'abi': 'arena_abi_pass.cpp', 'route_entry': 'function_route/route_entry.cpp',
    'route_native_abi': 'function_route/route_native_abi.cpp',
}


def prepare(args):
    build = args.build.resolve()
    build.mkdir(parents=True, exist_ok=True)
    revision = subprocess.check_output(['git', 'rev-parse', args.revision], cwd=ROOT, text=True).strip()
    # Copy whole committed files. Never interpret or edit source/IR text.
    def copy(source, name):
        (build / name).write_bytes(subprocess.check_output(['git', 'show', revision + ':' + source], cwd=ROOT))
    for source in ('plan/asm_lifter.h', 'plan/koperation_data.h', 'function_route/route_btf.h'):
        copy('tools/componentizer/' + source, Path(source).name)
    for name, source in PASSES.items():
        copy('tools/componentizer/' + source, name + '.cpp')
        flags = subprocess.check_output(['llvm-config', '--cxxflags', '--ldflags', '--libs',
                                         'core', 'passes', 'mc', 'mcparser', '--system-libs'], text=True).split()
        extra = []
        if name.startswith('route_'):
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
        'input': str(canonical / 'linked-ir.bc'), 'btf': str(canonical / 'vmlinux'),
        'cohort': str(args.cohort.resolve()), 'jobs': args.jobs,
        'entry_plugin': plugin('route_entry'), 'native_abi_plugin': plugin('route_native_abi'),
        'splitter': str(args.splitter.resolve()),
        'native_addresses': str(canonical / 'native-addresses.tsv'),
        'native_btf_functions': str(args.native_btf_functions.resolve()),
        'kop_ids': str(canonical / 'koperation-ids-complete.tsv'),
        'env': {'P_X86_TABLE': str(canonical / 'p-source-table.tsv'),
                'U_SECTION_FEATURES': str(canonical / 'feature-bits.tsv'),
                'EBPFOS_NATIVE_ADDRESSES': str(canonical / 'native-addresses.tsv')},
        'lowering': {name: plugin(name) for name in ('sections', 'machine', 'lifter')},
        'whole_steps': [{'plugins': [plugin('indirect')], 'passes': 'ebpfos-indirect-candidates,verify'}],
        'steps': [
            {'stage': 'link', 'plugins': [plugin('indirect')],
             'passes': 'ebpfos-indirect-dispatch,verify', 'args': ['-mtriple=bpf']},
            {'stage': 'lower', 'plugins': [plugin('abi')],
             'passes': 'ebpfos-pack-defined-return,ebpfos-pack-defined-abi,'
                       'ebpfos-lower-wide-mul-compare,ebpfos-lower-wide-mul-shift,'
                       'ebpfos-lower-const-tables,internalize,globaldce,verify',
             'args': ['-internalize-public-api-list=ebpfos_function_entry,i_native_calls']},
        ],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(cfg, indent=2) + '\n')
    (build / 'revision.txt').write_text(revision + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--splitter', type=Path, required=True)
    parser.add_argument('--native-btf-functions', type=Path, required=True)
    parser.add_argument('--cohort', type=Path, default=ROOT / 'experiments/m2-busybox-set/canonical-executed.tsv')
    parser.add_argument('--canonical', type=Path, default=Path('/workspaces/canonical/20261004-f696333e3'))
    parser.add_argument('--libbpf', type=Path, default=ROOT / '.build/libbpf-syscall-probe/build')
    parser.add_argument('--revision', default='HEAD')
    parser.add_argument('--jobs', type=int, default=4, choices=range(1, 5))
    prepare(parser.parse_args())
