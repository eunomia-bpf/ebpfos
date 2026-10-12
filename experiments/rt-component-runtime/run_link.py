#!/usr/bin/env python3
"""Compile the runtime's BTF compatibility scan and compare it in separate KVM guests."""
import argparse
import gzip
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import traceback
from run_minmax import command, packed, CANONICAL, ROOT, HERE


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--compiler-run', type=Path, default=ROOT / 'results/wk-20261011T235356Z')
    parser.add_argument('--kernel-build', type=Path, default=ROOT / '.build/u-cpu-image-172/fixture-free-image')
    args = parser.parse_args()
    out = args.out.resolve(); out.mkdir()
    work = out / 'work'; work.mkdir()
    try:
        record = json.loads(gzip.decompress((args.compiler_run / 'identity.json.gz').read_bytes()))
        compiler = work / 'compiler'; compiler.mkdir()
        stages = record['lowering_stages']
        for name in {p for _, plugins, _ in stages for p in plugins}:
            path = compiler / (name + '.so')
            path.write_bytes(gzip.decompress((args.compiler_run / 'compiler' / (name + '.so.gz')).read_bytes()))
        library = args.kernel_build.parent / 'source/tools/lib/bpf/libbpf.a'
        flags = shlex.split(subprocess.check_output(
            ['llvm-config-18', '--cxxflags', '--ldflags', '--system-libs', '--libs', 'support'], text=True))
        command(out, ['clang++-18', '-O2', *flags, '-std=c++17',
                      '-I', ROOT / 'kernel/tools/lib', '-I', ROOT / 'kernel/tools/include',
                      ROOT / 'tools/componentizer/component_link/runtime_contract.cpp',
                      ROOT / 'tools/ownership/btf_model.cpp', library, '-lelf', '-lz', '-lzstd',
                      '-o', work / 'runtime-contract'], 'build-contract-tool')
        for label, extra in [('same', []), ('reordered', ['-DREORDERED'])]:
            command(out, ['clang-18', '-target', 'bpf', '-O2', '-g', *extra, '-c',
                          HERE / 'layout_contract_fixture.c', '-o', work / (label + '.o')], 'btf-'+label)
        for label, btf in [('original', CANONICAL / 'vmlinux.btf'),
                           ('same', work / 'same.o'), ('reordered', work / 'reordered.o')]:
            command(out, [work / 'runtime-contract', btf, 'minmax_running_min',
                          work / (label + '.bin'), work / (label + '.json')], 'contract-'+label)
            for suffix in ('.bin', '.json'):
                packed(out / (label + suffix + '.gz'), (work / (label + suffix)).read_bytes())
        common = ['clang-18', '-O2', '-g', '-fno-vectorize', '-fno-slp-vectorize', '-fshort-wchar']
        runtime = ROOT / 'runtime/compiled/link.c'
        for name, source in [('runtime', runtime), ('fixture', HERE / 'link_fixture.c')]:
            command(out, [*common, '-emit-llvm', '-c', source, '-o', work / (name + '.bc')], name)
        command(out, ['llvm-link-18', work / 'runtime.bc', work / 'fixture.bc',
                      '-o', work / 'linked.bc'], 'link-runtime')
        env = dict(os.environ, EBPFOS_TYPE_BTF=str(args.kernel_build / 'vmlinux'),
                   EBPFOS_STATIC_CALL_BTF=str(CANONICAL / 'vmlinux.btf'),
                   EBPFOS_ASM_FILES_FEATURES=str(CANONICAL / 'feature-bits.tsv'),
                   P_X86_TABLE=str(CANONICAL / 'p-source-table.tsv'))
        current = work / 'linked.bc'
        for stage, plugins, passes in stages:
            target = work / (stage + '.bc')
            command(out, ['opt-18', *['-load-pass-plugin='+str(compiler / (p+'.so')) for p in plugins],
                          '-passes='+passes, current, '-o', target], 'lower-'+stage, env=env)
            current = target
        command(out, ['llc-18', '-mtriple=bpf', '-mcpu=v3', '-filetype=obj', current,
                      '-o', work / 'runtime.o'], 'emit-runtime')
        packed(out / 'runtime.o.gz', (work / 'runtime.o').read_bytes())
        packed(out / 'final.ll.gz', command(out, ['llvm-dis-18', current, '-o', '-'], 'final-ir'))
        for name, source, extra in [('native-runtime', runtime, []),
                                    ('native-fixture', HERE / 'link_fixture.c',
                                     ['-Drt_link_entry=native_link_entry', '-Drt_link_data=native_link_data'])]:
            command(out, [*common, *extra, '-c', source, '-o', work / (name + '.o')], name)
        command(out, ['clang++-18', '-O2', '-Wall', '-Wextra', '-Werror', '-static',
                      '-I', ROOT / 'kernel/tools/lib', '-I', ROOT / 'kernel/tools/include',
                      HERE / 'link_control.cpp', work / 'native-runtime.o', work / 'native-fixture.o',
                      library, '-lelf', '-lz', '-lzstd', '-o', work / 'control'], 'control')
        for path in [runtime, runtime.with_suffix('.h'),
                     ROOT / 'tools/componentizer/component_link/runtime_contract.cpp',
                     HERE / 'link_control.cpp', HERE / 'link_fixture.c', HERE / 'link_fixture.h',
                     HERE / 'layout_contract_fixture.c', Path(__file__)]:
            packed(out / (path.name + '.gz'), path.read_bytes())
        image = args.kernel_build / 'arch/x86/boot/bzImage'
        packed(out / 'context.json.gz', json.dumps(dict(
            compiler_run=str(args.compiler_run), compiler=record['compiler'], stages=stages,
            image=str(image), image_sha256=hashlib.sha256(image.read_bytes()).hexdigest(),
            source_btf=str(CANONICAL / 'vmlinux.btf'), source_btf_sha256=record['input']['source_btf']
        ), indent=2).encode())
        path = ROOT / 'experiments/proto/percpu-gs-origin/run.py'
        packed(out / 'transport.py.gz', path.read_bytes())
        spec = importlib.util.spec_from_file_location('rt_link_transport', path)
        transport = importlib.util.module_from_spec(spec); spec.loader.exec_module(transport)
        for mode in ('native', 'compiled'):
            files = {'control': work / 'control',
                     **{label + '.bin': work / (label + '.bin') for label in ('original', 'same', 'reordered')}}
            if mode == 'compiled': files['runtime.o'] = work / 'runtime.o'
            launch = '/control ' + mode + ' > /output/cases.csv 2> /output/control.log\necho $? > /output/control.rc'
            transport.guest(out, work, image, files, launch, mode)
            if gzip.decompress((out / mode / 'control.rc.gz').read_bytes()).strip() != b'0':
                raise RuntimeError(mode + ' controller failed')
            print(mode + ' KVM complete', flush=True)
        native = gzip.decompress((out / 'native/cases.csv.gz').read_bytes())
        compiled = gzip.decompress((out / 'compiled/cases.csv.gz').read_bytes())
        if native != compiled or len(native.splitlines()) != 320:
            raise RuntimeError('different or missing link preparation snapshots')
        packed(out / 'summary.json.gz', json.dumps(dict(cases=104, snapshots=319, differences=0)).encode())
        shutil.rmtree(work)
    except Exception:
        packed(out / 'failure.log.gz', traceback.format_exc().encode()); raise


if __name__ == '__main__': main()
