#!/usr/bin/env python3
"""Build committed C++ passes and write their unified orchestration recipe."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
PASSES = {
    'sections': 'sections/pass.cpp', 'machine': 'imports/machine.cpp',
    'lifter': 'plan/x86_ir_pass.cpp', 'indirect': 'indirect/pass.cpp',
    'context_pairs': 'imports/context_pairs.cpp',
    'module_asm': 'indirect/module_asm.cpp',
    'loops': 'plan/loop_steps.cpp',
    'abi': 'arena_abi_pass.cpp', 'route_entry': 'function_route/route_entry.cpp',
    'route_native_abi': 'function_route/route_native_abi.cpp',
    'route_slot': 'function_route/route_slot.cpp',
    'route_publish': 'function_route/route_publish.cpp',
    'route_binding': 'function_route/route_binding.cpp',
    'route_registry': 'function_route/route_registry.cpp',
    'route_globals': 'function_route/route_globals.cpp',
    'btf_types': 'btf_type_pass.cpp',
    'subprograms': 'component_link/subprograms.cpp',
}


def canonical_inputs(args, build):
    """Snapshot the published cohort; take image-specific inputs from its pin."""
    manifest = json.loads(args.canonical_manifest.read_text())
    canonical = args.canonical.resolve() if args.canonical else Path(manifest['image']).parent
    def pinned(key, filename):
        return str(canonical / filename) if args.canonical else manifest[key]
    published_cohort = canonical / manifest['functions']
    cohort = args.cohort or (published_cohort if published_cohort.is_file() else
                            args.canonical_manifest.parent / manifest['functions'])
    snapshot = build / 'cohort.tsv'
    shutil.copy2(cohort, snapshot)
    native_functions = build / 'native-btf-functions.txt'
    shutil.copy2(args.native_btf_functions or
                 Path(pinned('vmlinux', 'vmlinux')).parent / 'native-btf-functions.txt',
                 native_functions)
    manifest['functions'] = str(snapshot)
    frozen_manifest = build / 'canonical.json'
    frozen_manifest.write_text(json.dumps(manifest, indent=2) + '\n')
    return {
        'input': pinned('ir', 'linked-ir.bc'), 'btf': pinned('vmlinux', 'vmlinux'),
        'cohort': str(snapshot),
        'native_btf_functions': str(native_functions),
        'native_addresses': pinned('native_addresses', 'native-addresses.tsv'),
        'kop_ids': pinned('koperation_ids', 'koperation-ids.tsv'),
        'features': pinned('feature_bits', 'feature-bits.tsv'),
        'image': pinned('image', 'image.bzImage'),
        'libbpf_static': pinned('libbpf_static', 'libbpf-current-cc0b.a'),
        'p_table': str(args.p_table.resolve()) if args.p_table else
                   manifest.get('compiler_rule_table', str(canonical / 'p-source-table.tsv')),
        'system_map': pinned('system_map', 'System.map'),
        'canonical_manifest': str(frozen_manifest),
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
    # A repin can land while these plugins compile. Snapshot all published
    # inputs together before that work, not after several minutes of builds.
    inputs = canonical_inputs(args, build)
    build_tools = args.build_cut_authority or args.build_btf_tools
    if not build_tools and not args.splitter:
        raise ValueError('--splitter is required without --build-btf-tools or --build-cut-authority')
    if args.build_cut_authority and not program_type:
        raise ValueError('--build-cut-authority requires --program-type')
    revision = subprocess.check_output(['git', 'rev-parse', args.revision], cwd=ROOT, text=True).strip()
    # Copy whole committed files. Never interpret or edit source/IR text.
    def copy(source, name):
        (build / name).parent.mkdir(parents=True, exist_ok=True)
        (build / name).write_bytes(subprocess.check_output(['git', 'show', revision + ':' + source], cwd=ROOT))
    for source in ('plan/asm_lifter.h', 'plan/koperation_data.h',
                   'plan/loop_iterators.h', 'function_route/route_btf.h',
                   'function_route/route_result_types.h', 'component_link/subprograms.h'):
        copy('tools/componentizer/' + source, Path(source).name)
    graph_header = 'tools/componentizer/plan/loop_graph_steps.h'
    if subprocess.run(['git', 'cat-file', '-e', revision + ':' + graph_header],
                      cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
        copy(graph_header, 'loop_graph_steps.h')
    debug_header = 'tools/componentizer/function_route/route_debug.h'
    if subprocess.run(['git', 'cat-file', '-e', revision + ':' + debug_header],
                      cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
        copy(debug_header, 'route_debug.h')
    result_header = 'tools/componentizer/plan/koperation_result.h'
    if subprocess.run(['git', 'cat-file', '-e', revision + ':' + result_header],
                      cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
        copy(result_header, 'koperation_result.h')
        copy(result_header, 'plan/koperation_result.h')
    section_header = 'tools/componentizer/imports/native_section.h'
    if subprocess.run(['git', 'cat-file', '-e', revision + ':' + section_header],
                      cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
        copy(section_header, 'native_section.h')
    copy('tools/componentizer/function_route/route_btf.h', 'function_route/route_btf.h')
    parameter_header = 'tools/componentizer/component_link/parameter_debug.h'
    if subprocess.run(['git', 'cat-file', '-e', revision + ':' + parameter_header],
                      cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
        copy(parameter_header, 'component_link/parameter_debug.h')
        copy(parameter_header, 'parameter_debug.h')
    btf_storage_header = 'tools/componentizer/btf_storage_types.h'
    if subprocess.run(['git', 'cat-file', '-e', revision + ':' + btf_storage_header],
                      cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
        copy(btf_storage_header, 'btf_storage_types.h')
    storage_header = 'tools/componentizer/whole_kernel/native_storage_debug.h'
    # Earlier committed recipes predate this compiler include. Keep them
    # reproducible without interpreting the contents of any source file.
    def copy_storage_header(source_revision, destination):
        result = subprocess.run(['git', 'cat-file', '-e', source_revision + ':' + storage_header],
                                cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        if result.returncode == 0:
            (build / destination).parent.mkdir(parents=True, exist_ok=True)
            (build / destination).write_bytes(subprocess.check_output(
                ['git', 'show', source_revision + ':' + storage_header], cwd=ROOT))
    copy_storage_header(revision, 'whole_kernel/native_storage_debug.h')
    native_revision = subprocess.check_output(['git', 'rev-parse',
        getattr(args, 'native_var_revision', None) or revision], cwd=ROOT, text=True).strip()
    # Keep the subsequent native CPP copy on the same revision even when HEAD
    # advances during the component plugin builds in this shared checkout.
    args.native_var_revision = native_revision
    copy_storage_header(native_revision, 'native_storage_debug.h')
    flags = subprocess.check_output(['llvm-config', '--cxxflags', '--ldflags', '--libs',
                                     'core', 'passes', 'mc', 'mcparser', 'mcdisassembler',
                                     'object', '--system-libs'], text=True).split()
    module_assembly = subprocess.run(['git', 'cat-file', '-e', revision +
        ':tools/componentizer/indirect/module_asm.cpp'], cwd=ROOT,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
    for name, source in PASSES.items():
        # Preserve old committed recipes, which predate module-asm lifting.
        if name == 'module_asm' and not module_assembly:
            continue
        copy('tools/componentizer/' + source, name + '.cpp')
        extra = []
        if name.startswith('route_') or name == 'btf_types':
            library = args.libbpf.resolve()
            extra = ['-I', str(ROOT / 'kernel/tools/lib'), '-L', str(library), '-lbpf',
                     '-Wl,-rpath,' + str(library)]
        with (build / (name + '-build.log')).open('w') as log:
            subprocess.run(['nice', '-n', '10', 'clang++', '-O2', '-shared', '-fPIC',
                            build / (name + '.cpp'), '-o', build / (name + '.so'),
                            *flags, *extra, '-Wl,-z,defs'], stdout=log, stderr=log, check=True)
    # M2 observed the shared metadata plugin changing between native links.
    # Build a private committed copy, like the other production passes.
    (build / 'native_var_debug.cpp').write_bytes(subprocess.check_output(
        ['git', 'show', native_revision + ':tools/componentizer/whole_kernel/native_var_debug.cpp'],
        cwd=ROOT))
    with (build / 'native-var-build.log').open('w') as log:
        subprocess.run(['nice', '-n', '10', 'clang++', '-O2', '-shared', '-fPIC',
                        build / 'native_var_debug.cpp', '-o', build / 'native_var_debug.so',
                        *flags, '-Wl,-z,defs'], stdout=log, stderr=log, check=True)
    (build / 'native-var-revision.txt').write_text(native_revision + '\n')
    plugin = lambda name: str(build / (name + '.so'))
    copy('tools/componentizer/indirect/native_identity.cpp', 'native_identity.cpp')
    identity_flags = subprocess.check_output(['llvm-config', '--cxxflags', '--ldflags',
        '--libs', 'core', 'irreader', 'object', 'debuginfodwarf', '--system-libs'], text=True).split()
    with (build / 'native-identity-build.log').open('w') as log:
        subprocess.run(['nice', '-n', '10', 'clang++', '-O2', build / 'native_identity.cpp',
                        '-o', build / 'native-identity', *identity_flags],
                       stdout=log, stderr=log, check=True)
    copy('runtime/native_symbols.cpp', 'native_symbols.cpp')
    with (build / 'native-symbols-build.log').open('w') as log:
        subprocess.run(['nice', '-n', '10', 'clang++', '-std=c++17', '-O2',
                        build / 'native_symbols.cpp', '-o', build / 'native-symbols'],
                       stdout=log, stderr=log, check=True)
    inputs['native_addresses'] = str(build / 'native-addresses.tsv')
    with (build / 'native-symbols.log').open('w') as log:
        subprocess.run([build / 'native-symbols', inputs['system_map'],
                        inputs['native_addresses']], stdout=log, stderr=log, check=True)
    cfg = {
        'compiler_revision': revision,
        'native_var_plugin': plugin('native_var_debug'),
        'native_identity_tool': str(build / 'native-identity'),
        'entry_mode': args.entry_mode,
        'canonical_manifest': inputs['canonical_manifest'],
        'input': inputs['input'], 'btf': inputs['btf'],
        'cohort': inputs['cohort'], 'jobs': args.jobs,
        'entry_plugin': plugin('route_entry'), 'native_abi_plugin': plugin('route_native_abi'),
        'splitter': str(args.splitter.resolve()) if args.splitter else None,
        'native_addresses': inputs['native_addresses'],
        'native_btf_functions': inputs['native_btf_functions'],
        'kop_ids': inputs['kop_ids'],
        'env': {'P_X86_TABLE': inputs['p_table'],
                'U_SECTION_FEATURES': inputs['features'],
                'EBPFOS_NATIVE_ADDRESSES': inputs['native_addresses'],
                'EBPFOS_TYPE_BTF': inputs['btf']},
        'lowering': {name: plugin(name) for name in ('sections', 'machine',
                                                    'context_pairs', 'lifter')},
        'whole_steps': [{'plugins': [plugin('indirect')] +
                         ([plugin('module_asm')] if module_assembly else []),
                         'passes': 'ebpfos-indirect-candidates,' +
                         ('ebpfos-module-asm-return,' if module_assembly else '') + 'verify'}],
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
    if args.pahole:
        cfg['native_pahole'] = str(args.pahole.resolve())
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
                               '--image', inputs['image'], '--component',
                               '--libbpf', inputs['libbpf_static'],
                               '--work', str(build / 'load-guest')]
    if build_tools:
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
        cfg['splitter'] = str(splitter)
        cfg['btf_tool'] = str(authority)
    if args.build_cut_authority:
        cfg.update(cut_authority=str(authority), program_type=program_type)
        if args.keep_native_cut:
            cfg['filter_native_authority'] = False
        if args.field_ownership:
            cfg['field_ownership'] = str(args.field_ownership.resolve())
    elif args.field_ownership:
        raise ValueError('--field-ownership requires --build-cut-authority')
    # Other lowering can make a native data import dead.  Delete the dead
    # instructions first, then its unused IR declaration before BPF codegen.
    cfg['steps'].append({'stage': 'lower', 'plugins': [plugin('machine')],
                         'passes': 'function(instcombine,dce),u-prune-unused-externs,verify'})
    if args.entry_mode == 'typed-export':
        cfg['steps'].append({'stage': 'lower', 'plugins': [plugin('route_publish')],
                             'passes': 'ebpfos-route-finalize-maps,verify'})
    # Lowering can introduce private direct-call helpers. Retain their ELF
    # FUNC symbols and caller-context BTF before codegen, as component linking
    # already does; an omitted symbol stopped cputime_adjust at relocation.
    cfg['steps'].append({'stage': 'lower', 'plugins': [plugin('subprograms')],
                         'passes': 'ebpfos-component-subprograms,verify'})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(cfg, indent=2) + '\n')
    (build / 'revision.txt').write_text(revision + '\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--build', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--splitter', type=Path)
    parser.add_argument('--native-btf-functions', type=Path,
                        help='diagnostic override; default is the published pin\'s BTF inventory')
    parser.add_argument('--cohort', type=Path)
    parser.add_argument('--canonical', type=Path, help='explicit diagnostic input directory')
    parser.add_argument('--canonical-manifest', type=Path,
                        default=ROOT / 'experiments/m2-busybox-set/canonical.json')
    parser.add_argument('--p-table', type=Path, help='compiler rule table (contains no image BTF IDs)')
    parser.add_argument('--libbpf', type=Path, default=ROOT / '.build/libbpf-syscall-probe/build')
    parser.add_argument('--revision', default='HEAD')
    parser.add_argument('--native-var-revision',
                        help='committed native metadata pass revision (default: --revision)')
    parser.add_argument('--pahole', type=Path,
                        help='reuse this native BTF encoder for every image link')
    parser.add_argument('--entry-mode', choices=('slot', 'native', 'typed-export'), default='typed-export',
                        help='typed export with tracing load entry (default), native ABI diagnostic, or narrow scalar slot')
    parser.add_argument('--jobs', type=int, default=4, choices=range(1, 5))
    parser.add_argument('--build-cut-authority', action='store_true')
    parser.add_argument('--keep-native-cut', action='store_true',
                        help='emit authority while keeping full-cut units for stock verification')
    parser.add_argument('--build-btf-tools', action='store_true',
                        help='build splitter and BTF inventory tools without authority filtering')
    parser.add_argument('--program-type', choices=('SYSCALL', 'RAW_TRACEPOINT', 'TRACING'))
    parser.add_argument('--field-ownership', type=Path)
    prepare(parser.parse_args())
