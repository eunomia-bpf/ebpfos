#!/usr/bin/env python3
"""Append PP support to RT's retained native aggregate, preserving its BTF IDs."""
import argparse
import gzip
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
import traceback
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ['work', 'out', 'rt-image', 'rt-inputs', 'rt-commands', 'machine', 'native-set', 'source']:
        p.add_argument('--'+name, type=Path, required=True)
    p.add_argument('--field-policy', action='store_true', help='build the VMA-field policy native oracle')
    p.add_argument('--native-prototypes', type=Path, help='append missing original prototypes for the selected native aggregate')
    p.add_argument('--service-source', type=Path, default=ROOT/'kernel/kernel/ebpfos', help='native linker/view service source directory')
    p.add_argument('--type-appender', type=Path, default=HERE/'append_function_types.cpp', help='C++ type appender source, including retained snapshots')
    p.add_argument('--compose-views', action='store_true', help='append the cold view-composition kfunc prototype too')
    p.add_argument('--operations-bindings', action='store_true', help='compile typed construction-time operations bindings')
    p.add_argument('--constructor-bitcode', type=Path, help='retarget the original mmap preparation store with LLVM')
    p.add_argument('--btf-projection', action='store_true', help='generate the owner path from BTF and source declarations')
    p.add_argument('--discover-owner', action='store_true', help='derive the owner association from factory source')
    p.add_argument('--memory-component', action='store_true', help='bind split and remap exports together')
    a = p.parse_args()
    if a.discover_owner and not (a.btf_projection and a.constructor_bitcode):
        p.error('--discover-owner requires --btf-projection and --constructor-bitcode')
    if a.btf_projection and not a.constructor_bitcode:
        p.error('--btf-projection requires --constructor-bitcode')
    work, out = a.work.resolve(), a.out.resolve()
    work.mkdir(parents=True, exist_ok=True)
    out.mkdir(parents=True, exist_ok=True)

    def pack(name, body):
        (out/(name+'.gz')).write_bytes(gzip.compress(body))

    def run(label, args, **kw):
        args = list(map(str, args))
        r = subprocess.run(args, capture_output=True, **kw)
        pack(label+'.log', json.dumps(dict(argv=args, rc=r.returncode)).encode()+b'\n'+r.stdout+r.stderr)
        print(label, r.returncode, flush=True)
        if r.returncode:
            raise RuntimeError(label+': '+r.stderr.decode(errors='replace')[-1800:])
        return r.stdout

    try:
        pack('integrated_image.py', Path(__file__).read_bytes())
        native = work/'native'
        native.mkdir()
        for name in ['function_entries.c', 'function_contract.h', 'function_arguments.h', 'function_binding.h', 'syscall_kfuncs.h', 'function_views.c', 'function_views.h']:
            data = (a.service_source/name).read_bytes()
            (native/name).write_bytes(data)
            pack(name, data)
        for name in ['probe.c', 'abi.h', 'append_function_types.cpp', 'field_policy.h', 'factory_owner.h', 'factory_projection.c']:
            data = (a.type_appender if name == 'append_function_types.cpp' else HERE/name).read_bytes()
            (native/name).write_bytes(data)
            pack(name, data)
        pahole = work/'pahole'
        pahole.mkdir()
        with tarfile.open(ROOT/'results/pp-aligned-image-20261016-01/pahole-tools.tar.gz') as archive:
            archive.extractall(pahole, filter='data')
        env = dict(os.environ, LD_LIBRARY_PATH=str(pahole))
        commands = json.loads(gzip.decompress(a.rt_commands.read_bytes()))
        saved = next(r['argv'] for r in commands if r['label'] == 'compile-entry')
        flags = saved[:saved.index('-c')]
        flags[1] = '-I'+str(native)
        if a.operations_bindings:
            compiler = ROOT/'tools/componentizer/plan/ops_bindings.cpp'
            pack('ops_bindings.cpp', compiler.read_bytes())
            llvm = run('ops-llvm-config', ['llvm-config-18', '--cxxflags', '--ldflags', '--libs', 'support']).decode().split()
            run('ops-compiler-build', ['clang++-18', '-O2', compiler, '-I', ROOT/'kernel/tools/lib', *llvm,
                                     '-std=c++17', '/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a',
                                     '-lelf', '-lz', '-lzstd', '-o', native/'ops-bindings'])
            run('ops-compile', [native/'ops-bindings', '--btf', a.rt_image, '--record', 'vm_operations_struct',
                               '--bind', 'may_split=special_mapping_split', '--out', native/'operations_bindings.h',
                               *(['--bind','mremap=special_mapping_mremap'] if a.memory_component else []),
                               '--owner-type', 'policy_file', '--owner-table', 'mapping_operations', '--owner-view', 'view',
                               '--report', native/'operations_bindings.json'])
            for name in ['operations_bindings.h', 'operations_bindings.json', 'ops-bindings']:
                pack(name, (native/name).read_bytes())
        objects = [native/(n+'.o') for n in ['function_entries', 'function_views', 'probe']]
        for name in ['function_entries', 'function_views', 'probe']:
            args = [*flags, '-MD', '-MF', native/(name+'.d'), '-c', native/(name+'.c'), '-o', native/(name+'.o')]
            if name == 'probe':
                args[1:1] = ['-DPP_BUILTIN', '-DPP_PROCESS_VIEWS']
                if a.field_policy:
                    args[1:1] = ['-DPP_FIELD_POLICY']
                if a.operations_bindings:
                    args[1:1] = ['-DPP_OPERATIONS_BINDINGS']
                if a.memory_component:
                    args[1:1] = ['-DPP_MEMORY_COMPONENT']
                if a.constructor_bitcode:
                    args[1:1] = ['-DPP_CONSTRUCTOR_BINDINGS']
            run(name+'-build', args)
            pack(name+'.o', (native/(name+'.o')).read_bytes())
            pack(name+'.d', (native/(name+'.d')).read_bytes())
        if a.discover_owner:
            source_args = list(args)
            source_args[source_args.index('-o')+1] = native/'probe.bc'
            source_args[source_args.index('-MF')+1] = native/'owner-source.d'
            source_args.insert(source_args.index('-c'), '-emit-llvm')
            run('owner-source-build', source_args)
            for name in ['probe.bc', 'owner-source.d']:
                pack(name, (native/name).read_bytes())
        if a.constructor_bitcode:
            compiler = ROOT/'tools/componentizer/plan/ops_constructor.cpp'
            pack('ops_constructor.cpp', compiler.read_bytes())
            pack('ops_publication.h', (compiler.parent/'ops_publication.h').read_bytes())
            pack('debug_linkage.h', (ROOT/'tools/componentizer/debug_linkage.h').read_bytes())
            pack('constructor-original.bc', a.constructor_bitcode.read_bytes())
            llvm = run('constructor-llvm-config', ['llvm-config-18', '--cxxflags', '--ldflags', '--libs',
                       'core', 'irreader', 'bitwriter', 'transformutils', 'linker', 'ipo', 'analysis']).decode().split()
            run('constructor-compiler-build', ['clang++-18', '-O2', compiler, *llvm, '-std=c++17', '-o', native/'ops-constructor'])
            if a.btf_projection:
                run('owner-btf', [pahole/'pahole', '-j1', '--btf_encode_detached='+str(native/'owner.btf'),
                                 '--btf_features=decl_tag,decl_tag_kfuncs,type_tag', native/'probe.o'], env=env)
                pack('owner.btf', (native/'owner.btf').read_bytes())
                projection = ROOT/'tools/componentizer/plan/ops_projection.cpp'
                pack('ops_projection.cpp', projection.read_bytes())
                pack('ops_owner_path.h', (projection.parent/'ops_owner_path.h').read_bytes())
                llvm = run('projection-llvm-config', ['llvm-config-18', '--cxxflags', '--ldflags', '--libs',
                           'core', 'irreader', 'bitwriter']).decode().split()
                run('projection-compiler-build', ['clang++-18', '-O2', projection, '-I', ROOT/'kernel/tools/lib', *llvm,
                    '-std=c++17', '/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a',
                    '-lelf', '-lz', '-lzstd', '-o', native/'ops-projection'])
                selection = (['--owner-source', native/'probe.bc', '--factory', 'create_policy_file'] if a.discover_owner else
                             ['--path', 'file.private_data', '--owner', 'policy_file', '--member', 'mapping_operations'])
                run('constructor-projection-build', [native/'ops-projection', '--input', a.constructor_bitcode,
                    '--btf', a.rt_image,
                    '--owner-btf', native/'owner.btf', *selection, '--name', 'pp_factory_operations',
                    '--out', native/'factory_projection.bc', '--report', native/'projection.json'])
                for name in ['ops-projection', 'projection.json']:
                    pack(name, (native/name).read_bytes())
            else:
                run('constructor-projection-build', [*flags, '-emit-llvm', '-MD', '-MF', native/'factory_projection.d',
                    '-c', native/'factory_projection.c', '-o', native/'factory_projection.bc'])
                pack('factory_projection.d', (native/'factory_projection.d').read_bytes())
            for name in ['ops-constructor', 'factory_projection.bc']:
                pack(name, (native/name).read_bytes())
            run('constructor-lower', [native/'ops-constructor', '--input', a.constructor_bitcode,
                '--projection', native/'factory_projection.bc', '--lens', 'pp_factory_operations', '--name', 'pp_owned_mmap_prepare',
                '--out', native/'constructor.bc', '--report', native/'constructor.json'])
            run('constructor-emit', ['llc-18', '-filetype=obj', '-code-model=kernel', '-relocation-model=static',
                native/'constructor.bc', '-o', native/'constructor.o'])
            objects.append(native/'constructor.o')
            for name in ['constructor.bc', 'constructor.json', 'constructor.o']:
                pack(name, (native/name).read_bytes())
        run('view-btf', [pahole/'pahole', '-j1', '--btf_encode_detached='+str(native/'views.btf'),
                        '--btf_features=decl_tag,decl_tag_kfuncs,type_tag', native/'function_views.o'], env=env)
        pack('views.btf', (native/'views.btf').read_bytes())
        run('append-tool-build', ['clang++-18', '-O2', '-std=c++17', '-I', ROOT/'kernel/tools/lib',
                                 native/'append_function_types.cpp',
                                 '/workspaces/canonical/20261006-2d3e88d9f/libbpf-current-cc0b.a',
                                 '-lelf', '-lz', '-lzstd', '-o', native/'append-function-types'])
        base = a.rt_image
        if a.native_prototypes:
            run('append-native-types', [native/'append-function-types', base, a.native_prototypes,
                                         native/'native-seed.btf', '--missing-functions'])
            pack('native-seed.btf', (native/'native-seed.btf').read_bytes())
            base = native/'native-seed.btf'
        run('append-function-types', [native/'append-function-types', base, native/'views.btf',
                                     native/'seed.btf', 'bpf_ebpfos_function_view_open_pure',
                                     *(['bpf_ebpfos_function_view_compose'] if a.compose_views else [])])
        pack('seed.btf', (native/'seed.btf').read_bytes())
        archive = work/'extra.a'
        run('extra-archive', ['llvm-ar-18', 'cDPrST', archive, *objects])
        order = run('extra-initcalls', ['perl', a.source/'scripts/generate_initcall_order.pl', 'extra.a'],
                    cwd=work, env=dict(os.environ, NM='llvm-nm-18', objtree=str(work), PARALLELISM='1')).decode()
        order = re.sub(r'(\.initcall[0-9a-z]+\.init\s*:\s*\{)',
                       lambda m: m[0]+'\n *('+m[0].split(':')[0].strip()+');', order)
        script = work/'extra.lds'
        script.write_text(order)
        pack('extra.lds', order.encode())
        run('append-machine', ['ld.lld-18', '--threads=1', '-m', 'elf_x86_64', '-mllvm', '-import-instr-limit=5',
                               '-z', 'noexecstack', '-r', '-T', script, '-o', work/'vmlinux.o', a.machine,
                               *objects])
        frozen = work/'frozen'
        with zipfile.ZipFile(a.rt_inputs) as archive:
            for name in archive.namelist():
                if name.startswith('frozen/'):
                    archive.extract(name, work)
        run('native-link', ['python3', frozen/'tools/compiler.py', 'native-set', 'relink-registered-image',
                            '--base', '/var/tmp/sc-native-inline-cr4-20261012/image', '--source', a.source,
                            '--native-set', a.native_set, '--machine-object', work/'vmlinux.o',
                            '--btf-source', native/'seed.btf', '--output', work/'image', '--raw', out/'image'])
        for name, path in [('bzImage', work/'image/arch/x86/boot/bzImage'), ('vmlinux', work/'image/vmlinux')]:
            pack(name, path.read_bytes())
        pack('inputs.json', json.dumps(vars(a), default=str, indent=2).encode())
        print('PP/RT image ready', flush=True)
    except BaseException:
        pack('failure.log', traceback.format_exc().encode())
        raise


if __name__ == '__main__':
    main()
