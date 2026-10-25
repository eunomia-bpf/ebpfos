#!/usr/bin/env python3
"""Load one multi-entry Linux component and resolve its actual exported subprograms."""
import argparse
import csv
import gzip
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import traceback
from run_minmax import command, packed, restore_compiler, CANONICAL, ROOT, HERE


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--compiler-run', type=Path, default=ROOT / 'results/wk-20261011T235356Z')
    parser.add_argument('--source-run', type=Path, default=ROOT / 'results/rt-minmax-20261012-02')
    parser.add_argument('--kernel-build', type=Path, default=ROOT / '.build/u-cpu-image-172/fixture-free-image')
    args = parser.parse_args()
    out = args.out.resolve(); out.mkdir()
    work = out / 'work'; work.mkdir()
    try:
        for path in [HERE/'minmax_entries.c', HERE/'minmax_fixture.h', HERE/'loaded_control.cpp', Path(__file__),
                     ROOT/'tools/componentizer/component_link/loaded_exports.h',
                     ROOT/'tools/componentizer/component_link/loaded_exports.cpp']:
            packed(out / (path.name+'.gz'), path.read_bytes())
        compiler = work / 'compiler'
        record = restore_compiler(args.compiler_run, compiler)
        stages = record['lowering_stages']
        library = args.kernel_build.parent / 'source/tools/lib/bpf/libbpf.a'
        flags = shlex.split(subprocess.check_output(
            ['llvm-config-18', '--cxxflags', '--ldflags', '--system-libs', '--libs', 'support'], text=True))
        tool = ROOT / 'tools/componentizer/component_link/runtime_contract.cpp'
        command(out, ['clang++-18', '-O2', *flags, '-std=c++17',
                      '-I', ROOT / 'kernel/tools/lib', '-I', ROOT / 'kernel/tools/include',
                      tool, ROOT / 'tools/ownership/btf_model.cpp', library, '-lelf', '-lz', '-lzstd',
                      '-o', work / 'runtime-contract'], 'build-contract-tool')
        symbols = ('minmax_running_min', 'minmax_running_max')
        btf_name = lambda s: '__wk_btf_' + s.encode().hex()
        old = work / 'old.o'
        old.write_bytes(gzip.decompress((args.source_run / 'component.o.gz').read_bytes()))
        # Observe the old fixture's conflicting source/fixture typedef layouts.
        argv = [str(work / 'runtime-contract'), str(old), symbols[0], str(work / 'old.bin'),
                str(work / 'old.json'), '--btf-name', btf_name(symbols[0])]
        result = subprocess.run(argv, capture_output=True)
        packed(out / 'old-object-contract.log.gz', json.dumps(dict(argv=argv, rc=result.returncode)).encode()
               + b'\n' + result.stdout + result.stderr)
        if result.returncode != 1 or b'ambiguous interface layout: minmax' not in result.stderr:
            raise RuntimeError('old fixture BTF counterexample changed; inspect retained output')
        source = work / 'source.bc'
        source.write_bytes(gzip.decompress((args.source_run / 'source.bc.gz').read_bytes()))
        packed(out / 'source.bc.gz', source.read_bytes())
        common = ['clang-18', '-O2', '-g', '-fshort-wchar', '-fno-vectorize', '-fno-slp-vectorize']
        command(out, [*common, '-emit-llvm', '-c', HERE / 'minmax_entries.c',
                      '-o', work / 'entries.bc'], 'component-entries')
        command(out, ['llvm-link-18', source, work / 'entries.bc', '-o', work / 'component-linked.bc'], 'link-component')
        command(out, ['opt-18', '-passes=internalize,globaldce,verify',
                      '-internalize-public-api-list='+','.join(symbols)+',rt_min_entry,rt_max_entry,rt_entries_license',
                      work / 'component-linked.bc', '-o', work / 'component-source.bc'], 'component-members')
        runtime_source = ROOT / 'runtime/link/compiled/link.c'
        command(out, [*common, '-emit-llvm', '-c', runtime_source, '-o', work / 'link.bc'], 'runtime-source')
        command(out, [*common, '-emit-llvm', '-c', HERE / 'link_fixture.c', '-o', work / 'link-entry.bc'], 'runtime-entry')
        command(out, ['llvm-link-18', work / 'link.bc', work / 'link-entry.bc',
                      '-o', work / 'runtime-source.bc'], 'link-runtime')
        env = dict(os.environ, EBPFOS_TYPE_BTF=str(args.kernel_build / 'vmlinux'),
                   EBPFOS_STATIC_CALL_BTF=str(CANONICAL / 'vmlinux.btf'),
                   EBPFOS_ASM_FILES_FEATURES=str(CANONICAL / 'feature-bits.tsv'),
                   P_X86_TABLE=str(CANONICAL / 'p-source-table.tsv'))
        for unit in ('component', 'runtime'):
            current = work / (unit + '-source.bc')
            for stage, plugins, passes in stages:
                target = work / (unit + '-' + stage + '.bc')
                command(out, ['opt-18', *['-load-pass-plugin='+str(compiler / (p+'.so')) for p in plugins],
                              '-passes='+passes, current, '-o', target], unit+'-'+stage, env=env)
                current = target
            command(out, ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', current,
                          '-o', work / (unit+'.o')], unit+'-emit')
            packed(out / (unit+'.o.gz'), (work / (unit+'.o')).read_bytes())
            packed(out / (unit+'.ll.gz'), command(out, ['llvm-dis-18', current, '-o', '-'], unit+'-ir'))
            command(out, ['llvm-objdump-18', '-dr', work / (unit+'.o')], unit+'-disassembly')
        for i, symbol in enumerate(symbols):
            for label, path, options in [('required', CANONICAL / 'vmlinux.btf', []),
                                          ('candidate', work / 'component.o', ['--btf-name', btf_name(symbol)])]:
                stem = label+'-'+str(i)
                command(out, [work / 'runtime-contract', path, symbol, work / (stem+'.bin'),
                              work / (stem+'.json'), *options], stem)
                for suffix in ('.bin', '.json'):
                    packed(out / (stem+suffix+'.gz'), (work / (stem+suffix)).read_bytes())
        command(out, ['clang-18', '-O2', '-c', source, '-o', work / 'native-source.o'], 'native-source')
        command(out, [*common, '-c', runtime_source, '-o', work / 'native-runtime.o'], 'native-runtime')
        command(out, [*common, '-Drt_link_entry=native_link_entry', '-Drt_link_data=native_link_data',
                      '-c', HERE / 'link_fixture.c', '-o', work / 'native-link-entry.o'], 'native-link-entry')
        command(out, ['clang++-18', '-O2', '-Wall', '-Wextra', '-Werror', '-static',
                      '-I', ROOT / 'kernel/tools/lib', '-I', ROOT / 'kernel/tools/include',
                      HERE / 'loaded_control.cpp', ROOT / 'tools/componentizer/component_link/loaded_exports.cpp',
                      *[work / (n+'.o') for n in ('native-source','native-runtime','native-link-entry')],
                      library, '-lelf', '-lz', '-lzstd', '-o', work / 'control'], 'control')
        for path in [HERE/'minmax_entries.c', HERE/'minmax_fixture.h', HERE/'loaded_control.cpp', Path(__file__),
                     runtime_source, runtime_source.with_suffix('.h'), HERE/'link_fixture.c', HERE/'link_fixture.h',
                     tool, ROOT/'tools/componentizer/component_link/loaded_exports.h',
                     ROOT/'tools/componentizer/component_link/loaded_exports.cpp']:
            packed(out / (path.name+'.gz'), path.read_bytes())
        image = args.kernel_build / 'arch/x86/boot/bzImage'
        packed(out / 'context.json.gz', json.dumps(dict(
            compiler_run=str(args.compiler_run), compiler=record['compiler'], stages=stages,
            source_run=str(args.source_run), source_unit_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
            image=str(image), image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),
            source_btf=str(CANONICAL / 'vmlinux.btf'), source_btf_sha256=record['input']['source_btf']
        ), indent=2).encode())
        transport_path = ROOT / 'experiments/proto/archive/native-abi/percpu-gs-origin/run.py'
        packed(out / 'transport.py.gz', transport_path.read_bytes())
        spec = importlib.util.spec_from_file_location('rt_loaded_transport', transport_path)
        transport = importlib.util.module_from_spec(spec); spec.loader.exec_module(transport)
        for mode in ('native', 'compiled'):
            files = {'control': work / 'control'}
            files.update({f'{label}-{i}.bin': work / f'{label}-{i}.bin' for label in ('required','candidate') for i in range(2)})
            if mode == 'compiled': files.update({unit+'.o': work / (unit+'.o') for unit in ('component','runtime')})
            launch = '/control '+mode+' > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc'
            transport.guest(out, work, image, files, launch, mode)
            if gzip.decompress((out/mode/'control.rc.gz').read_bytes()).strip() != b'0':
                raise RuntimeError(mode+' controller failed')
            print(mode+' KVM complete', flush=True)
        native = gzip.decompress((out/'native/cases.csv.gz').read_bytes())
        compiled = gzip.decompress((out/'compiled/cases.csv.gz').read_bytes())
        if native != compiled or len(native.splitlines()) != 16385:
            raise RuntimeError('different or missing full state/return observations')
        for label in ('bindings.csv','verdict.csv'):
            if gzip.decompress((out/'native'/ (label+'.gz')).read_bytes()) != gzip.decompress((out/'compiled'/ (label+'.gz')).read_bytes()):
                raise RuntimeError('different '+label)
        packed(out/'summary.json.gz', json.dumps(dict(component_objects=1, component_entries=2,
            histories=512, calls=16384, differences=0, resolver_objects=1,
            scope='Bootstrap loading and compiled selection of resident exports; no cross-object call patch or concurrent switch.')).encode())
        print('Resident exports and complete state match separate native Linux', flush=True)
        shutil.rmtree(work)
    except Exception:
        packed(out/'failure.log.gz', traceback.format_exc().encode()); raise


if __name__ == '__main__': main()
